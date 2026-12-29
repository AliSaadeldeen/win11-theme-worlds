<#
.SYNOPSIS
  Zero-bloat, 100% native & reversible Winter Windows 11 Theme Applier.
  Shares the untouched original backup at ..\BerserkTheme\backup_state.json so you can switch
  between Berserk World, Winter World, and Stock Windows cleanly anytime.
#>

$ErrorActionPreference = 'Stop'
$ThemeDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir    = Split-Path -Parent $ThemeDir
$BackupFile = Join-Path $RootDir 'BerserkTheme\backup_state.json'
$WallPath   = Join-Path $ThemeDir 'assets\winter_wallpaper.png'
$LockPath   = Join-Path $ThemeDir 'assets\winter_lockscreen.png'
$IconsDir   = Join-Path $ThemeDir 'icons'

$RegDesktop     = 'HKCU:\Control Panel\Desktop'
$RegColors      = 'HKCU:\Control Panel\Desktop\Colors'
$RegPersonalize = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'
$RegDwm         = 'HKCU:\Software\Microsoft\Windows\DWM'
$RegAccent      = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Accent'
$RegCdm         = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager'
$RegRecycle     = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{645FF040-5081-101B-9F08-00AA002F954E}\DefaultIcon'
$RegThisPc      = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{20D04FE0-3AEA-1069-A2D8-08002B30309D}\DefaultIcon'

& (Join-Path $RootDir 'engine\ensure_windows_backup.ps1')

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

public static class NativeWinterRefresh {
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
        SendMessageTimeout(HWND_BROADCAST, 0x001A, UIntPtr.Zero, "ImmersiveColorSet", 0x0002, 2000, out res);
        SendMessageTimeout(HWND_BROADCAST, 0x001A, UIntPtr.Zero, "WindowsThemeElement", 0x0002, 2000, out res);
        SendMessageTimeout(HWND_BROADCAST, 0x031A, UIntPtr.Zero, null, 0x0002, 2000, out res);
        SHChangeNotify(0x08000000, 0x0000, IntPtr.Zero, IntPtr.Zero);
    }
}
"@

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
        $fileTask = $asTaskGeneric.MakeGenericMethod([Windows.Storage.StorageFile]).Invoke($null, @([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)))
        $storageFile = $fileTask.GetAwaiter().GetResult()
        $setTask = $asTaskAction.Invoke($null, @([Windows.System.UserProfile.LockScreen]::SetImageFileAsync($storageFile)))
        $setTask.GetAwaiter().GetResult()
        return $true
    } catch {
        Write-Warning "WinRT LockScreen note: $($_.Exception.Message)"
        return $false
    }
}

Write-Host "Applying Dark Mode, sleek midnight-glass Taskbar & Glacial Ice (#3898D6) accent..." -ForegroundColor Cyan
Set-ItemProperty -Path $RegPersonalize -Name 'AppsUseLightTheme'    -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'SystemUsesLightTheme' -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'ColorPrevalence'      -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'EnableTransparency'   -Value 1 -Type DWord

# Glacial Ice Blue #3898D6 (R=56, G=152, B=214)
$accentAbgr = [BitConverter]::ToInt32([byte[]](0x38, 0x98, 0xD6, 0xFF), 0)
$startAbgr  = [BitConverter]::ToInt32([byte[]](0x13, 0x3A, 0x5E, 0xFF), 0)
$colorArgb  = [BitConverter]::ToInt32([byte[]](0xD6, 0x98, 0x38, 0xC4), 0)

[byte[]]$winterPalette = @(
    210, 240, 255, 0,   # Lightest frost highlight
    158, 220, 255, 0,   # Lighter ice
    110, 203, 255, 0,   # Light ice cyan
     56, 152, 214, 0,   # Base #3898D6
     36, 108, 162, 0,   # Dark glacier
     22,  70, 112, 0,   # Darker midnight
     12,  38,  64, 0,   # Darkest slate
     56, 152, 214, 0    # Accent
)

Set-ItemProperty -Path $RegDwm -Name 'AccentColor'              -Value $accentAbgr -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorizationColor'        -Value $colorArgb  -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorizationAfterglow'    -Value $colorArgb  -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorPrevalence'          -Value 0           -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'EnableWindowColorization' -Value 0           -Type DWord

New-Item -Path $RegAccent -Force | Out-Null
Set-ItemProperty -Path $RegAccent -Name 'AccentColorMenu' -Value $accentAbgr    -Type DWord
Set-ItemProperty -Path $RegAccent -Name 'StartColorMenu'  -Value $startAbgr     -Type DWord
Set-ItemProperty -Path $RegAccent -Name 'AccentPalette'   -Value $winterPalette -Type Binary

Set-ItemProperty -Path $RegColors -Name 'Background'       -Value '8 17 29'
Set-ItemProperty -Path $RegColors -Name 'Hilight'          -Value '56 152 214'
Set-ItemProperty -Path $RegColors -Name 'HotTrackingColor' -Value '110 203 255'

Write-Host "Applying Winter Glacier Desktop & Lock Screen Wallpapers..." -ForegroundColor Cyan
Set-ItemProperty -Path $RegDesktop -Name 'WallpaperStyle' -Value '10'
Set-ItemProperty -Path $RegDesktop -Name 'TileWallpaper'  -Value '0'
[NativeWinterRefresh]::SetWallpaper($WallPath)

if (Test-Path $RegCdm) {
    Set-ItemProperty -Path $RegCdm -Name 'RotatingLockScreenEnabled' -Value 0 -Type DWord -ErrorAction SilentlyContinue
}
$null = Set-LockScreenImageNative $LockPath

Write-Host "Applying custom Winter Recycle Bin & This PC icons..." -ForegroundColor Cyan
New-Item -Path $RegRecycle -Force | Out-Null
Set-ItemProperty -Path $RegRecycle -Name '(default)' -Value "$IconsDir\recycle_full.ico,0"
Set-ItemProperty -Path $RegRecycle -Name 'empty'     -Value "$IconsDir\recycle_empty.ico,0"
Set-ItemProperty -Path $RegRecycle -Name 'full'      -Value "$IconsDir\recycle_full.ico,0"

New-Item -Path $RegThisPc -Force | Out-Null
Set-ItemProperty -Path $RegThisPc -Name '(default)'  -Value "$IconsDir\this_pc.ico,0"

# Apply Winter icon to WinterTheme folder itself
$folderIco = "$IconsDir\folder_winter.ico"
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

[NativeWinterRefresh]::RefreshAll()
Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 700
if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) {
    Start-Process explorer.exe
}
Write-Host "`nWinter Windows 11 Theme applied cleanly (zero background processes)!" -ForegroundColor Green
