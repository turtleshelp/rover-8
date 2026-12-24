# Own block models of the bought parts (no downloaded parts). Each block has the same frame,
# envelope, mounting holes and shaft/pin positions as the measured part, so every fit in the chassis stays valid.
#   TT_Motor    : yellow TT gear motor, shaft axis Y at the origin, motor along -Z; M3 holes at (+-8.8, Z -20.6), nub, double-D shaft
#   HC_SR04     : 45 x 21 PCB at Z 0..2, 4 holes D2 at (+-21.2, +-8.7), two transducers D16 at X +-13 (26 mm, as the real sensor), crystal, 4-pin bent header toward -Y, ICs underneath
#   SG90_Servo  : 11.8 x 22.5 x 22.7 body, mounting flange (holes at Y -2.35 / 24.85), output shaft D4.6 at (0, 16.6)
#   SG90_Horn   : one-arm horn, hub D8 at (26.97, 36.34) with a D4.8 x 2 shaft bore, arm to X 43.97, 7 holes D1.4
param([string[]]$Only = @('TT_Motor', 'HC_SR04', 'SG90_Servo', 'SG90_Horn'))
. (Join-Path $PSScriptRoot 'rd_common.ps1')
Call $sw 'CloseAllDocuments' @($true) | Out-Null
function Color([double]$r, [double]$g, [double]$b, [double]$spec = 0.3) {
    $f = Call $script:doc 'FeatureByPositionReverse' @(0)
    [void](Call $f 'SetMaterialPropertyValues2' @([double[]]@($r, $g, $b, 1.0, 1.0, $spec, 0.3, 0.0, 0.0), 2, $null))
}
$YEL = @(0.95, 0.78, 0.1); $SIL = @(0.78, 0.78, 0.8); $WHT = @(0.95, 0.95, 0.95); $GOLD = @(0.85, 0.68, 0.25)
$BLK = @(0.08, 0.08, 0.08); $BLUE = @(0.05, 0.36, 0.72); $SBLUE = @(0.15, 0.35, 0.85)

if ($Only -contains 'TT_Motor') {
    New-ND
    # gearbox housing with rounded top corners (R4 at X +-7.2, Z 7.2)
    Sk 'Right Plane'; RectXZ -11.2 -36.8 11.2 7.2; Ex -9.3 18.6; Color @YEL
    Sk 'Right Plane'; RectXZ -7.2 7.2 7.2 11.2; Ex -9.3 18.6; Color @YEL
    Sk 'Right Plane'; Circ -7.2 0 7.2 8; Circ 7.2 0 7.2 8; Ex -9.3 18.6; Color @YEL
    Sk 'Right Plane'; RectXZ -2.5 11.2 2.5 16; Ex -1.4 2.8; Color @YEL                    # top tab
    Sk 'Right Plane'; Circ 0 0 14 3; Cut -1.4 2.8                                         # tab hole D3
    Sk 'Right Plane'; Circ -8.8 0 -20.6 3; Circ 8.8 0 -20.6 3; Cut -9.3 18.6              # M3 mounting holes
    Sk 'Right Plane'; Circ 0 0 -11.25 4; Ex -10.8 1.5; Color @YEL                         # locating nub
    # motor can D19.9 with two flats (Y -6.9 / 8.1), end boss and bearing nub
    Sk 'Top Plane'; Circ 0 0 0 19.9; Ex -50.6 13.8; Color @SIL 0.9
    Sk 'Top Plane'; RectXY -11 -11 11 -6.9; RectXY -11 8.1 11 11; Cut -50.6 13.8
    Sk 'Top Plane'; Circ 0 0 0 9.9; Ex -52.6 2; Color @SIL 0.9
    Sk 'Top Plane'; Circ 0 0 0 2; Ex -54.6 2; Color @SIL 0.9
    Sk 'Right Plane'; RectXZ 2 -49 8 -47; RectXZ -8 -49 -2 -47; Ex 8.1 0.6; Color @GOLD 0.8   # terminals
    # double-D output shaft through the gearbox (flats 3.8 apart for |Y| > 10.5), M2 screw bores at both ends
    Sk 'Right Plane'; Circ 0 0 0 5.4; Ex -18.3 36.6; Color @WHT
    Sk 'Right Plane'; RectXZ -3 1.9 3 3; RectXZ -3 -3 3 -1.9; Cut 10.5 7.8
    Sk 'Right Plane'; RectXZ -3 1.9 3 3; RectXZ -3 -3 3 -1.9; Cut -18.3 7.8
    Sk 'Right Plane'; Circ 0 0 0 1.95; Cut 13.3 5
    Sk 'Right Plane'; Circ 0 0 0 1.95; Cut -18.3 5
    Save-ND 'TT_Motor'
}
if ($Only -contains 'HC_SR04') {
    New-ND
    Sk 'Top Plane'; RectXY -22.5 -10.5 22.5 10.5; Ex 0 2; Color @BLUE 0.5                  # PCB
    Sk 'Top Plane'; foreach ($x in -21.2, 21.2) { foreach ($y in -8.7, 8.7) { Circ $x $y 0 2 } }; Cut 0 2                        # mounting holes
    Sk 'Top Plane'; Circ -13 0 0 16; Circ 13 0 0 16; Ex 2 11; Color @SIL 0.9           # transducers
    Sk 'Top Plane'; Circ -13 0 0 12; Circ 13 0 0 12; Cut 4 9
    Sk 'Top Plane'; Circ -13 0 0 12; Circ 13 0 0 12; Ex 10 0.6; Color 0.2 0.2 0.2      # mesh
    Sk 'Top Plane'; RectXY -3.2 5.5 3.2 9.5; Ex 2 3.2; Color @SIL 0.9                      # crystal
    Sk 'Top Plane'; Circ -3.2 7.5 0 4; Circ 3.2 7.5 0 4; Ex 2 3.2; Color @SIL 0.9
    Sk 'Top Plane'; RectXY -21.3 -3.8 -17.5 4.9; RectXY -4.4 -0.3 4.3 3.5; RectXY 13.7 -2.5 22.4 1.3; Ex -1.6 1.6; Color @BLK   # ICs below
    Sk 'Top Plane'; RectXY -4.5 -10 4.5 -7; Ex -2 2; Color @BLK                            # header body
    Sk 'Top Plane'; foreach ($x in -3, -1, 1, 3) { RectXY ($x - 0.32) -8.82 ($x + 0.32) -8.18 }; Ex -3.32 5.8; Color @GOLD 0.8
    Sk 'Right Plane'; foreach ($x in -3, -1, 1, 3) { RectXZ ($x - 0.32) -3.32 ($x + 0.32) -2.68 }; Ex -15.5 6.68; Color @GOLD 0.8
    Save-ND 'HC_SR04'
}
if ($Only -contains 'SG90_Servo') {
    New-ND
    Sk 'Top Plane'; RectXY -5.9 0 5.9 22.5; Ex 0 22.7; Color @SBLUE 0.4                    # case
    Sk 'Top Plane'; RectXY -5.9 -4.7 5.9 27.7; Ex 15.9 2.5; Color @SBLUE 0.4               # mounting flange
    Sk 'Top Plane'; Circ 0 -2.35 0 2; Circ 0 24.85 0 2; Cut 15.9 2.5
    Sk 'Top Plane'; Circ 0 16.6 0 11.8; Ex 22.7 4; Color @SBLUE 0.4                        # gear cap
    Sk 'Top Plane'; Circ 0 10.3 0 5; Ex 22.7 4; Color @SBLUE 0.4
    Sk 'Top Plane'; RectXY -2.5 10.3 2.5 16.6; Ex 22.7 4; Color @SBLUE 0.4
    Sk 'Top Plane'; Circ 0 16.6 0 4.6; Ex 26.7 3.2; Color @WHT                             # output shaft
    Sk 'Top Plane'; Circ 0 16.6 0 2; Cut 23.9 6                                          # M2 horn-screw bore
    Save-ND 'SG90_Servo'
}
if ($Only -contains 'SG90_Horn') {
    New-ND
    Sk 'Top Plane'; Poly @(@(26.97, 32.34, 0), @(43.97, 34.84, 0), @(43.97, 37.84, 0), @(26.97, 40.34, 0)); Ex 25.67 2; Color @WHT
    Sk 'Top Plane'; Circ 43.97 36.34 0 3; Ex 25.67 2; Color @WHT
    Sk 'Top Plane'; Circ 26.97 36.34 0 8; Ex 25.67 5; Color @WHT                           # hub
    Sk 'Top Plane'; Circ 26.97 36.34 0 6; Cut 27.67 3                                      # spline socket
    Sk 'Top Plane'; Circ 26.97 36.34 0 4.8; Cut 25.67 2                                   # shaft bore
    Sk 'Top Plane'; foreach ($k in 0..6) { Circ (31.97 + 2 * $k) 36.34 0 1.4 }; Cut 25.67 2   # arm holes
    Save-ND 'SG90_Horn'
}
