# Topology study of the tub (Tub_RD), following a standard topology-study guide.
# Works on a COPY of SolidWorks\Tub_RD.SLDPRT in C:\CPPS_Topology (outside OneDrive: Simulation writes large
# temp/result files next to the part and failed inside OneDrive). The assembly part is never touched.
# Creates one Topology Study per mass reduction (default 30, 60, 80 %), runs it and prints the min factor of safety.
# Load case (dynamic factor 3 for bumps on the weights; stall torque for the motors), see docs\calculations\Topology_Tub.md
param([int[]]$Reductions = @(30, 60, 80), [switch]$SetupOnly, [double]$ElementSize = 0)
. (Join-Path $PSScriptRoot 'rd_common.ps1')
$ErrorActionPreference = 'Stop'
[string]$p = 'C:\CPPS_Topology\Tub_RD_Topology.SLDPRT'
if (-not (Test-Path $p)) { throw "missing $p (copy of SolidWorks\Tub_RD.SLDPRT)" }
Call $sw 'CloseAllDocuments' @($true) | Out-Null
$doc = Call $sw 'OpenDoc' @($p, 1); if (-not $doc) { throw "cannot open $p" }
if ([string](Call $doc 'GetPathName') -ne $p) { throw 'SAFETY: wrong document' }
$add = Call $sw 'GetAddInObject' @('SldWorks.Simulation')
if (-not $add) { [void](Call $sw 'LoadAddIn' @('C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\Simulation\cosworks.dll')); $add = Call $sw 'GetAddInObject' @('SldWorks.Simulation') }
$cw = GetP $add 'CosmosWorks'; $cdoc = GetP $cw 'ActiveDoc'; $smg = GetP $cdoc 'StudyManager'
$want = @($Reductions | ForEach-Object { "$_%" })   # replace only the studies being rebuilt; keep the others (and their results)
for ($i = (GetP $smg 'StudyCount') - 1; $i -ge 0; $i--) { $o0 = Call $smg 'GetStudy' @([int]$i); $n0 = [string](GetP $o0 'Name'); if ($want -contains $n0) { [void](Call $smg 'DeleteStudy' @($n0)); Write-Output "deleted old study $n0" } }
function Ref([object[]]$a, [int]$i) { $r = New-Object Reflection.ParameterModifier $a.Count; $r[$i] = $true; return , @($r) }
function CallRef($o, $m, [object[]]$a) { for ($i = 0; $i -lt $a.Count; $i++) { if ($a[$i] -is [System.Management.Automation.PSObject]) { $a[$i] = $a[$i].PSObject.BaseObject } }; $pm = New-Object Reflection.ParameterModifier $a.Count; $pm[$a.Count - 1] = $true; try { $res = [System.__ComObject].InvokeMember($m, $BF::InvokeMethod, $null, $o, $a, @($pm), $null, $null) } catch { throw "$m failed ($(($a | ForEach-Object { if ($_ -eq $null) { 'null' } else { $_.GetType().Name } }) -join ',')): $($_.Exception.InnerException.Message)" }; return @($res, $a[$a.Count - 1]) }

# ---- faces by geometry (mm) ----
$body = @(Call $doc 'GetBodies2' @(0, $true))[0]
$FL = @(); foreach ($fc0 in @(Call $body 'GetFaces')) {
    $s = Call $fc0 'GetSurface'; $bx = @(Call $fc0 'GetBox') | ForEach-Object { $_ * 1000 }
    $o = [pscustomobject]@{ F = $fc0; A = (Call $fc0 'GetArea') * 1e6; D = 0; Ax = ''; Pl = $false; X = ($bx[0] + $bx[3]) / 2; Y = ($bx[1] + $bx[4]) / 2; Z = ($bx[2] + $bx[5]) / 2; Z0 = $bx[2]; Z1 = $bx[5]; X0 = $bx[0]; X1 = $bx[3] }
    if (Call $s 'IsCylinder') { $q = @(GetP $s 'CylinderParams'); $o.D = [math]::Round($q[6] * 2000, 1); $o.Ax = if ([math]::Abs($q[4]) -gt 0.9) { 'Y' } elseif ([math]::Abs($q[5]) -gt 0.9) { 'Z' } else { 'X' } }
    if (Call $s 'IsPlane') { $o.Pl = $true }
    $FL += $o }
function DW($x) { , [object[]]@($x | ForEach-Object { $b = if ($_ -is [System.Management.Automation.PSObject]) { $_.PSObject.BaseObject } else { $_ }; [System.Runtime.InteropServices.DispatchWrapper]::new($b) }) }
function Pick([scriptblock]$w, [int]$n) { $r = @($FL | Where-Object $w); if ($r.Count -ne $n) { throw "face selection gave $($r.Count), expected $n" }; return , @($r | ForEach-Object { $_.F }) }
$fxBear  = Pick { $_.D -eq 10.4 -and $_.Ax -eq 'Y' } 8                   # wheel-gear bearing holes (inner bearings)
$fxPins  = Pick { $_.D -eq 5.4 -and $_.Ax -eq 'Y' } 6                    # cover pin holes (outer bearings come in here)
$ldRim   = Pick { $_.Pl -and $_.Z0 -gt 51.4 -and $_.Z1 -lt 51.6 -and $_.A -gt 2000 } 1   # wall top: the plate sits here
$ldRail  = Pick { $_.Pl -and $_.Z0 -gt 18.9 -and $_.Z1 -lt 19.1 -and $_.A -gt 300 } 1   # drawer rail tops
$ldScrew = Pick { $_.D -eq 3.6 -and $_.Ax -eq 'Y' } 4                    # TT motor screw holes
$ldIdler = Pick { $_.D -eq 8.4 -and $_.Ax -eq 'Y' } 4                    # idler bearing holes
$shaftP  = Pick { $_.D -eq 12.0 -and $_.Ax -eq 'Y' -and $_.Y -gt 0 } 1   # motor shaft holes (torque axis)
$shaftN  = Pick { $_.D -eq 12.0 -and $_.Ax -eq 'Y' -and $_.Y -lt 0 } 1
$scrP = @($FL | Where-Object { $_.D -eq 3.6 -and $_.Y -gt 0 } | ForEach-Object { $_.F }); $scrN = @($FL | Where-Object { $_.D -eq 3.6 -and $_.Y -lt 0 } | ForEach-Object { $_.F })
# extra preserved regions: holes for motor shaft and nub, plate pins and corner columns, switch cut-out, drawer opening and lock boss, rails
$keep = @($FL | Where-Object {
    ($_.D -in 12.0, 4.4, 3.1, 8.0) -or
    ($_.X1 -lt -111.6 -and $_.Y -lt -35 -and $_.Y -gt -55 -and $_.A -lt 200) -or                 # switch cut-out
    ($_.X1 -lt -111.6 -and [math]::Abs($_.Y) -gt 32 -and [math]::Abs($_.Y) -lt 34 -and $_.Z1 -lt 37) -or   # drawer opening sides
    ($_.X1 -lt -111.6 -and $_.X0 -gt -114.2 -and $_.Z0 -gt 36 -and $_.Z1 -lt 37 -and $_.A -lt 200) -or     # drawer opening top
    ($_.X0 -lt -114.2) -or                                                                       # drawer lock boss
    ($_.Z1 -lt 19.1 -and $_.Z0 -gt 15.9 -and $_.X1 -lt -45 -and $_.A -lt 300)                  # rail sides and stop
} | ForEach-Object { $_.F })
Write-Output ("faces: {0} total, keep {1}" -f $FL.Count, $keep.Count)
$planeXZ = Call $doc 'FeatureByName' @('Right Plane')   # normal Y in this template -> mid plane of the tub
$planeXY = Call $doc 'FeatureByName' @('Top Plane')     # normal Z (up)

# ---- loads (N, SI) ----
$g = 9.81; $k = 3.0
$Wplate = 0.210 * $g * $k; $Wdrawer = 0.125 * $g * $k; $Wmotors = 0.064 * $g * $k; $Fidler = 1.0; $Tstall = 0.0585

function Setup([string]$name, [double]$red) {
    $e = 0; $r = CallRef $smg 'CreateNewStudy3' @($name, 13, 0, $e); $st = $r[0]; if (-not $st) { throw "CreateNewStudy3 failed: $($r[1])" }
    # material: PLA (custom, like the guide copies ABS and edits it)
    $sm = GetP $st 'SolidManager'; $c = (CallRef $sm 'GetComponentAt' @(0, 0))[0]; $sb = (CallRef $c 'GetSolidBodyAt' @(0, 0))[0]
    $m = Call $sb 'GetDefaultMaterial'; SetP $m 'MaterialUnits' 0; SetP $m 'MaterialName' 'PLA'; SetP $m 'Category' 'Plastic'
    foreach ($kv in @(@('EX', 3.5e9), @('NUXY', 0.36), @('GXY', 1.29e9), @('DENS', 1240.0), @('SIGXT', 57e6), @('SIGYLD', 50e6), @('KX', 0.13), @('C', 1800.0), @('ALPX', 6.8e-5))) { Call $m 'SetPropertyByName' @($kv[0], [double]$kv[1], 0) | Out-Null }
    [void](Call $sb 'SetSolidBodyMaterial' @($m))
    $lr = GetP $st 'LoadsAndRestraintsManager'
    $r = CallRef $lr 'AddRestraint' @(0, (DW ($fxBear + $fxPins)), $NoCallout, 0); Write-Host "  fixture: err $($r[1])"
    # normal forces (into the face) on horizontal faces = weights
    foreach ($L in @(@($ldRim, $Wplate, 'plate + electronics'), @($ldRail, $Wdrawer, 'drawer + battery'))) {
        $r = CallRef $lr 'AddForce3' @(1, 0, 0, 0, 0, 0, $null, [double[]]@(0, 0, 0, 0, 0, 0), $false, $false, 0, 0, 0, [double]$L[1], [int[]]@(0, 0, 0, 0, 0, 0), $false, $false, (DW $L[0]), $NoCallout, $false, 0)
        Write-Host ("  {0}: {1:N2} N, err {2}" -f $L[2], $L[1], $r[1]) }
    # vertical forces on holes: component along the Top Plane normal (-Z)
    foreach ($L in @(@($ldScrew, $Wmotors, 'motor weight'), @($ldIdler, (4 * $Fidler), 'idler tooth forces'))) {
        $r = CallRef $lr 'AddForce3' @(0, 0, 0, 0, 0, 0, $null, [double[]]@(0, 0, (-$L[1]), 0, 0, 0), $false, $false, 0, 0, 0, 0.0, [int[]]@(0, 0, 1, 0, 0, 0), $false, $false, (DW $L[0]), $planeXY, $false, 0)
        if ($r[0]) { $fo = $r[0]; Call $fo 'ForceBeginEdit' | Out-Null; SetP $fo 'Unit' 0; [void](Call $fo 'ForceEndEdit') }
        Write-Host ("  {0}: {1:N2} N total, err {2}" -f $L[2], $L[1], $r[1]) }
    # motor reaction torque on the two screw holes of each motor, about the shaft axis
    foreach ($T in @(@($scrP, $shaftP[0]), @($scrN, $shaftN[0]))) {
        $r = CallRef $lr 'AddForce3' @(2, 0, 0, 0, 0, 0, $null, [double[]]@(0, 0, 0, 0, 0, 0), $false, $false, 0, 0, 0, $Tstall, [int[]]@(0, 0, 0, 0, 0, 0), $false, $false, (DW $T[0]), $T[1], $false, 0)
        Write-Host ("  motor torque {0} N.m, err {1}" -f $Tstall, $r[1]) }
    $r = CallRef $lr 'AddGravity' @($planeXY, 0); $gr = $r[0]
    if ($gr) { Call $gr 'GravityBeginEdit' | Out-Null; [void](Call $gr 'SetGravitationalAcclerationValues' @(0.0, 0.0, (-$g * $k))); Call $gr 'GravityEndEdit' | Out-Null }
    Write-Host "  gravity x$k : err $($r[1])"
    # goal, constraints, manufacturing controls
    $tm = GetP $st 'TopologyStudyManager'
    Write-Host "  topology manager begin edit: $(Call $tm 'BeginEdit')"
    Write-Host "  goal: $(Call $tm 'CreateGoal' @(0))"
    $fc = CallRef $tm 'CreateFactorOfSafetyConstraint' @(0); $fo = $fc[0]
    Write-Host "  FOS create err $($fc[1]), object: $(if ($fo) { $fo.GetType().FullName } else { 'null' })"; try { [void][System.__ComObject].InvokeMember('SetComponent', $BF::InvokeMethod, $null, $fo, [object[]]@([int]0)) } catch { Write-Host "  SetComponent: $($_.Exception.InnerException.Message)" }
    Call $fo 'BeginEdit' | Out-Null; $b1 = Call $fo 'SetComparator' @(1); $b2 = Call $fo 'SetValue' @(1.25); $b3 = Call $fo 'EndEdit'
    Write-Host "  FOS > 1.25: create $($fc[1]) comp $b1 value $b2 end $b3"
    $mc = @($null, 'default'); $mcO = $null   # the goal already made the default mass constraint
    if (-not $mcO) { foreach ($nm in 'Mass Constraint 1', 'Mass Constraint1', 'MassConstraint1', 'Mass Constraint1 (-Default-)', 'Mass Constraint 1 (-Default-)', '') { $g0 = CallRef $tm 'GetMassConstraint' @($nm, 0); Write-Host "  get '$nm': err $($g0[1])"; if ($g0[0]) { $mcO = $g0[0]; break } } }
    if (-not $mcO) { throw "no mass constraint (create err $($mc[1]))" }
    Call $mcO 'BeginEdit' | Out-Null; $a1 = Call $mcO 'SetMassPreference' @(1); $a2 = Call $mcO 'SetValue' @([double]$red); $a3 = Call $mcO 'EndEdit'
    Write-Host "  mass -$red %: create $($mc[1]) pref $a1 value $a2 end $a3"
    # symmetry control is left out: through the API every plane is rejected (error 4), and the tub is not
    # mirror-symmetric anyway (switch cut-out on one side). The loads are symmetric, so the result is nearly symmetric.
    $pr = CallRef $tm 'CreatePreservedRegionControl' @(0); $po = $pr[0]
    Write-Host "  preserved create err $($pr[1]) obj $([bool]$po)"
    Call $po 'BeginEdit' | Out-Null; $d1 = Call $po 'SelectFaces' @(, (DW $keep)); $d2 = Call $po 'EndEdit'
    Write-Host "  preserved region ($($keep.Count) faces): create $($pr[1]) select $d1 end $d2"
    Write-Host "  topology manager end edit: $(Call $tm 'EndEdit')"
    # mesh (guide: lower density); element size in mm
    $ms = GetP $st 'Mesh'; $es = 0.0; $tol = 0.0; $rr = [object[]]@(0, $es, $tol); $pm = New-Object Reflection.ParameterModifier 3; $pm[1] = $true; $pm[2] = $true
    [void][System.__ComObject].InvokeMember('GetDefaultElementSizeAndTolerance', $BF::InvokeMethod, $null, $ms, $rr, @($pm), $null, $null)
    $es = if ($ElementSize -gt 0) { $ElementSize } else { [double]$rr[1] }; $tol = $es * 0.05
    $mr = Call $st 'CreateMesh' @(0, $es, $tol); $ms = GetP $st 'Mesh'
    Write-Host ("  mesh {0:N2} mm (default {1:N2}): err {2}, {3} elements, {4} nodes" -f $es, $rr[1], $mr, (GetP $ms 'ElementCount'), (GetP $ms 'NodeCount'))
    return $st
}
foreach ($red in $Reductions) {
    $name = "$red%"
    Write-Output "== study $name"
    $st = Setup $name $red
    if ($SetupOnly) { continue }
    $t0 = Get-Date; $rc = Call $st 'RunAnalysis'; Write-Output ("  run: {0} in {1:N0} s" -f $rc, ((Get-Date) - $t0).TotalSeconds)
    [void](Call $doc 'Save2' @($true))
}
[void](Call $doc 'Save2' @($true))
Write-Output "saved $p"
