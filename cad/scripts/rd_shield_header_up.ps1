# ESP8266 shield: the 4-pin header at the right-hand edge is a STRAIGHT header (pins point up, +Z), not right-angle.
# Edits ESP8266_Shield.SLDPRT in place (keeps its internal ID, so the assembly keeps it): deletes the horizontal pin
# extrude and its sketch, then adds 4 vertical pins 0.64 sq. from the board top (z 1.6) to z 10.1, the same top height
# as the jumper-block pins. Pin centres: x 62.75 (middle of the black body 61.5..64.0), y 27.69 + 2.54 k.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
Open-ND 'ESP8266_Shield'
$v0 = (GetP (Call $script:ext 'CreateMassProperty') 'Volume') * 1e9
# the horizontal pins: last extrude, whose sketch lies on the Front Plane
$last = Call $script:doc 'FeatureByPositionReverse' @(0)
while ([string](Call $last 'GetTypeName2') -notin 'Extrusion', 'ICE') { $last = Call $last 'GetNextFeature' }
$sk = Call $last 'GetFirstSubFeature'
$plane = [string](GetP (@(Call $sk 'GetParents')[0]) 'Name')
if ($plane -ne 'Front Plane') { throw "last extrude $(GetP $last 'Name') is not the right-angle pins (sketch on $plane)" }
$gone = "$(GetP $last 'Name') + $(GetP $sk 'Name')"
Call $script:doc 'ClearSelection2' @($true) | Out-Null
[void](Call $last 'Select2' @($false, 0))
[void](Call $sk 'Select2' @($true, 0)); [void](Call $script:doc 'EditDelete')   # extrude AND its sketch
$v1 = (GetP (Call $script:ext 'CreateMassProperty') 'Volume') * 1e9
Sk 'Top Plane'; foreach ($k in 0..3) { $y = 27.69 + 2.54 * $k; RectXY (62.75 - 0.32) ($y - 0.32) (62.75 + 0.32) ($y + 0.32) }; Ex 1.6 8.5
$f = Call $script:doc 'FeatureByPositionReverse' @(0)
[void](Call $f 'SetMaterialPropertyValues2' @([double[]]@(0.85, 0.68, 0.25, 1.0, 1.0, 0.8, 0.3, 0.0, 0.0), 2, $null))
Write-Output ("removed {0}; volume {1:N2} -> {2:N2} (no pins) mm3" -f $gone, $v0, $v1)
Save-ND 'ESP8266_Shield'
