# Topology study of the side pod cover (Pod_Cover_RD), following a standard topology-study guide.
# Works on a COPY in C:\CPPS_Topology (outside OneDrive); the assembly part is never touched.
# One Topology Study per mass reduction (default 30, 60, 80 %). Load case: see docs\calculations\Topology_Cover.md
param([int[]]$Reductions = @(30, 60, 70), [switch]$SetupOnly, [double]$ElementSize = 0, [int]$Iterations = 60, [double]$MinThickness = 3.0)
. (Join-Path $PSScriptRoot 'rd_common.ps1')
$ErrorActionPreference = 'Stop'
[string]$p = 'C:\CPPS_Topology\Pod_Cover_RD_Topology.SLDPRT'
if (-not (Test-Path $p)) { throw "missing $p (copy of SolidWorks\Pod_Cover_RD.SLDPRT)" }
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
    $o = [pscustomobject]@{ F = $fc0; A = (Call $fc0 'GetArea') * 1e6; D = 0; Ax = ''; Pl = $false; X = ($bx[0] + $bx[3]) / 2; Y = ($bx[1] + $bx[4]) / 2; Z = ($bx[2] + $bx[5]) / 2; Z0 = $bx[2]; Z1 = $bx[5]; X0 = $bx[0]; X1 = $bx[3]; Y0 = $bx[1]; Y1 = $bx[4] }
    if (Call $s 'IsCylinder') { $q = @(GetP $s 'CylinderParams'); $o.D = [math]::Round($q[6] * 2000, 1); $o.Ax = if ([math]::Abs($q[4]) -gt 0.9) { 'Y' } elseif ([math]::Abs($q[5]) -gt 0.9) { 'Z' } else { 'X' } }
    if (Call $s 'IsPlane') { $o.Pl = $true }
    $FL += $o }
function DW($x) { , [object[]]@($x | ForEach-Object { $b = if ($_ -is [System.Management.Automation.PSObject]) { $_.PSObject.BaseObject } else { $_ }; [System.Runtime.InteropServices.DispatchWrapper]::new($b) }) }
function Pick([scriptblock]$w, [int]$n) { $r = @($FL | Where-Object $w); if ($r.Count -ne $n) { throw "face selection gave $($r.Count), expected $n" }; return , @($r | ForEach-Object { $_.F }) }
$fxPins  = Pick { $_.D -eq 5.0 -and $_.Ax -eq 'Y' } 3                    # pins through the tub wall (wedge-keyed)
$ldWheel = Pick { $_.D -eq 10.4 -and $_.Ax -eq 'Y' } 4                   # wheel-gear outer bearings
$ldIdler = Pick { $_.D -eq 8.4 -and $_.Ax -eq 'Y' } 2                    # idler outer bearings
$ldMotor = Pick { $_.D -eq 8.8 -and $_.Ax -eq 'Y' } 1                    # motor-gear outer bearing
$rim     = Pick { $_.Pl -and [math]::Abs($_.Y0 - 70.5) -lt 0.05 -and [math]::Abs($_.Y1 - 70.5) -lt 0.05 -and $_.A -gt 500 } 1   # rim face on the tub wall
$slot    = Pick { $_.Pl -and [math]::Abs($_.Y0 - 64.5) -lt 0.05 -and [math]::Abs($_.Y1 - 64.5) -lt 0.05 -and $_.A -lt 20 } 3     # slot ends where the wedge keys bear
# extra preserved regions: the 3 posts and the outer frame (top lip, end walls, bottom edge), so the cover keeps its outline
$keep = @($FL | Where-Object { ($_.D -eq 6.0) -or ($_.Pl -and $_.A -gt 400 -and $_.A -lt 4000 -and -not ([math]::Abs($_.Y0 - 70.5) -lt 0.05 -and [math]::Abs($_.Y1 - 70.5) -lt 0.05) -and (($_.X1 - $_.X0) -lt 0.1 -or ($_.Z1 - $_.Z0) -lt 0.1)) } | ForEach-Object { $_.F })
Write-Output ("faces: {0} total, keep {1}" -f $FL.Count, $keep.Count)
$planeXY = Call $doc 'FeatureByName' @('Top Plane')     # normal Z (up)
$planeXZ = Call $doc 'FeatureByName' @('Right Plane')   # normal Y (out of the robot)

# ---- loads (N, SI) ----
# wheel: 1.35 N static x 3 (bumps) = 4.05 N. The wheel centre is 15 mm outside the cover bearing and the tub bearing is
# 15.5 mm inside it, so the cover bearing takes 4.05 * (15.5 + 15) / 15.5 = 7.97 N, upwards. Plus the tooth force at stall
# (4.88 N; two meshes per gear, shared by two bearings), taken in the same direction (worst case).
$g = 9.81; $k = 3.0
$Fwheel = 1.35 * $k * (15.5 + 15.0) / 15.5 + 4.88; $Fidler = 4.88
# motor gear: with uneven load (one side blocked) all the torque goes through one mesh, so its tooth force (4.88 N) is not
# cancelled by the other mesh; worst case, all of it into the cover peg
$Fmotor = 4.88
# turning (skid steering): side force on each wheel mu * N * k = 0.8 * 1.35 * 3 = 3.24 N, pushing the wheel (and the cover) inwards
$Fside = 0.8 * 1.35 * $k
# wedge keys: pressed in by hand (about 10 N), taper 0.12, friction 0.3 on both faces -> clamp = 10 / (0.12 + 2 * 0.3) = 14 N per key
$Fclamp = 14.0

function Setup([string]$name, [double]$red) {
    $e = 0; $r = CallRef $smg 'CreateNewStudy3' @($name, 13, 0, $e); $st = $r[0]; if (-not $st) { throw "CreateNewStudy3 failed: $($r[1])" }
    # material: PLA (custom, like the guide copies ABS and edits it)
    $sm = GetP $st 'SolidManager'; $c = (CallRef $sm 'GetComponentAt' @(0, 0))[0]; $sb = (CallRef $c 'GetSolidBodyAt' @(0, 0))[0]
    $m = Call $sb 'GetDefaultMaterial'; SetP $m 'MaterialUnits' 0; SetP $m 'MaterialName' 'PLA'; SetP $m 'Category' 'Plastic'
    foreach ($kv in @(@('EX', 3.5e9), @('NUXY', 0.36), @('GXY', 1.29e9), @('DENS', 1240.0), @('SIGXT', 57e6), @('SIGYLD', 50e6), @('KX', 0.13), @('C', 1800.0), @('ALPX', 6.8e-5))) { Call $m 'SetPropertyByName' @($kv[0], [double]$kv[1], 0) | Out-Null }
    [void](Call $sb 'SetSolidBodyMaterial' @($m))
    $lr = GetP $st 'LoadsAndRestraintsManager'
    $r = CallRef $lr 'AddRestraint' @(0, (DW $fxPins), $NoCallout, 0); Write-Host "  fixture: err $($r[1])"
    # bearing forces, upwards (+Z along the Top Plane normal), total over the selected holes
    foreach ($L in @(@($ldWheel, (4 * $Fwheel), 'wheel-gear bearings'), @($ldIdler, (2 * $Fidler), 'idler bearings'), @($ldMotor, $Fmotor, 'motor-gear bearing'))) {
        $r = CallRef $lr 'AddForce3' @(0, 0, 0, 0, 0, 0, $null, [double[]]@(0, 0, $L[1], 0, 0, 0), $false, $false, 0, 0, 0, 0.0, [int[]]@(0, 0, 1, 0, 0, 0), $false, $false, (DW $L[0]), $planeXY, $false, 0)
        if ($r[0]) { $fo = $r[0]; Call $fo 'ForceBeginEdit' | Out-Null; SetP $fo 'Unit' 0; [void](Call $fo 'ForceEndEdit') }
        Write-Host ("  {0}: {1:N2} N total, err {2}" -f $L[2], $L[1], $r[1]) }
    # side force from turning, along Y (Right Plane normal), inwards
    $r = CallRef $lr 'AddForce3' @(0, 0, 0, 0, 0, 0, $null, [double[]]@(0, 0, (-4 * $Fside), 0, 0, 0), $false, $false, 0, 0, 0, 0.0, [int[]]@(0, 0, 1, 0, 0, 0), $false, $false, (DW $ldWheel), $planeXZ, $false, 0)
    if ($r[0]) { $fo = $r[0]; Call $fo 'ForceBeginEdit' | Out-Null; SetP $fo 'Unit' 0; [void](Call $fo 'ForceEndEdit') }
    Write-Host ("  turning side force: {0:N2} N total, err {1}" -f (4 * $Fside), $r[1])
    # wedge-key clamp NOT applied: the pins are the fixture, so a clamp force on them goes straight into the fixture and
    # only makes a local stress spot that swamps the stiffness measure (the first runs stopped after 6-7 iterations)
    # rim pressed on the tub wall: roller/slider (no movement into the wall, free to slide along it)
    $r = CallRef $lr 'AddRestraint' @(3, (DW $rim), $NoCallout, 0); Write-Host "  rim roller: err $($r[1])"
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
    # symmetry control is left out: through the API every plane is rejected (error 4).
    $pr = CallRef $tm 'CreatePreservedRegionControl' @(0); $po = $pr[0]
    Write-Host "  preserved create err $($pr[1]) obj $([bool]$po)"
    Call $po 'BeginEdit' | Out-Null; $d1 = Call $po 'SelectFaces' @(, (DW $keep)); $d2 = Call $po 'EndEdit'
    Write-Host "  preserved region ($($keep.Count) faces): create $($pr[1]) select $d1 end $d2"
    # bearing bosses: keep a 2.5 mm thick ring of solid material around every bearing hole and post (a face-only preserved
    # region keeps just one element layer, so the holes looked "gone" in the first run)
    $bos = @($ldWheel) + @($ldIdler) + @($ldMotor) + @($FL | Where-Object { $_.D -eq 6.0 } | ForEach-Object { $_.F })
    $pb = CallRef $tm 'CreatePreservedRegionControl' @(0); $pbo = $pb[0]
    Call $pbo 'BeginEdit' | Out-Null; $e1 = Call $pbo 'SelectFaces' @(, (DW $bos)); [void](Call $pbo 'SetIncludeRegionDepth2' @($true)); [void](Call $pbo 'SetAreaDepthUnit' @(0)); [void](Call $pbo 'SetAreaDepth' @([double]2.5)); $e2 = Call $pbo 'EndEdit'
    Write-Host "  bearing bosses ($($bos.Count) faces, 2.5 mm deep): create $($pb[1]) select $e1 end $e2"
    # minimum member thickness (guide: manufacturing controls) so no struts thinner than ~2 perimeters come out
    $tc = CallRef $tm 'CreateThicknessControl' @(0); $to = $tc[0]
    if ($to) { Call $to 'BeginEdit' | Out-Null; $t1 = Call $to 'SetIncludeMinMemberThickness2' @($true); $t2 = Call $to 'SetMinimumMemberThicknessUnit' @(0); $t3 = Call $to 'SetMinimumMemberThickness' @([double]$MinThickness); $t4 = Call $to 'EndEdit'
               Write-Host "  min thickness $MinThickness mm: create $($tc[1]) incl $t1 unit $t2 value $t3 end $t4" } else { Write-Host "  thickness control create err $($tc[1])" }
    Write-Host "  topology manager end edit: $(Call $tm 'EndEdit')"
    # mesh (guide: lower density); element size in mm
    $ms = GetP $st 'Mesh'; $es = 0.0; $tol = 0.0; $rr = [object[]]@(0, $es, $tol); $pm = New-Object Reflection.ParameterModifier 3; $pm[1] = $true; $pm[2] = $true
    [void][System.__ComObject].InvokeMember('GetDefaultElementSizeAndTolerance', $BF::InvokeMethod, $null, $ms, $rr, @($pm), $null, $null)
    $es = if ($ElementSize -gt 0) { $ElementSize } else { [double]$rr[1] }; $tol = $es * 0.05
    $mr = Call $st 'CreateMesh' @(0, $es, $tol); $ms = GetP $st 'Mesh'
    Write-Host ("  mesh {0:N2} mm (default {1:N2}): err {2}, {3} elements, {4} nodes" -f $es, $rr[1], $mr, (GetP $ms 'ElementCount'), (GetP $ms 'NodeCount'))
    # iterations: the automatic convergence check stopped after 5 iterations (loads are small, densities change slowly),
    # leaving an unfinished grey field; switch it off and run a fixed number of iterations
    $op = GetP $st 'TopologyStudyOptions'
    Write-Host ("  options: convergence off {0}, user iterations {1}, limit {2} -> {3}" -f (Call $op 'SetConvergenceCheck' @(0)), (Call $op 'SetIterationOption' @(1)), $Iterations, (Call $op 'SetIterationLimit' @([int]$Iterations)))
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
