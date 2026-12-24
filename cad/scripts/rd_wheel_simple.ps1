# Simpler tread for Wheel_OnePiece (edited in place, so the assembly keeps its reference):
# the 24 one-millimetre tread slices (Boss-Extrude1..24) are replaced by
#   Tread_Ring    : slice 1 re-sketched as ring D44 / D52.4 (groove bottom), X 0..24 (the spokes merge into it)
#   Tread_Lug     : ONE chevron lug, sketched once on the Top Plane (45 deg V, apex on the centre plane X 12),
#                   5.63 mm wide (64 % contact), extruded radially to above the tread
#   Tread_Pattern : circular pattern of the lug, 20 x around the wheel axis (the ring's inner cylinder D44)
#   Tread_Trim    : cut everything outside D56, so the lug tops are round
# Same tread size and look as before (OD 56, 1.8 mm grooves, 20 lugs); hub, hex socket, spokes and snap-cap recess unchanged.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
Call $sw 'CloseAllDocuments' @($true) | Out-Null
Open-ND 'Wheel_OnePiece'
$fm = GetP $script:doc 'FeatureManager'
if (Call $script:doc 'FeatureByName' @('Tread_Pattern')) { Write-Output 'already simplified'; Call $sw 'CloseDoc' @('Wheel_OnePiece.SLDPRT') | Out-Null; return }
function Last { Call $script:doc 'FeatureByPositionReverse' @(0) }
function Rename($f, [string]$n) { SetP $f 'Name' $n }
# ---- 1. delete slices 2..24 (nothing depends on them; the spokes merge into slice 1, so slice 1 is kept) ----
Call $script:doc 'ClearSelection2' @($true) | Out-Null
$sel = 0; foreach ($k in 2..24) { if (Call $script:ext 'SelectByID2' @("Boss-Extrude$k", 'BODYFEATURE', 0.0, 0.0, 0.0, $true, 0, $NoCallout, 0)) { $sel++ } }
Write-Output "slices selected: $sel; deleted: $(Call $script:ext 'DeleteSelection2' @([int]1))"
# ---- 2. slice 1 becomes the tread ring: its sketch -> circles D52.4 (groove bottom) / D44, depth 1 -> 24 ----
$ring = Call $script:doc 'FeatureByName' @('Boss-Extrude1')
Call $script:doc 'ClearSelection2' @($true) | Out-Null
if (-not (Call $script:ext 'SelectByID2' @('Sketch1', 'SKETCH', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0))) { throw 'no Sketch1' }
Call $script:doc 'EditSketch' | Out-Null
$script:sm = GetP $script:doc 'SketchManager'
$segs = @(Call (GetP $script:sm 'ActiveSketch') 'GetSketchSegments')
Call $script:doc 'ClearSelection2' @($true) | Out-Null
foreach ($g in $segs) { [void](Call $g 'Select4' @($true, $NoCallout)) }
Call $script:doc 'EditDelete' | Out-Null
$script:xf = Call (GetP $script:sm 'ActiveSketch') 'ModelToSketchTransform'
SetP $script:sm 'AddToDB' $true; Circ 0 0 0 52.4; Circ 0 0 0 44; SetP $script:sm 'AddToDB' $false
Call $script:sm 'InsertSketch' @($true) | Out-Null
$fd = Call $ring 'GetDefinition'; [void](Call $fd 'SetDepth' @($true, 0.024))
Write-Output "ring: $($segs.Count) old segments removed; depth set: $(Call $ring 'ModifyDefinition' @($fd, $script:doc, $NoCallout))"
Rename $ring 'Tread_Ring'
# ---- 3. one chevron lug on the Top Plane (X = axis, Y = along the tread), extruded up from Z 23 to 29 ----
$w = 2 * [math]::PI / 20 * 0.64 * 28; $h = $w / 2
Sk 'Top Plane'; Poly @(@(0, (-6 - $h), 0), @(12, (6 - $h), 0), @(24, (-6 - $h), 0), @(24, (-6 + $h), 0), @(12, (6 + $h), 0), @(0, (-6 + $h), 0)); Ex 23 6
$lug = Last; Rename $lug 'Tread_Lug'
# ---- 4. circular pattern, 20 lugs, around the ring's inner cylinder (no helper axis: it would enlarge zoom-to-fit) ----
Call $script:doc 'ClearSelection2' @($true) | Out-Null
if (-not (Call $script:ext 'SelectByID2' @('', 'FACE', 0.023, 0.022, 0.0, $false, 1, $NoCallout, 0))) { throw 'cannot select ring bore face' }
if (-not (Call $script:ext 'SelectByID2' @('Tread_Lug', 'BODYFEATURE', 0.0, 0.0, 0.0, $true, 4, $NoCallout, 0))) { throw 'cannot select lug' }
$pat = Call $fm 'FeatureCircularPattern5' @(20, (2 * [math]::PI), $false, 'NULL', $false, $true, $false, $false, $false, $false, 1, 0.0, 'NULL', $false)
if (-not $pat) { throw 'circular pattern failed' }
Rename $pat 'Tread_Pattern'
# ---- 5. trim the lug tops to the 56 mm tread diameter ----
Sk 'Front Plane'; Circ 0 0 0 56; Circ 0 0 0 80; Cut -2 28; Rename (Last) 'Tread_Trim'
# loose sketches left by the deleted slices (and two old unused ones): delete them
$orph = @(); $f = Call $script:doc 'FirstFeature'
while ($f) { if ([string](Call $f 'GetTypeName2') -eq 'ProfileFeature' -and -not @(Call $f 'GetChildren' | ? { $_ }).Count) { $orph += [string](Call $f 'Name') }; $f = Call $f 'GetNextFeature' }
Call $script:doc 'ClearSelection2' @($true) | Out-Null
foreach ($o in $orph) { [void](Call $script:ext 'SelectByID2' @($o, 'SKETCH', 0.0, 0.0, 0.0, $true, 0, $NoCallout, 0)) }
if ($orph.Count) { Write-Output "loose sketches deleted: $($orph.Count) ($(Call $script:ext 'DeleteSelection2' @([int]0)))" }
$n = 0; $f = Call $script:doc 'FirstFeature'; while ($f) { if ((Call $f 'GetTypeName2') -in 'Extrusion', 'ICE', 'Cut', 'CirPattern') { $n++ }; $f = Call $f 'GetNextFeature' }
$bx = (Call (@(Call $script:doc 'GetBodies2' @(0, $true))[0]) 'GetBodyBox' | % { '{0:N2}' -f ($_ * 1000) }) -join ', '
Write-Output "solid features now: $n; box: $bx"
Save-ND 'Wheel_OnePiece'
