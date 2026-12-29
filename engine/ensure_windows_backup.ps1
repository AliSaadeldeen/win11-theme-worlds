<#
.SYNOPSIS
  Ensures the current machine's original stock Windows 11 appearance is backed up ONCE
  to engine\backups\backup_state.json before ANY world modifies the system.
  Never overwrites an existing backup.
#>

$EngineDir  = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackupDir  = Join-Path $EngineDir 'backups'
$BackupFile = Join-Path $BackupDir 'backup_state.json'

if (Test-Path $BackupFile) { return }
New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null

$RegDesktop     = 'HKCU:\Control Panel\Desktop'
$RegColors      = 'HKCU:\Control Panel\Desktop\Colors'
$RegPersonalize = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'
$RegDwm         = 'HKCU:\Software\Microsoft\Windows\DWM'
$RegAccent      = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Accent'
$RegCdm         = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager'
$RegRecycle     = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{645FF040-5081-101B-9F08-00AA002F954E}\DefaultIcon'
$RegThisPc      = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{20D04FE0-3AEA-1069-A2D8-08002B30309D}\DefaultIcon'

function Get-RegValueSafe($Path, $Name) {
    if (-not (Test-Path $Path)) { return $null }
    try {
        $props = Get-ItemProperty -Path $Path -ErrorAction Stop
        if ($props.PSObject.Properties.Name -contains $Name) { return $props.$Name }
    } catch {}
    return $null
}

function Get-CurrentLockScreenPath {
    try {
        $null = [Windows.System.UserProfile.LockScreen, Windows.System.UserProfile, ContentType = WindowsRuntime]
        $uri = [Windows.System.UserProfile.LockScreen]::OriginalImageFile
        if ($uri -and $uri.LocalPath) { return $uri.LocalPath }
    } catch {}
    return $null
}

Write-Host "First run detected - backing up your stock Windows 11 appearance..." -ForegroundColor Cyan

$colorsMap = @{}
if (Test-Path $RegColors) {
    $cObj = Get-ItemProperty -Path $RegColors
    foreach ($p in $cObj.PSObject.Properties) {
        if ($p.Name -notmatch '^PS(Path|ParentPath|ChildName|Drive|Provider)$') {
            $colorsMap[$p.Name] = [string]$p.Value
        }
    }
}

$paletteBytes = Get-RegValueSafe $RegAccent 'AccentPalette'
$paletteArr = if ($paletteBytes) { @($paletteBytes | ForEach-Object { [int]$_ }) } else { $null }

$backup = [ordered]@{
    saved_at = (Get-Date).ToString('o')
    desktop = [ordered]@{
        WallPaper      = Get-RegValueSafe $RegDesktop 'WallPaper'
        WallpaperStyle = Get-RegValueSafe $RegDesktop 'WallpaperStyle'
        TileWallpaper  = Get-RegValueSafe $RegDesktop 'TileWallpaper'
    }
    lock_screen = [ordered]@{
        OriginalImageFile         = Get-CurrentLockScreenPath
        RotatingLockScreenEnabled = Get-RegValueSafe $RegCdm 'RotatingLockScreenEnabled'
    }
    personalize = [ordered]@{
        AppsUseLightTheme    = Get-RegValueSafe $RegPersonalize 'AppsUseLightTheme'
        SystemUsesLightTheme = Get-RegValueSafe $RegPersonalize 'SystemUsesLightTheme'
        ColorPrevalence      = Get-RegValueSafe $RegPersonalize 'ColorPrevalence'
        EnableTransparency   = Get-RegValueSafe $RegPersonalize 'EnableTransparency'
    }
    dwm = [ordered]@{
        AccentColor                  = Get-RegValueSafe $RegDwm 'AccentColor'
        ColorizationColor            = Get-RegValueSafe $RegDwm 'ColorizationColor'
        ColorizationAfterglow        = Get-RegValueSafe $RegDwm 'ColorizationAfterglow'
        ColorPrevalence              = Get-RegValueSafe $RegDwm 'ColorPrevalence'
        EnableWindowColorization     = Get-RegValueSafe $RegDwm 'EnableWindowColorization'
        ColorizationColorBalance     = Get-RegValueSafe $RegDwm 'ColorizationColorBalance'
        ColorizationAfterglowBalance = Get-RegValueSafe $RegDwm 'ColorizationAfterglowBalance'
        ColorizationBlurBalance      = Get-RegValueSafe $RegDwm 'ColorizationBlurBalance'
    }
    explorer_accent = [ordered]@{
        AccentColorMenu = Get-RegValueSafe $RegAccent 'AccentColorMenu'
        StartColorMenu  = Get-RegValueSafe $RegAccent 'StartColorMenu'
        AccentPalette   = $paletteArr
    }
    desktop_colors = $colorsMap
    icons = [ordered]@{
        recycle_default = Get-RegValueSafe $RegRecycle '(default)'
        recycle_empty   = Get-RegValueSafe $RegRecycle 'empty'
        recycle_full    = Get-RegValueSafe $RegRecycle 'full'
        this_pc_default = Get-RegValueSafe $RegThisPc '(default)'
    }
}

$backup | ConvertTo-Json -Depth 6 | Set-Content -Path $BackupFile -Encoding UTF8
Write-Host "Stock Windows backup saved safely at: $BackupFile" -ForegroundColor Green
