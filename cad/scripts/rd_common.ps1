# Shared helpers for the REDESIGN. Every open/save is checked to be inside cad\SolidWorks.
$ErrorActionPreference = 'Stop'
$BF = [Reflection.BindingFlags]
function Call($o, $m, [object[]]$a = @()) {
    try { [System.__ComObject].InvokeMember($m, $BF::InvokeMethod, $null, $o, $a) }
    catch { throw "SOLIDWORKS API call $m failed: $($_.Exception.InnerException.Message)" }
}
function GetP($o, $p) { [System.__ComObject].InvokeMember($p, $BF::GetProperty, $null, $o, $null) }
function SetP($o, $p, $v) { [void][System.__ComObject].InvokeMember($p, $BF::SetProperty, $null, $o, [object[]]@(, $v)) }
$script:ND = [string](Resolve-Path (Join-Path $PSScriptRoot '..\SolidWorks'))
$sw = [Runtime.InteropServices.Marshal]::GetActiveObject('SldWorks.Application')
$mu = Call $sw 'GetMathUtility'
$NoCallout = [System.Runtime.InteropServices.DispatchWrapper]::new([object]$null)
$script:doc = $null; $script:ext = $null; $script:xf = $null; $script:sm = $null

function Open-ND([string]$name) {
    [string]$p = Join-Path $script:ND "$name.SLDPRT"
    if (-not (Test-Path $p)) { throw "not found: $p" }
    [void](Call $sw 'OpenDoc' @($p, 1)); [void](Call $sw 'ActivateDoc' @([string]"$name.SLDPRT"))
    $script:doc = GetP $sw 'ActiveDoc'
    $ap = [string](Call $script:doc 'GetPathName')
    if (-not $ap.StartsWith($script:ND)) { throw "SAFETY: active document is $ap, not inside cad\SolidWorks - aborting" }
    $script:ext = GetP $script:doc 'Extension'
}
function New-ND {
    $t = Call $sw 'GetUserPreferenceStringValue' @(8); if (-not $t -or -not (Test-Path $t)) { $t = 'C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2026\templates\Part.PRTDOT' }
    $script:doc = Call $sw 'NewDocument' @([string]$t, 0, 0.0, 0.0); $script:ext = GetP $script:doc 'Extension'
}
function Save-ND([string]$name) {
    Call $script:doc 'ForceRebuild3' @($false) | Out-Null
    [string]$p = Join-Path $script:ND "$name.SLDPRT"
    $cur = [string](Call $script:doc 'GetPathName')
    if ($cur) { if (-not $cur.StartsWith($script:ND)) { throw "SAFETY: refusing to save $cur" }; $e = Call $script:doc 'Save2' @($true) }
    else { $e = Call $script:doc 'SaveAs3' @($p, 0, 1) }
    $v = (GetP (Call $script:ext 'CreateMassProperty') 'Volume') * 1e6
    $b = @(Call $script:doc 'GetBodies2' @(0, $true)).Count
    Call $sw 'CloseDoc' @([string]"$name.SLDPRT") | Out-Null
    Write-Output ("saved {0} (status {1}): {2:N2} cm3, {3} body; SW {4:N0} MB" -f $name, $e, $v, $b, ((Get-Process SLDWORKS).WorkingSet64 / 1MB))
}
function Features { $l = @(); $f = Call $script:doc 'FirstFeature'; while ($f) { if ((Call $f 'GetTypeName2') -in 'Extrusion', 'ICE') { $l += [string](Call $f 'Name') }; $f = Call $f 'GetNextFeature' }; return , $l }
function Remove-Feature([string]$name) {
    Call $script:doc 'ClearSelection2' @($true) | Out-Null
    if (-not (Call $script:ext 'SelectByID2' @($name, 'BODYFEATURE', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0))) { throw "cannot select $name" }
    if (-not (Call $script:ext 'DeleteSelection2' @([int]1))) { throw "cannot delete $name" }
}
# sketches: give model coordinates (mm); planes: 'Front Plane' (normal +X), 'Right Plane' (normal +Y), 'Top Plane' (normal +Z)
function Sk([string]$plane) {
    Call $script:doc 'ClearSelection2' @($true) | Out-Null
    if (-not (Call $script:ext 'SelectByID2' @($plane, 'PLANE', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0))) { throw "no $plane" }
    $script:sm = GetP $script:doc 'SketchManager'; SetP $script:sm 'AddToDB' $true; SetP $script:sm 'DisplayWhenAdded' $false
    Call $script:sm 'InsertSketch' @($true) | Out-Null
    $script:xf = Call (GetP $script:sm 'ActiveSketch') 'ModelToSketchTransform'
}
function TS([double]$x, [double]$y, [double]$z) { $p = Call $mu 'CreatePoint' @(, [double[]]@(($x / 1000), ($y / 1000), ($z / 1000))); return , (GetP (Call $p 'MultiplyTransform' @($script:xf)) 'ArrayData') }
function Poly($pts) { $s = @($pts | ForEach-Object { , (TS $_[0] $_[1] $_[2]) }); for ($i = 0; $i -lt $s.Count; $i++) { $a = $s[$i]; $b = $s[($i + 1) % $s.Count]; [void](Call $script:sm 'CreateLine' @($a[0], $a[1], 0.0, $b[0], $b[1], 0.0)) } }
function Circ([double]$x, [double]$y, [double]$z, [double]$d) { $c = TS $x $y $z; [void](Call $script:sm 'CreateCircleByRadius' @($c[0], $c[1], 0.0, ($d / 2000))) }
function Ex([double]$s0, [double]$len) {   # end the sketch and boss-extrude it along the plane normal from offset s0
    SetP $script:sm 'AddToDB' $false; SetP $script:sm 'DisplayWhenAdded' $true; Call $script:sm 'InsertSketch' @($true) | Out-Null
    $last = $null; $f = Call $script:doc 'FirstFeature'; while ($f) { if ((Call $f 'GetTypeName2') -eq 'ProfileFeature') { $last = [string](Call $f 'Name') }; $f = Call $f 'GetNextFeature' }
    Call $script:doc 'ClearSelection2' @($true) | Out-Null
    [void](Call $script:ext 'SelectByID2' @($last, 'SKETCH', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0))
    $t0 = 0; $off = 0.0; $flip = $false; if ([Math]::Abs($s0) -gt 1e-9) { $t0 = 3; $off = [Math]::Abs($s0) / 1000; $flip = ($s0 -lt 0) }
    $feat = Call (GetP $script:doc 'FeatureManager') 'FeatureExtrusion2' @($true, $false, $false, 0, 0, ($len / 1000), 0.0, $false, $false, $false, $false, 0.0, 0.0, $false, $false, $false, $false, $true, $true, $true, $t0, $off, $flip)
    if (-not $feat) { throw "extrusion failed ($last, s0=$s0, len=$len)" }
}
function Cut([double]$s0, [double]$len) {   # end the sketch and CUT-extrude it along the plane normal from offset s0
    SetP $script:sm 'AddToDB' $false; SetP $script:sm 'DisplayWhenAdded' $true; Call $script:sm 'InsertSketch' @($true) | Out-Null
    $last = $null; $f = Call $script:doc 'FirstFeature'; while ($f) { if ((Call $f 'GetTypeName2') -eq 'ProfileFeature') { $last = [string](Call $f 'Name') }; $f = Call $f 'GetNextFeature' }
    Call $script:doc 'ClearSelection2' @($true) | Out-Null
    [void](Call $script:ext 'SelectByID2' @($last, 'SKETCH', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0))
    $t0 = 0; $off = 0.0; $flip = $false; if ([Math]::Abs($s0) -gt 1e-9) { $t0 = 3; $off = [Math]::Abs($s0) / 1000; $flip = ($s0 -lt 0) }
    # Dir = true: SOLIDWORKS cuts against the plane normal by default; reversed it goes +normal like Ex
    $feat = Call (GetP $script:doc 'FeatureManager') 'FeatureCut3' @($true, $false, $true, 0, 0, ($len / 1000), 0.0, $false, $false, $false, $false, 0.0, 0.0, $false, $false, $false, $false, $false, $true, $true, $false, $false, $false, $t0, $off, $flip)
    if (-not $feat) { throw "cut failed ($last, s0=$s0, len=$len)" }
}
# rectangle helpers in the three planes
function RectXY([double]$x1, [double]$y1, [double]$x2, [double]$y2) { Poly @(@($x1, $y1, 0), @($x2, $y1, 0), @($x2, $y2, 0), @($x1, $y2, 0)) }
function RectXZ([double]$x1, [double]$z1, [double]$x2, [double]$z2) { Poly @(@($x1, 0, $z1), @($x2, 0, $z1), @($x2, 0, $z2), @($x1, 0, $z2)) }
function RectYZ([double]$y1, [double]$z1, [double]$y2, [double]$z2) { Poly @(@(0, $y1, $z1), @(0, $y2, $z1), @(0, $y2, $z2), @(0, $y1, $z2)) }

