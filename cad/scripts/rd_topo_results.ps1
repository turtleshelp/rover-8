# Reads the topology studies of the tub (made by rd_topo_tub.ps1): plot names, min factor of safety, stress and
# displacement where the API gives them, and saves a picture of each result plot to cad\renders\Topo_Tub_*.png.
param([string]$Study = '')
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = 'C:\CPPS_Topology\Tub_RD_Topology.SLDPRT'
[string]$out = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\renders'))
$doc = GetP $sw 'ActiveDoc'
if (-not $doc -or [string](Call $doc 'GetPathName') -ne $p) { Call $sw 'CloseAllDocuments' @($true) | Out-Null; $doc = Call $sw 'OpenDoc' @($p, 1) }
$cw = GetP (Call $sw 'GetAddInObject' @('SldWorks.Simulation')) 'CosmosWorks'; $smg = GetP (GetP $cw 'ActiveDoc') 'StudyManager'
function CallRef($o, $m, [object[]]$a) { $pm = New-Object Reflection.ParameterModifier $a.Count; $pm[$a.Count - 1] = $true; $r = [System.__ComObject].InvokeMember($m, $BF::InvokeMethod, $null, $o, $a, @($pm), $null, $null); return @($r, $a[$a.Count - 1]) }
$n = GetP $smg 'StudyCount'
for ($i = 0; $i -lt $n; $i++) {
    $st = Call $smg 'GetStudy' @([int]$i); $name = [string](GetP $st 'Name')
    if ($Study -and $name -ne $Study) { continue }
    SetP $smg 'ActiveStudy' $i
    $res = GetP $st 'Results'
    if (-not $res) { Write-Output "$name : no results"; continue }
    $plots = @(Call $res 'GetPlotNames'); Write-Output ("{0}: plots {1}" -f $name, ($plots -join ', '))
    foreach ($kind in @(@('FOS', 4, 0), @('stress', 2, 0), @('displacement', 1, 3))) {
        try { $r = CallRef $res 'CreatePlot' @([int]$kind[1], [int]$kind[2], [int]0, $false, [int]0); if ($r[0]) { $mm = @(CallRef $r[0] 'GetMinMaxResultValues' @([int]0))[0]; Write-Output ("  {0}: min {1:G4} max {2:G4}  (err {3})" -f $kind[0], $mm[1], $mm[3], $r[1]) } else { Write-Output "  $($kind[0]): plot err $($r[1])" } }
        catch { Write-Output "  $($kind[0]): $($_.Exception.InnerException.Message)" }
    }
    $plots = @(Call $res 'GetPlotNames')
    foreach ($pl in $plots) {
        try { [void](Call $res 'ActivatePlot' @([string]$pl)) } catch { continue }
        [void](Call $doc 'ShowNamedView2' @('*Isometric', 7)); [void](Call $doc 'ViewZoomtofit2'); [void](Call $doc 'GraphicsRedraw2'); Start-Sleep 2
        $f = Join-Path $out ("Topo_Tub_{0}_{1}.png" -f ($name -replace '%', 'pct'), ($pl -replace '[^\w]', ''))
        Write-Output ("  picture {0}: {1}" -f (Split-Path $f -Leaf), (Call $doc 'SaveAs3' @([string]$f, 0, 1)))
    }
}
