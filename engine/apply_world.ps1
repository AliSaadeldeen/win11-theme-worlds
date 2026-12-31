<#
.SYNOPSIS
  Unified zero-bloat, 100% native Windows 11 World Theme Applier (supports all 7 worlds).
  Usage: powershell -NoProfile -ExecutionPolicy Bypass -File engine\apply_world.ps1 -World berserk
#>

param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('berserk','winter','doom','daredevil','tva','onepiece','inscryption','sekiro','eldenring')]
    [string]$World,
    [switch]$RestartExplorer
)

$ErrorActionPreference = 'Stop'
$EngineDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir   = Split-Path -Parent $EngineDir
$WorldDir  = Join-Path $RootDir "worlds\$World"
$WallPath  = Join-Path $WorldDir "assets\${World}_wallpaper.png"
$LockPath  = Join-Path $WorldDir "assets\${World}_lockscreen.png"
$IconsDir  = Join-Path $WorldDir 'icons'

$WorldSpecs = @{
    berserk = @{
        Label = 'Berserk World'
        AccentRgb = @(0xA3, 0x16, 0x21)
        StartRgb  = @(0x3A, 0x0C, 0x12)
        BgColor   = '11 12 16'; Hilight = '163 22 33'; HotTrack = '196 43 56'
        Palette   = @(240,138,146,0, 220,80,92,0, 196,43,56,0, 163,22,33,0, 112,16,24,0, 58,12,18,0, 34,7,11,0, 163,22,33,0)
    }
    winter = @{
        Label = 'Winter World'
        AccentRgb = @(0x38, 0x98, 0xD6)
        StartRgb  = @(0x0E, 0x26, 0x3E)
        BgColor   = '8 17 29'; Hilight = '56 152 214'; HotTrack = '110 203 255'
        Palette   = @(210,240,255,0, 158,220,255,0, 110,203,255,0, 56,152,214,0, 32,92,138,0, 14,38,62,0, 9,24,42,0, 56,152,214,0)
    }
    doom = @{
        Label = 'Doom World'
        AccentRgb = @(0x1F, 0x8A, 0x4C)
        StartRgb  = @(0x0D, 0x2E, 0x1C)
        BgColor   = '16 20 18'; Hilight = '31 138 76'; HotTrack = '46 204 113'
        Palette   = @(166,240,198,0, 102,224,152,0, 46,204,113,0, 31,138,76,0, 20,88,48,0, 13,46,28,0, 8,28,18,0, 31,138,76,0)
    }
    daredevil = @{
        Label = 'Daredevil World'
        AccentRgb = @(0xC8, 0x1D, 0x25)
        StartRgb  = @(0x34, 0x0C, 0x10)
        BgColor   = '11 11 14'; Hilight = '200 29 37'; HotTrack = '255 90 95'
        Palette   = @(255,148,152,0, 255,90,95,0, 228,46,54,0, 200,29,37,0, 128,18,24,0, 52,12,16,0, 30,8,11,0, 200,29,37,0)
    }
    tva = @{
        Label = 'TVA World'
        AccentRgb = @(0xD4, 0x8B, 0x28)
        StartRgb  = @(0x3A, 0x26, 0x0E)
        BgColor   = '20 17 14'; Hilight = '212 139 40'; HotTrack = '244 201 93'
        Palette   = @(252,224,152,0, 244,201,93,0, 230,168,62,0, 212,139,40,0, 136,86,24,0, 58,38,14,0, 36,23,9,0, 212,139,40,0)
    }
    onepiece = @{
        Label = 'One Piece World'
        AccentRgb = @(0xF5, 0xB7, 0x00)
        StartRgb  = @(0x20, 0x1C, 0x38)
        BgColor   = '26 27 46'; Hilight = '245 183 0'; HotTrack = '155 93 229'
        Palette   = @(255,236,158,0, 255,212,82,0, 245,183,0,0, 214,156,0,0, 120,86,24,0, 32,28,56,0, 20,18,38,0, 245,183,0,0)
    }
    inscryption = @{
        Label = 'Inscryption World'
        AccentRgb = @(0x5E, 0x9E, 0x72)
        StartRgb  = @(0x18, 0x28, 0x1E)
        BgColor   = '21 20 18'; Hilight = '94 158 114'; HotTrack = '148 214 166'
        Palette   = @(198,240,210,0, 152,216,170,0, 118,186,138,0, 94,158,114,0, 56,98,70,0, 24,40,30,0, 16,26,20,0, 94,158,114,0)
    }
    sekiro = @{
        Label = 'Sekiro World'
        AccentRgb = @(0xE0, 0x46, 0x3A)
        StartRgb  = @(0x34, 0x12, 0x18)
        BgColor   = '18 17 20'; Hilight = '224 70 58'; HotTrack = '244 184 196'
        Palette   = @(252,216,224,0, 244,184,196,0, 234,114,108,0, 224,70,58,0, 138,38,34,0, 52,18,24,0, 32,12,16,0, 224,70,58,0)
    }
    eldenring = @{
        Label = 'Elden Ring World'
        AccentRgb = @(0x7F, 0xD8, 0xBE)
        StartRgb  = @(0x0E, 0x2C, 0x2E)
        BgColor   = '10 23 31'; Hilight = '127 216 190'; HotTrack = '232 201 122'
        Palette   = @(226,252,244,0, 178,238,220,0, 127,216,190,0, 86,176,154,0, 44,106,96,0, 14,44,46,0, 9,28,31,0, 127,216,190,0)
    }
}

$spec = $WorldSpecs[$World]
& (Join-Path $EngineDir 'ensure_windows_backup.ps1')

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

public static class NativeWorldRefresh {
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

function Set-LockScreenImageNative([string]$ImagePath) {
    if (-not (Test-Path $ImagePath)) { return }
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

Write-Host "Applying $($spec.Label) native Windows 11 theme..." -ForegroundColor Cyan

# Dark mode + high-contrast smoky neutral dark Taskbar by default (opt-in world tint via Taskbar Studio)
$taskbarTintVal = 0
$prefsPath = Join-Path $EngineDir 'backups\vfx_prefs.json'
if (Test-Path $prefsPath) {
    try {
        $pObj = Get-Content -Path $prefsPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($null -ne $pObj.taskbar_world_tint -and [bool]$pObj.taskbar_world_tint) {
            $taskbarTintVal = 1
        }
    } catch {}
}

Set-ItemProperty -Path $RegPersonalize -Name 'AppsUseLightTheme'    -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'SystemUsesLightTheme' -Value 0 -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'ColorPrevalence'      -Value $taskbarTintVal -Type DWord
Set-ItemProperty -Path $RegPersonalize -Name 'EnableTransparency'   -Value 1 -Type DWord

$a = $spec.AccentRgb
$s = $spec.StartRgb
$accentAbgr = [BitConverter]::ToInt32([byte[]]($a[0], $a[1], $a[2], 0xFF), 0)
$startAbgr  = [BitConverter]::ToInt32([byte[]]($s[0], $s[1], $s[2], 0xFF), 0)
$colorArgb  = [BitConverter]::ToInt32([byte[]]($a[2], $a[1], $a[0], 0xC4), 0)
[byte[]]$palBytes = $spec.Palette | ForEach-Object { [byte]$_ }

Set-ItemProperty -Path $RegDwm -Name 'AccentColor'              -Value $accentAbgr -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorizationColor'        -Value $colorArgb  -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorizationAfterglow'    -Value $colorArgb  -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'ColorPrevalence'          -Value 0           -Type DWord
Set-ItemProperty -Path $RegDwm -Name 'EnableWindowColorization' -Value 0           -Type DWord

New-Item -Path $RegAccent -Force | Out-Null
Set-ItemProperty -Path $RegAccent -Name 'AccentColorMenu' -Value $accentAbgr -Type DWord
Set-ItemProperty -Path $RegAccent -Name 'StartColorMenu'  -Value $startAbgr  -Type DWord
Set-ItemProperty -Path $RegAccent -Name 'AccentPalette'   -Value $palBytes   -Type Binary

Set-ItemProperty -Path $RegColors -Name 'Background'       -Value $spec.BgColor
Set-ItemProperty -Path $RegColors -Name 'Hilight'          -Value $spec.Hilight
Set-ItemProperty -Path $RegColors -Name 'HotTrackingColor' -Value $spec.HotTrack

Set-ItemProperty -Path $RegDesktop -Name 'WallpaperStyle' -Value '10'
Set-ItemProperty -Path $RegDesktop -Name 'TileWallpaper'  -Value '0'
[NativeWorldRefresh]::SetWallpaper($WallPath)

if (Test-Path $RegCdm) { Set-ItemProperty -Path $RegCdm -Name 'RotatingLockScreenEnabled' -Value 0 -Type DWord -ErrorAction SilentlyContinue }
Set-LockScreenImageNative $LockPath

New-Item -Path $RegRecycle -Force | Out-Null
Set-ItemProperty -Path $RegRecycle -Name '(default)' -Value "$IconsDir\recycle_full.ico,0"
Set-ItemProperty -Path $RegRecycle -Name 'empty'     -Value "$IconsDir\recycle_empty.ico,0"
Set-ItemProperty -Path $RegRecycle -Name 'full'      -Value "$IconsDir\recycle_full.ico,0"
New-Item -Path $RegThisPc -Force | Out-Null
Set-ItemProperty -Path $RegThisPc -Name '(default)'  -Value "$IconsDir\this_pc.ico,0"

$folderIco = "$IconsDir\folder_${World}.ico"
if (Test-Path $folderIco) {
    $desktopIni = Join-Path $WorldDir 'desktop.ini'
    if (Test-Path $desktopIni) { attrib -h -s $desktopIni }
    "[.ShellClassInfo]`r`nIconResource=$folderIco,0" | Set-Content -Path $desktopIni -Encoding ASCII
    attrib +h +s $desktopIni; attrib +r $WorldDir
}

# Gentle shell/icon refresh (NEVER force-kills explorer.exe on routine world switches -> zero RAM/SSD thrashing!)
[NativeWorldRefresh]::RefreshAll()
if ($RestartExplorer) {
    Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 700
    if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe }
}
Write-Host "$($spec.Label) native Windows 11 theme applied cleanly!" -ForegroundColor Green
