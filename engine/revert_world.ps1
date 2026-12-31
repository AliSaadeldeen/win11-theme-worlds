<#
.SYNOPSIS
  Unified 1-click clean revert back to your backed-up stock Windows 11 state.
  Restores Desktop wallpaper, Lock Screen, Dark/Light mode, DWM & Accent palette,
  Desktop Colors, and Recycle Bin / This PC icons from engine\backups\backup_state.json.
#>

$ErrorActionPreference = 'Stop'
$EngineDir  = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir    = Split-Path -Parent $EngineDir
$BackupFile = Join-Path $EngineDir 'backups\backup_state.json'

if (-not (Test-Path $BackupFile)) {
    Write-Host "No stock Windows backup found at $BackupFile. Nothing to revert." -ForegroundColor Yellow
    return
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

public static class NativeWorldRevert {
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern bool SystemParametersInfo(int uAction, int uParam, string lpvParam, int fuWinIni);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam, uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);
    [DllImport("shell32.dll")]
    public static extern void SHChangeNotify(int wEventId, uint uFlags, IntPtr dwItem1, IntPtr dwItem2);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern IntPtr FindWindow(string lpClassName, string lpWindowName);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern IntPtr FindWindowEx(IntPtr parent, IntPtr childAfter, string cls, string win);
    [DllImport("user32.dll")]
    public static extern bool PostMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);
    public static void SetWallpaper(string path) { SystemParametersInfo(0x0014, 0, path, 0x03); }
    public static void RefreshAll() {
        UIntPtr res;
        IntPtr HWND_BROADCAST = new IntPtr(0xFFFF);
        SendMessageTimeout(HWND_BROADCAST, 0x001A, UIntPtr.Zero, "ImmersiveColorSet", 0x0002, 1200, out res);
        SendMessageTimeout(HWND_BROADCAST, 0x001A, UIntPtr.Zero, "WindowsThemeElement", 0x0002, 1200, out res);
        SendMessageTimeout(HWND_BROADCAST, 0x031A, UIntPtr.Zero, null, 0x0002, 1200, out res);
        SHChangeNotify(0x08000000, 0x0000, IntPtr.Zero, IntPtr.Zero);
        IntPtr progman = FindWindow("Progman", null);
        IntPtr defview = progman != IntPtr.Zero ? FindWindowEx(progman, IntPtr.Zero, "SHELLDLL_DefView", null) : IntPtr.Zero;
        if (defview != IntPtr.Zero) { PostMessage(defview, 0x0111, new IntPtr(28931), IntPtr.Zero); }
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
        $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
        $asTaskAction  = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
        $storageFile = $asTaskGeneric.MakeGenericMethod([Windows.Storage.StorageFile]).Invoke($null, @([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath))).GetAwaiter().GetResult()
        $null = $asTaskAction.Invoke($null, @([Windows.System.UserProfile.LockScreen]::SetImageFileAsync($storageFile))).GetAwaiter().GetResult()
    } catch {}
}

Write-Host "Restoring stock Windows 11 appearance from backup_state.json..." -ForegroundColor Cyan

foreach ($k in @('AppsUseLightTheme', 'SystemUsesLightTheme', 'ColorPrevalence', 'EnableTransparency')) {
    Set-DwordSafe $RegPersonalize $k $backup.personalize.$k
}
foreach ($k in @('AccentColor', 'ColorizationColor', 'ColorizationAfterglow', 'ColorPrevalence',
                 'EnableWindowColorization', 'ColorizationColorBalance', 'ColorizationAfterglowBalance', 'ColorizationBlurBalance')) {
    Set-DwordSafe $RegDwm $k $backup.dwm.$k
}
Set-DwordSafe $RegAccent 'AccentColorMenu' $backup.explorer_accent.AccentColorMenu
Set-DwordSafe $RegAccent 'StartColorMenu'  $backup.explorer_accent.StartColorMenu
if ($backup.explorer_accent.AccentPalette) {
    [byte[]]$origPalette = $backup.explorer_accent.AccentPalette | ForEach-Object { [byte]$_ }
    Set-ItemProperty -Path $RegAccent -Name 'AccentPalette' -Value $origPalette -Type Binary
}
if ($backup.desktop_colors) {
    foreach ($p in $backup.desktop_colors.PSObject.Properties) {
        Set-ItemProperty -Path $RegColors -Name $p.Name -Value ([string]$p.Value)
    }
}
if ($null -ne $backup.desktop.WallpaperStyle) { Set-ItemProperty -Path $RegDesktop -Name 'WallpaperStyle' -Value ([string]$backup.desktop.WallpaperStyle) }
if ($null -ne $backup.desktop.TileWallpaper)  { Set-ItemProperty -Path $RegDesktop -Name 'TileWallpaper'  -Value ([string]$backup.desktop.TileWallpaper) }
if ($backup.desktop.WallPaper)               { [NativeWorldRevert]::SetWallpaper([string]$backup.desktop.WallPaper) }

if ($null -ne $backup.lock_screen.RotatingLockScreenEnabled -and (Test-Path $RegCdm)) {
    Set-DwordSafe $RegCdm 'RotatingLockScreenEnabled' $backup.lock_screen.RotatingLockScreenEnabled
}
if ($backup.lock_screen.OriginalImageFile) { Set-LockScreenImageNative ([string]$backup.lock_screen.OriginalImageFile) }

if ($backup.icons.recycle_default) { Set-ItemProperty -Path $RegRecycle -Name '(default)' -Value ([string]$backup.icons.recycle_default) }
if ($backup.icons.recycle_empty)   { Set-ItemProperty -Path $RegRecycle -Name 'empty'     -Value ([string]$backup.icons.recycle_empty) }
if ($backup.icons.recycle_full)    { Set-ItemProperty -Path $RegRecycle -Name 'full'      -Value ([string]$backup.icons.recycle_full) }
if ($backup.icons.this_pc_default) { Set-ItemProperty -Path $RegThisPc  -Name '(default)' -Value ([string]$backup.icons.this_pc_default) }

# Clean custom desktop.ini from all world folders
Get-ChildItem (Join-Path $RootDir 'worlds') -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    $ini = Join-Path $_.FullName 'desktop.ini'
    if (Test-Path $ini) { attrib -h -s $ini; Remove-Item $ini -Force -ErrorAction SilentlyContinue; attrib -r $_.FullName }
}

# Gentle shell/icon refresh without force-killing explorer.exe
[NativeWorldRevert]::RefreshAll()
Write-Host "Original Windows 11 appearance restored cleanly!" -ForegroundColor Green
