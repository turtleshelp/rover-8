# Makerfabs ESP8266 WiFi Shield (ESP-12F), modelled from the Makerfabs wiki photos (no 3D model exists online) on the
# standard Arduino UNO R3 grid. Same frame as the UNO part: USB side x = 0, digital header at y = 50.8, PCB bottom z = 0.
# Board 47 x 53.3 mm (x 21.58..68.58), stacking female headers AREF..D8, D7..D0, RST..VIN, A0..A5 with long pins,
# ESP-12F (antenna toward the USB side), ESP_TX / DIGITAL / ESP_RX jumper block (3 x 8) with 2 caps, RST slide
# switch, regulator, tantalum capacitor, 4-pin right-angle header. The simple block is kept in _source.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$dst = Join-Path $script:ND 'ESP8266_Shield.SLDPRT'
[string]$bak = Join-Path $script:ND '_source\ESP8266_Shield_simple.SLDPRT'
if (-not (Test-Path $bak)) { Copy-Item $dst $bak; Write-Output "kept simplified part as $bak" }
Call $sw 'CloseAllDocuments' @($true) | Out-Null
New-ND
function Color([double]$r, [double]$g, [double]$b, [double]$spec = 0.3) {
    $f = Call $script:doc 'FeatureByPositionReverse' @(0)
    [void](Call $f 'SetMaterialPropertyValues2' @([double[]]@($r, $g, $b, 1.0, 1.0, $spec, 0.3, 0.0, 0.0), 2, $null))
}
function Box([double[][]]$rects, [double]$z0, [double]$h) { Sk 'Top Plane'; foreach ($q in $rects) { RectXY $q[0] $q[1] $q[2] $q[3] }; Ex $z0 $h }
function Pins([double[][]]$pts, [double]$z0, [double]$h) { Box @($pts | ForEach-Object { , @(($_[0] - 0.32), ($_[1] - 0.32), ($_[0] + 0.32), ($_[1] + 0.32)) }) $z0 $h }
function Row([double]$x0, [int]$n, [double]$y) { @(0..($n - 1) | ForEach-Object { , @(($x0 + 2.54 * $_), $y) }) }
$BLUE = @(0.05, 0.36, 0.72); $BLACK = @(0.08, 0.08, 0.08); $GOLD = @(0.85, 0.68, 0.25); $SILVER = @(0.78, 0.78, 0.8)
# PCB with the UNO right-hand outline and the two right-hand mounting holes
Sk 'Top Plane'; Poly @(@(21.58, 0, 0), @(66.04, 0, 0), @(66.04, 2.54, 0), @(68.58, 5.08, 0), @(68.58, 37.846, 0), @(66.04, 40.386, 0), @(66.04, 51.816, 0), @(64.516, 53.34, 0), @(21.58, 53.34, 0)); Ex 0 1.6; Color @BLUE 0.5
Sk 'Top Plane'; Circ 66.04 7.62 0 3.2; Circ 66.04 35.56 0 3.2; Cut 0 1.6
# stacking female headers (8.5 high) and their long pins (10 mm below the board)
$hdr = @(@(22.606, 8, 50.8), @(44.45, 8, 50.8), @(33.02, 6, 2.54), @(50.8, 6, 2.54))
Box @($hdr | ForEach-Object { , @(($_[0] - 1.27), ($_[2] - 1.25), ($_[0] + 2.54 * ($_[1] - 1) + 1.27), ($_[2] + 1.25)) }) 1.6 8.5; Color @BLACK
Pins @($hdr | ForEach-Object { Row $_[0] $_[1] $_[2] }) -10 10; Color @GOLD 0.8
# ESP-12F: black module PCB 24 x 16 (antenna end toward x 23), metal can 15 x 12
Box @(, @(23, 20, 47, 36)) 1.6 0.8; Color @BLACK
Box @(, @(31, 22, 46, 34)) 2.4 2.2; Color @SILVER 0.9
Sk 'Top Plane'; foreach ($k in 0..7) { $y = 21 + 2 * $k; RectXY 30.4 ($y - 0.45) 31.2 ($y + 0.45); RectXY 46.6 ($y - 0.45) 47.2 ($y + 0.45) }; Ex 1.6 0.9; Color @GOLD 0.8   # castellated pads
# jumper block ESP_TX / DIGITAL / ESP_RX, 3 rows x 8 under D7..D0, with 2 caps (col 0 top+middle, col 1 middle+bottom)
$jy = @(46.99, 44.45, 41.91)
Box @(, @(43.18, 40.64, 63.5, 48.26)) 1.6 2.5; Color @BLACK
Pins @($jy | ForEach-Object { Row 44.45 8 $_ }) 4.1 6.0; Color @GOLD 0.8
Box @(@(61.0, 43.2, 63.46, 48.2), @(58.46, 40.66, 60.92, 45.7)) 4.1 6.0; Color 0.05 0.05 0.05
# RST slide switch (bottom-left corner), regulator, tantalum capacitor, small SMD parts
Box @(, @(22.2, 0.6, 29.0, 4.2)) 1.6 3.0; Color @SILVER 0.9
Box @(, @(24.6, -1.2, 26.4, 0.6)) 2.4 1.6; Color 0.95 0.95 0.95
Box @(, @(32.0, 10.0, 35.5, 13.0)) 1.6 1.2; Color @BLACK
Box @(, @(44.0, 15.0, 47.5, 17.8)) 1.6 1.9; Color 0.95 0.65 0.1
Box @(@(36.4, 40.6, 38.0, 41.4), @(38.6, 40.6, 40.2, 41.4), @(40.8, 40.6, 42.4, 41.4), @(28.0, 40.6, 29.6, 41.4), @(30.2, 40.6, 31.8, 41.4), @(36.0, 9.0, 37.6, 9.8), @(36.0, 14.0, 37.6, 14.8)) 1.6 0.5; Color 0.15 0.15 0.15
# 4-pin right-angle header at the right-hand edge
Box @(, @(61.5, 26.4, 64.0, 36.6)) 1.6 2.5; Color @BLACK
Sk 'Front Plane'; foreach ($k in 0..3) { $y = 27.69 + 2.54 * $k; RectYZ ($y - 0.32) 2.53 ($y + 0.32) 3.17 }; Ex 61.5 8.0; Color @GOLD 0.8
Save-ND 'ESP8266_Shield'
