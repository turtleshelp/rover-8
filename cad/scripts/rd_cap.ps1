# REDESIGN: the one cap type that locks every pin (plate, covers, drawer, UNO, L298N). PLA, slit so it springs.
#   Ø4.4 x 4.5, blind bore Ø3.1 x 3.0 (pins stick out 2.9 mm), Ø3.4 x 0.3 lead-in, 0.5 mm slit up the skirt.
#   Ø4.4 because the UNO's DC jack and header are 2.33 mm from two of its hole centres.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
Open-ND 'UNO_Peg_Cap'
$f = Features; foreach ($x in ($f[($f.Count - 1)..0])) { Remove-Feature $x }
Sk 'Top Plane'; Circ 0 0 0 4.4; Ex 0 4.5
Sk 'Top Plane'; Circ 0 0 0 3.1; Cut 0 3.0
Sk 'Top Plane'; Circ 0 0 0 3.4; Cut 0 0.3
Sk 'Top Plane'; RectXY 0 -0.25 2.7 0.25; Cut 0 3.0
$b = @(Call $script:doc 'GetBodies2' @(0, $true)); Write-Output ("cap: {0} body, box {1}" -f $b.Count, ((Call $b[0] 'GetBodyBox' | % { [math]::Round($_ * 1000, 2) }) -join ', '))
Save-ND 'UNO_Peg_Cap'
