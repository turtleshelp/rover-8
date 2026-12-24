# Replace the 60 % and 80 % guide studies by copies of the finished 30 % study (loads, fixtures, symmetry, preserved
# region, mesh) and change only the mass reduction. Works on the part already open in SolidWorks.
param([int[]]$Reductions = @(60, 80), [string]$Source = '30%')
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = 'C:\CPPS_Topology\Pod_Cover_RD_Guide.SLDPRT'
$doc = GetP $sw 'ActiveDoc'; if ([string](Call $doc 'GetPathName') -ne $p) { throw 'SAFETY: active document is not the guide part' }
$add = Call $sw 'GetAddInObject' @('SldWorks.Simulation'); $cw = GetP $add 'CosmosWorks'; $cdoc = GetP $cw 'ActiveDoc'; $smg = GetP $cdoc 'StudyManager'
function CallRef($o, $m, [object[]]$a) { $pm = New-Object Reflection.ParameterModifier $a.Count; $pm[$a.Count - 1] = $true; $res = [System.__ComObject].InvokeMember($m, $BF::InvokeMethod, $null, $o, $a, @($pm), $null, $null); return @($res, $a[$a.Count - 1]) }
function Names { $l = @(); for ($i = 0; $i -lt (GetP $smg 'StudyCount'); $i++) { $l += [string](GetP (Call $smg 'GetStudy' @([int]$i)) 'Name') }; , $l }
foreach ($red in $Reductions) {
    $n = "$red%"
    if ((Names) -contains $n) { Write-Output "delete $n : $(Call $smg 'DeleteStudy' @($n))" }
    $r = CallRef $smg 'DuplicateStudy2' @($Source, $n, 'Default', 0, $true, $false, 0); Write-Output "duplicate $Source -> $n : err $($r[1])"
    $st = $null; for ($i = 0; $i -lt (GetP $smg 'StudyCount'); $i++) { $o = Call $smg 'GetStudy' @([int]$i); if ([string](GetP $o 'Name') -eq $n) { $st = $o } }
    if (-not $st) { throw "study $n not found after duplicate" }
    $tm = GetP $st 'TopologyStudyManager'; $mcO = $null
    foreach ($nm in 'Mass Constraint 1', 'Mass Constraint1', 'MassConstraint1', '') { $g = CallRef $tm 'GetMassConstraint' @($nm, 0); if ($g[0]) { $mcO = $g[0]; Write-Output "  mass constraint found as '$nm'"; break } }
    if (-not $mcO) { Write-Output "  MASS CONSTRAINT NOT FOUND in $n - set it by hand"; continue }
    Call $mcO 'BeginEdit' | Out-Null; $a1 = Call $mcO 'SetMassPreference' @(1); $a2 = Call $mcO 'SetValue' @([double]$red); $a3 = Call $mcO 'EndEdit'
    Write-Output "  mass -$red %: pref $a1 value $a2 end $a3"
}
Write-Output ("studies now: " + ((Names) -join ', '))
Write-Output "save: $(Call $doc 'Save2' @($true))"
