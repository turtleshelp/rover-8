# REDESIGN parts. Same drivetrain (gear/motor holes, footprint, heights) as the New Design; new joints = pins + Ã˜3.1 push-on
# caps (UNO_Peg_Cap, slit PLA cap), no screws/nuts except the TT motors' own kit screws. All in ASSEMBLY coordinates.
#   Tub_RD        (from Tub_8WD): deck dovetails/ledges/stop blocks and L298N posts removed; walls end flat at Z 51.5;
#                 4 plate pins on the corner columns; 2 x 3 holes Ã˜3.4 for the cover pins (X 0, +-60.4, Z 45.5);
#                 battery-drawer opening + floor rails + end stop; KCD11 cut-out (wall thinned to 1.5); drawer lock pin.
#   Pod_Cover_RD  (from Pod_Cover_L, part frame = asm Y - 2.5): top ridge removed; 3 posts Ã˜6 to the tub wall, each with a
#                 Ã˜3.1 pin through the wall (cap inside the tub).
#   Plate_RD      electronics plate Z 51.5..54.5 on the walls: UNO standoffs + pegs, L298N standoffs + pegs, servo pocket,
#                 4 corner holes, 3 cable slots (left motor, right motor, battery/switch).
#   Drawer_RD     battery tray sliding in from the rear, front plate with grip and lock-pin hole.
param([switch]$Force)
. (Join-Path $PSScriptRoot 'rd_common.ps1')
function V { (GetP (Call $script:ext 'CreateMassProperty') 'Volume') * 1e9 }
$pinLen = 5.9                                   # 3 mm material + 2.9 mm into the cap (bore 3.0, cap 4.5 tall)
$coverX = @(-60.4, 0.0, 60.4); $coverZ = 45.8          # post Ø6 overlaps the cover rim (48.5) by 0.3, 1.3 above the gear tips
$corner = @(@(-107.85, -65.5), @(-107.85, 65.5), @(107.85, -65.5), @(107.85, 65.5))
$sw0 = @(-45.0, 30.0)                            # switch centre (Y, Z) in the rear wall
function Fresh([string]$name, [string]$from) {
    [string]$p = Join-Path $script:ND "$name.SLDPRT"
    if ((Test-Path $p) -and -not $Force) { Write-Host "$name exists - skipped (use -Force)"; return $false }
    Copy-Item (Join-Path $script:ND "_source\$from.SLDPRT") $p -Force; Open-ND $name; return $true   # template from the first design
}
# ---------------- Tub_RD ----------------
if (Fresh 'Tub_RD' 'Tub_8WD') {
    $v0 = V
    Sk 'Top Plane'; RectXY -115 -74 115 74; Cut 51.5 10                                   # dovetails, stop blocks
    Sk 'Front Plane'; RectYZ 65.5 43.5 70 51.5; RectYZ -70 43.5 -65.5 51.5; Cut -104 208   # inner ledges
    Sk 'Top Plane'; RectXY -112 -24 -64 24; Cut 16 15                                     # old L298N posts
    Sk 'Top Plane'; RectXY -40 -36 40 36; Cut 16 14                                       # old battery frame in the middle
    Sk 'Front Plane'; RectYZ -33 16 33 36.5; Cut -114.3 3                                 # drawer opening (rear wall), 1.9 mm play around the tray
    Sk 'Front Plane'; RectYZ ($sw0[0] - 6.6) ($sw0[1] - 4.35) ($sw0[0] + 6.6) ($sw0[1] + 4.35); Cut -114.3 3   # KCD11 13.2 x 8.7
    Sk 'Front Plane'; RectYZ ($sw0[0] - 9) ($sw0[1] - 6) ($sw0[0] + 9) ($sw0[1] + 6); Cut -112.6 1.0         # wall 2.4 -> 1.5 for the clips
    Sk 'Right Plane'; foreach ($x in $coverX) { Circ $x 0 $coverZ 5.4 }; Cut -74 148      # holes for the Ø5 cover pins, both walls
    Sk 'Top Plane'; RectXY -111.7 31.7 -45.3 33.7; RectXY -111.7 -33.7 -45.3 -31.7; Ex 16 3   # drawer rails (0.6 play per side)
    Sk 'Top Plane'; RectXY -47.3 -31.7 -45.3 31.7; Ex 16 3                                 # drawer end stop (0.4 behind the tray)
    Sk 'Top Plane'; foreach ($c in $corner) { Circ $c[0] $c[1] 0 3.1 }; Ex 51.5 $pinLen   # plate pins
    # LEFT motor turned to face the rear like the right one (short motor wires to the L298N): move its 2 screw holes and nub hole
    Sk 'Right Plane'; Circ 20.6 0 19.2 4.0; Circ 20.6 0 36.8 4.0; Circ 11.25 0 28 5.0; Ex 70 3                     # fill the old ones
    Sk 'Right Plane'; Circ -20.6 0 19.2 3.6; Circ -20.6 0 36.8 3.6; Circ -11.25 0 28 4.4; Cut 70 3                   # new ones
    # drawer lock pin (pointing -X): octagon inscribed in Ø3.1 (fits the cap; 45 deg underside prints without supports)
    $oct = @(0..7 | ForEach-Object { $a = (22.5 + 45 * $_) * [math]::PI / 180; , @(0, (1.55 * [math]::Cos($a)), (45 + 1.55 * [math]::Sin($a))) })
    Sk 'Front Plane'; Poly $oct; Ex (-114.1 - $pinLen) $pinLen
    SetP $script:doc 'MaterialPropertyValues' ([double[]]@(0.25, 0.27, 0.30, 1, 1, 0.5, 0.3, 0, 0))
    Write-Output ("Tub_RD volume {0:N0} -> {1:N0} mm3" -f $v0, (V)); Save-ND 'Tub_RD'
}
# ---------------- Pod_Cover_RD (part frame: asm Y - 2.5) ----------------
if (Fresh 'Pod_Cover_RD' 'Pod_Cover_L') {
    Sk 'Top Plane'; RectXY -115 60 115 90; Cut 51.5 3                                     # top ridge (old deck lock)
    Sk 'Right Plane'; foreach ($x in $coverX) { Circ $x 0 $coverZ 6.0 }; Ex 70.5 12.5     # posts: plate inner face -> tub wall
    Sk 'Right Plane'; foreach ($x in $coverX) { Circ $x 0 $coverZ 5.0 }; Ex 60.5 10.0   # Ø5 pins through the wall, 7 mm into the tub
    # slot for the wedge key: 1.8 wide (X), asm Y 67.0..70.3 (part 64.5..67.8), through the pin vertically
    foreach ($x in $coverX) { Sk 'Front Plane'; RectYZ 64.5 40 67.8 52; Cut ($x - 0.9) 1.8 }
    $b = @(Call $script:doc 'GetBodies2' @(0, $true)); Write-Output ("Pod_Cover_RD box " + ((Call $b[0] 'GetBodyBox' | % { [math]::Round($_ * 1000, 2) }) -join ', ')); Save-ND 'Pod_Cover_RD'
}
# ---------------- Plate_RD ----------------
[string]$pp = Join-Path $script:ND 'Plate_RD.SLDPRT'
if ($Force -or -not (Test-Path $pp)) {
    New-ND
    Sk 'Top Plane'
    RectXY -114.1 -73 114.1 73
    foreach ($c in $corner) { Circ $c[0] $c[1] 0 3.4 }
    RectXY 88.85 -11.45 101.15 11.45; Circ 95.0 13.9 0 2.0; Circ 95.0 -13.9 0 2.0       # servo pocket + optional screw holes
    RectXY -62 50 -44 64; RectXY -62 -64 -44 -50; RectXY -110 -56 -98 -36                 # cable slots above both motor terminals (rear) + battery/switch
    Ex 51.5 3.0
    $uno = @(@(13.97, 2.54), @(15.24, 50.8), @(66.04, 7.62), @(66.04, 35.56))
    # UNO turned 90 deg, board corner at (15, -70): UNO (x, y) -> (15 - y, -70 + x); USB at the -Y plate edge
    Sk 'Top Plane'; foreach ($h in $uno) { Circ (15.0 - $h[1]) (-70.0 + $h[0]) 0 6.0 }; Ex 54.5 6.0       # UNO standoffs
    Sk 'Top Plane'; foreach ($h in $uno) { Circ (15.0 - $h[1]) (-70.0 + $h[0]) 0 3.1 }; Ex 60.5 4.5       # UNO pegs (board 1.6 + 2.9 into the cap)
    Sk 'Top Plane'; foreach ($dx in -18.5, 18.5) { foreach ($dy in -18.5, 18.5) { Circ (-82 + $dx) $dy 0 6.0 } }; Ex 54.5 4.0   # L298N standoffs (rear centre, above the battery)
    Sk 'Top Plane'; foreach ($dx in -18.5, 18.5) { foreach ($dy in -18.5, 18.5) { Circ (-82 + $dx) $dy 0 3.1 } }; Ex 58.5 4.5   # L298N pegs (board 1.6 + cap 1.6)
    SetP $script:doc 'MaterialPropertyValues' ([double[]]@(0.82, 0.84, 0.87, 1, 1, 0.5, 0.3, 0, 0))
    Save-ND 'Plate_RD'
}
# ---------------- Drawer_RD ----------------
[string]$dp = Join-Path $script:ND 'Drawer_RD.SLDPRT'
if ($Force -or -not (Test-Path $dp)) {
    New-ND
    # looser fits: battery 62 x 58 in a 63.2 x 59.0 pocket (0.6 / 0.5 play), tray 0.6 play per side between the rails
    Sk 'Top Plane'; RectXY -114.1 -31.1 -47.7 31.1; Ex 16 1.6                                     # tray floor
    Sk 'Top Plane'; RectXY -114.1 -31.1 -47.7 31.1; RectXY -112.5 -29.5 -49.3 29.5; Ex 17.6 8.4   # tray walls (low: wires go over)
    Sk 'Front Plane'; RectYZ -36 16 36 49; Circ 0 0 45 3.4; Ex -117.1 3.0                         # front plate + lock-pin hole
    # finger-loop handle: 30 wide, sticks out 11.9 mm, finger gap 22 x 8.9 open top and bottom (prints without supports)
    Sk 'Top Plane'; Poly @(@(-117.1, -15, 0), @(-129, -15, 0), @(-129, 15, 0), @(-117.1, 15, 0), @(-117.1, 11, 0), @(-126, 11, 0), @(-126, -11, 0), @(-117.1, -11, 0)); Ex 16 10                     # from the bed up
    SetP $script:doc 'MaterialPropertyValues' ([double[]]@(0.95, 0.45, 0.10, 1, 1, 0.5, 0.3, 0, 0))
    $b = @(Call $script:doc 'GetBodies2' @(0, $true)); Write-Output ("Drawer_RD {0} body, box {1}" -f $b.Count, ((Call $b[0] 'GetBodyBox' | % { [math]::Round($_ * 1000, 2) }) -join ', ')); Save-ND 'Drawer_RD'
}

# ---------------- Breadboard_Mini (170 tie points, 47 x 35 x 8.5, origin = bottom centre) ----------------
[string]$bb = Join-Path $script:ND 'Breadboard_Mini.SLDPRT'
if (-not (Test-Path $bb)) {
    New-ND
    Sk 'Top Plane'; RectXY -23.5 -17.5 23.5 17.5; Ex 0 8.5
    Sk 'Top Plane'; RectXY -21.5 -1.0 21.5 1.0; Cut 7.0 1.5                                       # centre channel
    SetP $script:doc 'MaterialPropertyValues' ([double[]]@(0.96, 0.96, 0.94, 1, 1, 0.5, 0.3, 0, 0))
    Save-ND 'Breadboard_Mini'
}



# ---------------- WedgeKey_RD: locks a cover pin (left side as built; right side = turned 180 deg about Z) ----------------
#   1.5 thick (X), 11 long (Z 40.3..51.3, top 0.2 under the plate so the plate keeps it in). Outer face flat at Y 70 on the
#   tub wall's inner face; inner face tapers 2.4 -> 3.6 wide, so pushed down it wedges against the slot end (Y 67.0) and
#   pulls the pin - and the cover - against the wall (fully seated where it is 3.0 wide, at the pin centre Z 45.8).
#   A lip at the top (Y 63.4..66.6) to pull it out with a fingernail or pliers.
[string]$wk = Join-Path $script:ND 'WedgeKey_RD.SLDPRT'
if ($Force -or -not (Test-Path $wk)) {
    New-ND
    Sk 'Front Plane'; Poly @(@(0, 70, 40.3), @(0, 70, 51.3), @(0, 63.4, 51.3), @(0, 63.4, 49.8), @(0, 66.56, 49.8), @(0, 67.6, 40.3)); Ex -0.75 1.5
    SetP $script:doc 'MaterialPropertyValues' ([double[]]@(0.95, 0.45, 0.10, 1, 1, 0.5, 0.3, 0, 0))
    $b = @(Call $script:doc 'GetBodies2' @(0, $true)); Write-Output ("WedgeKey_RD {0} body, box {1}" -f $b.Count, ((Call $b[0] 'GetBodyBox' | % { [math]::Round($_ * 1000, 2) }) -join ', ')); Save-ND 'WedgeKey_RD'
}



