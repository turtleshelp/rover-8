# Own UNO R3 block: cut 1.0 mm square sockets into its female headers at the UNO pin grid, so the stacked
# ESP8266 shield's long pins (down to Z 3.5 in the UNO frame) sit in holes instead of overlapping solid plastic.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
Call $sw 'CloseAllDocuments' @($true) | Out-Null
Open-ND 'UNO_R3'
if (Call $script:doc 'FeatureByName' @('UNO_Sockets')) { Write-Output 'sockets already cut'; Call $sw 'CloseDoc' @('UNO_R3.SLDPRT') | Out-Null; return }
$hdr = @(@(22.606, 8, 50.8), @(44.45, 8, 50.8), @(33.02, 6, 2.54), @(50.8, 6, 2.54))
Sk 'Top Plane'
foreach ($h in $hdr) { for ($k = 0; $k -lt $h[1]; $k++) { $x = $h[0] + 2.54 * $k; RectXY ($x - 0.5) ($h[2] - 0.5) ($x + 0.5) ($h[2] + 0.5) } }
Cut 3.0 12
[void](Call (Call $script:doc 'FeatureByPositionReverse' @(0)) 'Name')
SetP (Call $script:doc 'FeatureByPositionReverse' @(0)) 'Name' 'UNO_Sockets'
Save-ND 'UNO_R3'
