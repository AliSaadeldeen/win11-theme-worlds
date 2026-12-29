<#
.SYNOPSIS
  Zero-bloat, 100% native & reversible Inscryption World (Cabin Noir) Windows 11 Theme Applier.
  Auto-backs up stock Windows on first run via ..\engine\ensure_windows_backup.ps1.
#>

$ErrorActionPreference = 'Stop'
$ThemeDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir    = Split-Path -Parent $ThemeDir
$WallPath   = Join-Path $ThemeDir 'assets\inscryption_wallpaper.png'
$LockPath   = Join-Path $ThemeDir 'assets\inscryption_lockscreen.png'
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

public static class NativeInscryptionRefresh {
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern bool SystemParametersInfo(int uAction, int uParam, string lpvParam, int fuWinIni);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam, uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);
    [DllImport("shell32.dll")]
    public static extern void SHChangeNotify(int wEventId, uint uFlags, IntPtr dwItem1, IntPtr dwItem2);
    public static void SetWallpaper(string path) { SystemParametersInfo(0x0014, 0, path, 0x03); }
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
        $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
        $asTaskAction  = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
        $storageFile = $asTaskGeneric.MakeGenericMethod([Windows.Storage.StorageFile]).Invoke($null, @([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath))).GetAwaiter().GetResult()
        $null = $asTaskAction.Invoke($null, @([Windows.System.UserProfile.LockScreen]::SetImageFileAsync($storageFile))).GetAwaiter().GetResult()
    } catch { Write-Warning "WinRT LockScreen note: $($_.Exception.Message)" }
}

Write-Host "Applying Inscryption World Dark Mode, walnut-glass Taskbar & Candle Amber (#E08E45) accent..." -ForegroundColor DarkYellow
Set-ItemProperty -Path $RegPersonalize -Name 'AppsUseLightTheme'    -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'SystemUsesLightTheme' -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'ColorPrevalence'      -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'EnableTransparency'   -Value 1 -Type DWord

# Dim Candle Amber #E08E45 (R=224, G=142, B=69)
$accentAbgr = [BitConverter]::ToInt32([byte[]](0xE0, 0x8E, 0x45, 0xFF), 0)
$startAbgr  = [BitConverter]::ToInt32([byte[]](0x3D, 0x26, 0x14, 0xFF), 0)
$colorArgb  = [BitConverter]::ToInt32([byte[]](0x45, 0x8E, 0xE0, 0xC4), 0)

[byte[]]$inPalette = @(
    248, 212, 168, 0,
    240, 178, 114, 0,
    224, 142,  69, 0,
    182, 108,  46, 0,
    132,  76,  32, 0,
     84,  48,  20, 0,
     42,  28,  18, 0,
    224, 142,  69, 0
)

Set-ItemProperty -Path $RegDwm -Name 'AccentColor'              -Value $accentAbgr -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorizationColor'        -Value $colorArgb  -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorizationAfterglow'    -Value $colorArgb  -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorPrevalence'          -Value 0           -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'EnableWindowColorization' -Value 0           -Type DWord

New-Item -Path $RegAccent -Force | Out-Null
Set-ItemProperty -Path $RegAccent -Name 'AccentColorMenu' -Value $accentAbgr -Type DWord
Set-ItemProperty -Path $RegAccent -Name 'StartColorMenu'  -Value $startAbgr  -Type DWord
Set-ItemProperty -Path $RegAccent -Name 'AccentPalette'   -Value $inPalette  -Type Binary

Set-ItemProperty -Path $RegColors -Name 'Background'       -Value '24 18 14'
Set-ItemProperty -Path $RegColors -Name 'Hilight'          -Value '224 142 69'
Set-ItemProperty -Path $RegColors -Name 'HotTrackingColor' -Value '92 112 94'

Set-ItemProperty -Path $RegDesktop -Name 'WallpaperStyle' -Value '10'
Set-ItemProperty -Path $RegDesktop -Name 'TileWallpaper'  -Value '0'
[NativeInscryptionRefresh]::SetWallpaper($WallPath)

if (Test-Path $RegCdm) { Set-ItemProperty -Path $RegCdm -Name 'RotatingLockScreenEnabled' -Value 0 -Type DWord -ErrorAction SilentlyContinue }
Set-LockScreenImageNative $LockPath

New-Item -Path $RegRecycle -Force | Out-Null
Set-ItemProperty -Path $RegRecycle -Name '(default)' -Value "$IconsDir\recycle_full.ico,0"
Set-ItemProperty -Path $RegRecycle -Name 'empty'     -Value "$IconsDir\recycle_empty.ico,0"
Set-ItemProperty -Path $RegRecycle -Name 'full'      -Value "$IconsDir\recycle_full.ico,0"
New-Item -Path $RegThisPc -Force | Out-Null
Set-ItemProperty -Path $RegThisPc -Name '(default)'  -Value "$IconsDir\this_pc.ico,0"

$folderIco = "$IconsDir\folder_inscryption.ico"
if (Test-Path $folderIco) {
    $desktopIni = Join-Path $ThemeDir 'desktop.ini'
    if (Test-Path $desktopIni) { attrib -h -s $desktopIni }
    "[.ShellClassInfo]`r`nIconResource=$folderIco,0" | Set-Content -Path $desktopIni -Encoding ASCII
    attrib +h +s $desktopIni; attrib +r $ThemeDir
}

[NativeInscryptionRefresh]::RefreshAll()
Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 700
if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe }
Write-Host "`nInscryption World Windows 11 Theme applied cleanly!" -ForegroundColor Green
