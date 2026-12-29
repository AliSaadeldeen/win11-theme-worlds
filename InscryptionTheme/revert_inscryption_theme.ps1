$ThemeDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir  = Split-Path -Parent $ThemeDir
$ini = Join-Path $ThemeDir 'desktop.ini'
if (Test-Path $ini) { attrib -h -s $ini; Remove-Item $ini -Force -ErrorAction SilentlyContinue; attrib -r $ThemeDir }
& (Join-Path $RootDir 'BerserkTheme\revert_berserk_theme.ps1')
