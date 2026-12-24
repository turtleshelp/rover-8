# Saves pictures of the plot SHOWN in SolidWorks (open the study tab and show Material Mass first; the API cannot switch
# the active study, and doing so breaks the plot display) to cad\renders\Topo_Cover_<n>pct_*.png
param([string]$Study = '30%')
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = 'C:\CPPS_Topology\Pod_Cover_RD_Guide.SLDPRT'
[string]$out = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\renders'))
$doc = GetP $sw 'ActiveDoc'
if (-not $doc -or [string](Call $doc 'GetPathName') -ne $p) { throw 'open the cover part first' }
$tag = $Study -replace '%', 'pct'
foreach ($v in @(@('*Isometric', 'iso'), @('*Right', 'outside'), @('*Left', 'inside'), @('*Trimetric', 'tri'))) {
    [void](Call $doc 'ShowNamedView2' @($v[0], -1)); [void](Call $doc 'ViewZoomtofit2'); [void](Call $doc 'GraphicsRedraw2'); Start-Sleep 2
    $f = Join-Path $out ("Topo_Cover_{0}_{1}.png" -f $tag, $v[1]); Write-Output ("{0}: {1}" -f (Split-Path $f -Leaf), (Call $doc 'SaveAs3' @([string]$f, 0, 1)))
}
[void](Call $doc 'ShowNamedView2' @('*Isometric', 7)); [void](Call $doc 'ViewZoomtofit2')
