# REDESIGN: list every component with origin and bounding box (mm) and the existing configurations/exploded views.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if (-not ([string](Call $asm 'GetPathName')).StartsWith($script:ND)) { throw 'SAFETY: not the Redesign assembly' }
"configs: " + ((Call $asm 'GetConfigurationNames') -join ', ')
$cfg = Call $asm 'GetActiveConfiguration'; "active: " + (GetP $cfg 'Name')
"explode views: " + ((Call $asm 'GetExplodedViewNames2' @([string](GetP $cfg 'Name'))) -join ', ')
foreach ($c in @(Call $asm 'GetComponents' @($true))) {
    $t = GetP (GetP $c 'Transform2') 'ArrayData'; $b = Call $c 'GetBox' @($false, $false)
    "{0,-28} o=({1,7:N1} {2,7:N1} {3,6:N1})  box x[{4,6:N1} {5,6:N1}] y[{6,6:N1} {7,6:N1}] z[{8,6:N1} {9,6:N1}]  fixed={10}" -f (GetP $c 'Name2'), ($t[9]*1000), ($t[10]*1000), ($t[11]*1000), ($b[0]*1000), ($b[3]*1000), ($b[1]*1000), ($b[4]*1000), ($b[2]*1000), ($b[5]*1000), (Call $c 'IsFixed')
}
