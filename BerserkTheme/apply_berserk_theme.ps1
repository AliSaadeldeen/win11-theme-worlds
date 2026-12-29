<#
.SYNOPSIS
  Zero-bloat, 100% native & reversible Berserk Windows 11 Theme Applier.
  Saves your current Windows state to backup_state.json first (never overwrites an existing backup),
  then applies Dark Mode, deep crimson (#A31621) accent, Berserk desktop & lock screen wallpapers,
  and custom Recycle Bin & This PC icons — zero background processes.
#>

$ErrorActionPreference = 'Stop'
$ThemeDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackupFile = Join-Path $ThemeDir 'backup_state.json'
$WallPath   = Join-Path $ThemeDir 'assets\berserk_wallpaper.png'
$LockPath   = Join-Path $ThemeDir 'assets\berserk_lockscreen.png'
$IconsDir   = Join-Path $ThemeDir 'icons'

$RegDesktop     = 'HKCU:\Control Panel\Desktop'
$RegColors      = 'HKCU:\Control Panel\Desktop\Colors'
$RegPersonalize = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'
$RegDwm         = 'HKCU:\Software\Microsoft\Windows\DWM'
$RegAccent      = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Accent'
$RegCdm         = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager'
$RegRecycle     = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{645FF040-5081-101B-9F08-00AA002F954E}\DefaultIcon'
$RegThisPc      = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{20D04FE0-3AEA-1069-A2D8-08002B30309D}\DefaultIcon'

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

public static class NativeThemeRefresh {
    public const int SPI_SETDESKWALLPAPER = 0x0014;
    public const int SPIF_UPDATEINIFILE = 0x01;
    public const int SPIF_SENDCHANGE = 0x02;

    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern bool SystemParametersInfo(int uAction, int uParam, string lpvParam, int fuWinIni);

    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern IntPtr SendMessageTimeout(
        IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam,
        uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);

    [DllImport("shell32.dll")]
    public static extern void SHChangeNotify(int wEventId, uint uFlags, IntPtr dwItem1, IntPtr dwItem2);

    public static void SetWallpaper(string path) {
        SystemParametersInfo(SPI_SETDESKWALLPAPER, 0, path, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE);
    }

    public static void RefreshAll() {
        UIntPtr res;
        IntPtr HWND_BROADCAST = new IntPtr(0xFFFF);
        const uint WM_SETTINGCHANGE = 0x001A;
        const uint WM_THEMECHANGED = 0x031A;
        const uint SMTO_ABORTIFHUNG = 0x0002;
        SendMessageTimeout(HWND_BROADCAST, WM_SETTINGCHANGE, UIntPtr.Zero, "ImmersiveColorSet", SMTO_ABORTIFHUNG, 2000, out res);
        SendMessageTimeout(HWND_BROADCAST, WM_SETTINGCHANGE, UIntPtr.Zero, "WindowsThemeElement", SMTO_ABORTIFHUNG, 2000, out res);
        SendMessageTimeout(HWND_BROADCAST, WM_THEMECHANGED, UIntPtr.Zero, null, SMTO_ABORTIFHUNG, 2000, out res);
        SHChangeNotify(0x08000000, 0x0000, IntPtr.Zero, IntPtr.Zero); // SHCNE_ASSOCCHANGED -> refreshes Desktop icons
    }
}
"@

function Get-RegValueSafe($Path, $Name) {
    if (-not (Test-Path $Path)) { return $null }
    try {
        $props = Get-ItemProperty -Path $Path -ErrorAction Stop
        if ($props.PSObject.Properties.Name -contains $Name) {
            return $props.$Name
        }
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

function Set-LockScreenImageNative([string]$ImagePath) {
    try {
        Add-Type -AssemblyName System.Runtime.WindowsRuntime
        $null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
        $null = [Windows.System.UserProfile.LockScreen, Windows.System.UserProfile, ContentType = WindowsRuntime]

        $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
            $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
            $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
        })[0]
        $asTaskAction = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
            $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
            $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'
        })[0]

        $getFileOp = [Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)
        $fileTask = $asTaskGeneric.MakeGenericMethod([Windows.Storage.StorageFile]).Invoke($null, @($getFileOp))
        $storageFile = $fileTask.GetAwaiter().GetResult()

        $setOp = [Windows.System.UserProfile.LockScreen]::SetImageFileAsync($storageFile)
        $setTask = $asTaskAction.Invoke($null, @($setOp))
        $setTask.GetAwaiter().GetResult()
        return $true
    } catch {
        Write-Warning "Native WinRT LockScreen set returned: $($_.Exception.Message)"
        return $false
    }
}

# 1. Backup original Windows state ONCE (never overwrite existing backup)
if (-not (Test-Path $BackupFile)) {
    Write-Host "Backing up current Windows 11 appearance to backup_state.json..." -ForegroundColor Cyan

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
    Write-Host "Backup saved safely at: $BackupFile" -ForegroundColor Green
} else {
    Write-Host "Existing backup preserved at: $BackupFile" -ForegroundColor DarkGray
}

# Verify assets exist
foreach ($f in @($WallPath, $LockPath, "$IconsDir\recycle_empty.ico", "$IconsDir\recycle_full.ico", "$IconsDir\this_pc.ico")) {
    if (-not (Test-Path $f)) { throw "Missing required asset: $f" }
}

# 2. Set Dark Mode (Apps & System) with sleek smoky obsidian Taskbar & dark Title Bars
#    (ColorPrevalence = 0 keeps Taskbar & top-right window controls clean obsidian glass,
#     while active taskbar pills, selections, toggles, and focus highlights glow deep crimson #A31621!)
Write-Host "Applying Dark Mode, sleek obsidian Taskbar & Deep Crimson (#A31621) accent..." -ForegroundColor Cyan
Set-ItemProperty -Path $RegPersonalize -Name 'AppsUseLightTheme'    -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'SystemUsesLightTheme' -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'ColorPrevalence'      -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'EnableTransparency'   -Value 1 -Type DWord

# Deep Crimson #A31621 (R=163, G=22, B=33)
# ABGR DWORD for AccentColor/AccentColorMenu = 0xFF2116A3 (unchecked int32: -14608733)
# Darker Obsidian-Crimson #5E0D15 for StartColorMenu = 0xFF150D5E
# ARGB DWORD for DWM ColorizationColor = 0xC4A31621
$accentAbgr = [BitConverter]::ToInt32([byte[]](0xA3, 0x16, 0x21, 0xFF), 0)
$startAbgr  = [BitConverter]::ToInt32([byte[]](0x5E, 0x0D, 0x15, 0xFF), 0)
$colorArgb  = [BitConverter]::ToInt32([byte[]](0x21, 0x16, 0xA3, 0xC4), 0)

[byte[]]$crimsonPalette = @(
    240, 138, 146, 0,   # Lightest highlight
    220,  80,  92, 0,   # Lighter
    196,  43,  56, 0,   # Light
    163,  22,  33, 0,   # Base #A31621
    125,  16,  25, 0,   # Dark
     89,  11,  18, 0,   # Darker
     54,   7,  11, 0,   # Darkest obsidian-crimson
    163,  22,  33, 0    # Accent
)

Set-ItemProperty -Path $RegDwm -Name 'AccentColor'           -Value $accentAbgr -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorizationColor'     -Value $colorArgb  -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorizationAfterglow' -Value $colorArgb  -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorPrevalence'       -Value 0           -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'EnableWindowColorization' -Value 0        -Type DWord

New-Item -Path $RegAccent -Force | Out-Null
Set-ItemProperty -Path $RegAccent -Name 'AccentColorMenu' -Value $accentAbgr     -Type DWord
Set-ItemProperty -Path $RegAccent -Name 'StartColorMenu'  -Value $startAbgr      -Type DWord
Set-ItemProperty -Path $RegAccent -Name 'AccentPalette'   -Value $crimsonPalette -Type Binary

# Subtle matching highlight color in classic Win32 Desktop Colors
Set-ItemProperty -Path $RegColors -Name 'Background'       -Value '11 12 16'
Set-ItemProperty -Path $RegColors -Name 'Hilight'          -Value '163 22 33'
Set-ItemProperty -Path $RegColors -Name 'HotTrackingColor' -Value '196 43 56'

# 3. Apply Desktop Wallpaper (Fill)
Write-Host "Applying Berserk Eclipse Desktop Wallpaper..." -ForegroundColor Cyan
Set-ItemProperty -Path $RegDesktop -Name 'WallpaperStyle' -Value '10'
Set-ItemProperty -Path $RegDesktop -Name 'TileWallpaper'  -Value '0'
[NativeThemeRefresh]::SetWallpaper($WallPath)

# 4. Apply Lock Screen Wallpaper natively via WinRT
Write-Host "Applying Berserk Obsidian Lock Screen..." -ForegroundColor Cyan
if (Test-Path $RegCdm) {
    Set-ItemProperty -Path $RegCdm -Name 'RotatingLockScreenEnabled' -Value 0 -Type DWord -ErrorAction SilentlyContinue
}
$lockOk = Set-LockScreenImageNative $LockPath
if ($lockOk) {
    Write-Host "Lock Screen updated natively via WinRT." -ForegroundColor Green
}

# 5. Swap Recycle Bin (Empty/Full) and This PC Desktop Icons
Write-Host "Applying custom Berserk Recycle Bin & This PC icons..." -ForegroundColor Cyan
New-Item -Path $RegRecycle -Force | Out-Null
Set-ItemProperty -Path $RegRecycle -Name '(default)' -Value "$IconsDir\recycle_full.ico,0"
Set-ItemProperty -Path $RegRecycle -Name 'empty'     -Value "$IconsDir\recycle_empty.ico,0"
Set-ItemProperty -Path $RegRecycle -Name 'full'      -Value "$IconsDir\recycle_full.ico,0"

New-Item -Path $RegThisPc -Force | Out-Null
Set-ItemProperty -Path $RegThisPc -Name '(default)'  -Value "$IconsDir\this_pc.ico,0"

# Apply custom Berserk icon to the BerserkTheme folder itself via desktop.ini
$folderIco = "$IconsDir\folder_berserk.ico"
if (Test-Path $folderIco) {
    $desktopIni = Join-Path $ThemeDir 'desktop.ini'
    if (Test-Path $desktopIni) { attrib -h -s $desktopIni }
    @"
[.ShellClassInfo]
IconResource=$folderIco,0
"@ | Set-Content -Path $desktopIni -Encoding ASCII
    attrib +h +s $desktopIni
    attrib +r $ThemeDir
}

# 6. Refresh Shell, Taskbar & Desktop icons immediately (zero reboot needed)
Write-Host "Refreshing Windows Taskbar, DWM & Desktop icons..." -ForegroundColor Cyan
[NativeThemeRefresh]::RefreshAll()
Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 700
if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) {
    Start-Process explorer.exe
}

Write-Host "`nBerserk Windows 11 Theme applied cleanly (zero background processes)!" -ForegroundColor Green
