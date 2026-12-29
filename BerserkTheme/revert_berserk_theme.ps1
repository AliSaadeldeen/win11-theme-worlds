<#
.SYNOPSIS
  One-click clean revert for the Berserk Windows 11 Theme.
  Restores every single backed-up setting from backup_state.json:
  Desktop wallpaper, Lock Screen, Dark/Light mode, DWM & Accent colors,
  Desktop Colors, and Recycle Bin / This PC icons.
#>

$ErrorActionPreference = 'Stop'
$ThemeDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackupFile = Join-Path $ThemeDir 'backup_state.json'

if (-not (Test-Path $BackupFile)) {
    throw "Backup file not found at $BackupFile. Nothing to revert."
}

$backup = Get-Content -Path $BackupFile -Raw -Encoding UTF8 | ConvertFrom-Json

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

public static class NativeThemeRevert {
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
        SHChangeNotify(0x08000000, 0x0000, IntPtr.Zero, IntPtr.Zero);
    }
}
"@

function Set-DwordSafe($Path, $Name, $Val) {
    if ($null -ne $Val) {
        $v = [int64]$Val
        if ($v -gt [int32]::MaxValue) {
            $v = [BitConverter]::ToInt32([BitConverter]::GetBytes([uint32]$v), 0)
        }
        Set-ItemProperty -Path $Path -Name $Name -Value ([int32]$v) -Type DWord
    }
}

function Set-LockScreenImageNative([string]$ImagePath) {
    if (-not $ImagePath -or -not (Test-Path $ImagePath)) { return }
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
        $fileTask = $asTaskGeneric.MakeGenericMethod([Windows.Storage.StorageFile]).Invoke($null, @([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)))
        $storageFile = $fileTask.GetAwaiter().GetResult()
        $setTask = $asTaskAction.Invoke($null, @([Windows.System.UserProfile.LockScreen]::SetImageFileAsync($storageFile)))
        $setTask.GetAwaiter().GetResult()
    } catch {
        Write-Warning "Lock screen restore note: $($_.Exception.Message)"
    }
}

Write-Host "Restoring Windows 11 settings from backup_state.json..." -ForegroundColor Cyan

# 1. Restore Personalize (Dark/Light mode & transparency)
foreach ($k in @('AppsUseLightTheme', 'SystemUsesLightTheme', 'ColorPrevalence', 'EnableTransparency')) {
    Set-DwordSafe $RegPersonalize $k $backup.personalize.$k
}

# 2. Restore DWM accent settings
foreach ($k in @('AccentColor', 'ColorizationColor', 'ColorizationAfterglow', 'ColorPrevalence',
                 'EnableWindowColorization', 'ColorizationColorBalance', 'ColorizationAfterglowBalance', 'ColorizationBlurBalance')) {
    Set-DwordSafe $RegDwm $k $backup.dwm.$k
}

# 3. Restore Explorer Accent + Palette
Set-DwordSafe $RegAccent 'AccentColorMenu' $backup.explorer_accent.AccentColorMenu
Set-DwordSafe $RegAccent 'StartColorMenu'  $backup.explorer_accent.StartColorMenu
if ($backup.explorer_accent.AccentPalette) {
    [byte[]]$origPalette = $backup.explorer_accent.AccentPalette | ForEach-Object { [byte]$_ }
    Set-ItemProperty -Path $RegAccent -Name 'AccentPalette' -Value $origPalette -Type Binary
}

# 4. Restore Desktop Colors
if ($backup.desktop_colors) {
    foreach ($p in $backup.desktop_colors.PSObject.Properties) {
        Set-ItemProperty -Path $RegColors -Name $p.Name -Value ([string]$p.Value)
    }
}

# 5. Restore Desktop Wallpaper
if ($null -ne $backup.desktop.WallpaperStyle) {
    Set-ItemProperty -Path $RegDesktop -Name 'WallpaperStyle' -Value ([string]$backup.desktop.WallpaperStyle)
}
if ($null -ne $backup.desktop.TileWallpaper) {
    Set-ItemProperty -Path $RegDesktop -Name 'TileWallpaper' -Value ([string]$backup.desktop.TileWallpaper)
}
if ($backup.desktop.WallPaper) {
    [NativeThemeRevert]::SetWallpaper([string]$backup.desktop.WallPaper)
}

# 6. Restore Lock Screen
if ($null -ne $backup.lock_screen.RotatingLockScreenEnabled -and (Test-Path $RegCdm)) {
    Set-DwordSafe $RegCdm 'RotatingLockScreenEnabled' $backup.lock_screen.RotatingLockScreenEnabled
}
if ($backup.lock_screen.OriginalImageFile) {
    Set-LockScreenImageNative ([string]$backup.lock_screen.OriginalImageFile)
}

# 7. Restore Recycle Bin & This PC Icons
if ($backup.icons.recycle_default) { Set-ItemProperty -Path $RegRecycle -Name '(default)' -Value ([string]$backup.icons.recycle_default) }
if ($backup.icons.recycle_empty)   { Set-ItemProperty -Path $RegRecycle -Name 'empty'     -Value ([string]$backup.icons.recycle_empty) }
if ($backup.icons.recycle_full)    { Set-ItemProperty -Path $RegRecycle -Name 'full'      -Value ([string]$backup.icons.recycle_full) }
if ($backup.icons.this_pc_default) { Set-ItemProperty -Path $RegThisPc  -Name '(default)' -Value ([string]$backup.icons.this_pc_default) }

# Remove custom desktop.ini from BerserkTheme folder
$desktopIni = Join-Path $ThemeDir 'desktop.ini'
if (Test-Path $desktopIni) {
    attrib -h -s $desktopIni
    Remove-Item $desktopIni -Force -ErrorAction SilentlyContinue
    attrib -r $ThemeDir
}

# 8. Refresh Windows & Taskbar immediately
[NativeThemeRevert]::RefreshAll()
Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 700
if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) {
    Start-Process explorer.exe
}
Write-Host "`nOriginal Windows 11 theme, wallpaper, accent, and icons restored cleanly!" -ForegroundColor Green
