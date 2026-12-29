<#
.SYNOPSIS
  Cleanly reverts the Winter Windows 11 theme back to your backed-up stock Windows state.
#>

$ThemeDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir    = Split-Path -Parent $ThemeDir
$desktopIni = Join-Path $ThemeDir 'desktop.ini'
if (Test-Path $desktopIni) {
    attrib -h -s $desktopIni
    Remove-Item $desktopIni -Force -ErrorAction SilentlyContinue
    attrib -r $ThemeDir
}
& (Join-Path $RootDir 'BerserkTheme\revert_berserk_theme.ps1')
