# NEW DESIGN: build PrusaSlicer project 3MFs (one per print plate) for the Original Prusa MK4 (Input Shaper, 0.4 nozzle).
# PrusaSlicer 2.9.7's CLI can't merge several models (--merge crashes) and its --export-3mf stores no print settings, so:
#   1. the CLI writes the full config (printer + print + filament profile + our overrides) with --save,
#   2. this script writes the 3MF itself: one object per part, one build item per copy (= instances), laid out on the bed,
#      plus Metadata/Slic3r_PE.config (the settings) and Metadata/Slic3r_PE_model.config (object names).
# Open each file in PrusaSlicer, press A (arrange) if wanted, slice, and save.
param([string]$Only = '', [ValidateSet('PETG', 'PLA')][string]$Variant = 'PETG')
$ErrorActionPreference = 'Stop'
$ps = 'C:\Program Files\Prusa3D\PrusaSlicer\prusa-slicer-console.exe'
$nd = [string](Resolve-Path (Join-Path $PSScriptRoot '..'))   # cad; print files go to ..\printing; $src = Join-Path $nd 'Print_STL\oriented'; $out = Join-Path $nd 'Print_3MF'
if ($Variant -eq 'PLA') { $src = Join-Path $nd 'Print_PLA\STL'; $out = Join-Path $nd 'Print_PLA\3MF' }
New-Item -ItemType Directory -Force $out | Out-Null
$printer = 'Original Prusa MK4 Input Shaper 0.4 nozzle'; $bedX = 250.0; $bedY = 210.0; $gap = 8.0
$noSup = @('--no-support-material'); $shell = @('--perimeters', '4', '--top-solid-layers', '5', '--bottom-solid-layers', '4')
$plates = @(
    @{ name = '01_Tub_PETG'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = 'Prusament PETG @PGIS'; parts = @(, @('Tub_8WD__x1.STL', 'Tub', 1))
       opts = $shell + @('--fill-density', '25%', '--fill-pattern', 'gyroid') + $noSup },
    @{ name = '02_Deck_PETG'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = 'Prusament PETG @PGIS'; parts = @(, @('Deck_8WD_Slide__x1.STL', 'Deck', 1))
       opts = $shell + @('--fill-density', '25%', '--fill-pattern', 'gyroid') + $noSup },
    @{ name = '03_Gearbox_Covers_PETG'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = 'Prusament PETG @PGIS'; parts = @(, @('Pod_Cover_L__x2.STL', 'Gearbox cover', 2))
       opts = $shell + @('--fill-density', '30%', '--fill-pattern', 'gyroid') + $noSup },
    @{ name = '04_Gears_Keys_Bracket_PETG'; print = '0.15mm STRUCTURAL @MK4IS 0.4'; fil = 'Prusament PETG @PGIS'
       parts = @(@('Gear_Wheel_24T_m1.5__x8.STL', 'Wheel gear 24T', 8), @('Gear_Idler_16T_m1.5__x4.STL', 'Idler gear 16T', 4), @('Gear_Motor_16T_m1.5_DD__x2.STL', 'Motor gear 16T DD', 2), @('Sensor_Bracket_PressFit__x1.STL', 'Sensor bracket', 1), @('Deck_Key__x2.STL', 'Deck key', 2))
       opts = @('--layer-height', '0.12', '--first-layer-height', '0.2', '--perimeters', '3', '--top-solid-layers', '6', '--bottom-solid-layers', '5', '--fill-density', '100%', '--fill-pattern', 'rectilinear',
                '--support-material', '--support-material-auto', '--support-material-buildplate-only') },
    @{ name = '05_Wheels_TPU95A'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = 'Prusament TPU 95A @MK4'; parts = @(, @('Wheel_OnePiece__x8.STL', 'Wheel (TPU)', 8))
       opts = @('--perimeters', '3', '--top-solid-layers', '5', '--bottom-solid-layers', '4', '--fill-density', '25%', '--fill-pattern', 'gyroid') + $noSup }
)
if ($Variant -eq 'PLA') {
    # PLA variant: every rigid part PLA at 25 % gyroid; wheels TPU 95A exactly as in the PETG set; plus two test plates
    $pla = 'Prusament PLA @PGIS'; $fill = @('--fill-density', '25%', '--fill-pattern', 'gyroid')
    $gearOpts = @('--layer-height', '0.12', '--first-layer-height', '0.2', '--perimeters', '3', '--top-solid-layers', '6', '--bottom-solid-layers', '5') + $fill + @('--support-material', '--support-material-auto', '--support-material-buildplate-only')
    $wheelOpts = $plates[4].opts
    $plates = @(
        @{ name = '00_TEST_Gears_PLA'; print = '0.15mm STRUCTURAL @MK4IS 0.4'; fil = $pla
           parts = @(@('Gear_Wheel_24T_m1.5__x8.STL', 'Wheel gear 24T', 1), @('Gear_Idler_16T_m1.5__x4.STL', 'Idler gear 16T', 1), @('Gear_Motor_16T_m1.5_DD__x2.STL', 'Motor gear 16T DD', 1)); opts = $gearOpts },
        @{ name = '00_TEST_Wheel_TPU95A'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = 'Prusament TPU 95A @MK4'; parts = @(, @('Wheel_OnePiece__x8.STL', 'Wheel (TPU)', 1)); opts = $wheelOpts },
        @{ name = '01_Tub_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Tub_8WD__x1.STL', 'Tub', 1)); opts = $shell + $fill + $noSup },
        @{ name = '02_Deck_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Deck_8WD_Slide__x1.STL', 'Deck', 1)); opts = $shell + $fill + $noSup },
        @{ name = '03_Gearbox_Covers_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Pod_Cover_L__x2.STL', 'Gearbox cover', 2)); opts = $shell + $fill + $noSup },
        @{ name = '04_Gears_Keys_Bracket_PLA'; print = '0.15mm STRUCTURAL @MK4IS 0.4'; fil = $pla   # minus the test-printed gears
           parts = @(@('Gear_Wheel_24T_m1.5__x8.STL', 'Wheel gear 24T', 7), @('Gear_Idler_16T_m1.5__x4.STL', 'Idler gear 16T', 3), @('Gear_Motor_16T_m1.5_DD__x2.STL', 'Motor gear 16T DD', 1), @('Sensor_Bracket_PressFit__x1.STL', 'Sensor bracket', 1), @('Deck_Key__x2.STL', 'Deck key', 2)); opts = $gearOpts },
        @{ name = '05_Wheels_TPU95A'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = 'Prusament TPU 95A @MK4'; parts = @(, @('Wheel_OnePiece__x8.STL', 'Wheel (TPU)', 7)); opts = $wheelOpts },   # 7: one wheel was test-printed
        # belly clips under the tub floor: hold the cover bottom edges (3 + 1 spare), printed lying on the side profile
        @{ name = '07_Belly_Clips_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Belly_Clip__x3.STL', 'Belly clip', 4)); opts = @('--perimeters', '4', '--fill-density', '25%', '--fill-pattern', 'gyroid') + @('--brim-width', '4') + $noSup },
        # sensor bracket V2 (upright plate face down) + TPU caps for its 4 board pins (4 + 2 spares)
        @{ name = '08_Sensor_Bracket_V2_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Sensor_Bracket_V2__x1.STL', 'Sensor bracket V2', 1)); opts = @('--perimeters', '4', '--fill-density', '25%', '--fill-pattern', 'gyroid') + $noSup },
        @{ name = '09_Sensor_Pin_Caps_PLA'; print = '0.15mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Sensor_Pin_Cap__x4.STL', 'Sensor pin cap (PLA, slit)', 6)); opts = @('--perimeters', '3', '--fill-density', '25%', '--fill-pattern', 'gyroid') + @('--brim-width', '4') + $noSup },
        # combined add-on plates (2026-11-19/20): everything new on one PLA and one TPU plate
        @{ name = '10_AddOns_PLA'; print = '0.15mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(@('Sensor_Bracket_V2__x1.STL', 'Sensor bracket V2', 1), @('Belly_Clip__x3.STL', 'Belly clip', 4), @('UNO_Peg_Cap__x4.STL', 'UNO peg cap (PLA, slit)', 6), @('Sensor_Pin_Cap__x4.STL', 'Sensor pin cap (PLA, slit)', 6)); opts = @('--perimeters', '4', '--fill-density', '25%', '--fill-pattern', 'gyroid') + @('--brim-width', '4') + $noSup },
        # UNO hold-down caps (TPU, push onto the deck pegs above the UNO): 4 + 2 spares, closed end on the bed
        @{ name = '06_UNO_Caps_PLA'; print = '0.15mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('UNO_Peg_Cap__x4.STL', 'UNO peg cap (PLA, slit)', 6))
           opts = @('--perimeters', '3', '--fill-density', '25%', '--fill-pattern', 'gyroid') + @('--brim-width', '4') + $noSup }
    )
}
# ---------------- REDESIGN plates (PLA, 25 % gyroid; small parts at 0.15 mm with a brim) ----------------
$src = [string](Resolve-Path (Join-Path $nd '..\printing\STL')); $out = [string](Resolve-Path (Join-Path $nd '..\printing\3MF')); New-Item -ItemType Directory -Force $out | Out-Null
$pla = 'Prusament PLA @PGIS'; $fill = @('--fill-density', '25%', '--fill-pattern', 'gyroid')
# tub: supports everywhere (also inside the sideways wall holes), overhangs steeper than 55 deg from vertical
$tubSup = @('--support-material', '--support-material-auto', '--support-material-threshold', '55')
$plates = @(
    # combined plates (fewer print jobs): the tub and the electronics plate each leave a 64 mm strip that takes one gear cover
    @{ name = 'RDA_Tub_and_Cover_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(@('Tub_RD__x1.STL', 'Tub', 1), @('Pod_Cover_RD__x2.STL', 'Gear cover', 1)); opts = $shell + $fill + $tubSup },
    @{ name = 'RDB_Plate_and_Cover_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(@('Plate_RD__x1.STL', 'Electronics plate', 1), @('Pod_Cover_RD__x2.STL', 'Gear cover', 1)); opts = $shell + $fill + $noSup },
    @{ name = 'RDC_Drawer_and_Small_Parts_PLA'; print = '0.15mm STRUCTURAL @MK4IS 0.4'; fil = $pla
       parts = @(@('Drawer_RD__x1.STL', 'Battery drawer', 1), @('Sensor_Bracket_V2__x1.STL', 'Sensor bracket V2', 1), @('WedgeKey_RD__x6.STL', 'Wedge key', 8), @('Peg_Cap_RD__x13.STL', 'Peg cap', 16), @('Sensor_Pin_Cap__x4.STL', 'Sensor pin cap', 6))
       opts = @('--perimeters', '4') + $fill + $noSup + @('--brim-width', '4') },    # drivetrain, unchanged from the first design (all 14 gears + 8 wheels, in case of a full reprint)
    @{ name = 'RD06_Gears_PLA'; print = '0.15mm STRUCTURAL @MK4IS 0.4'; fil = $pla
       parts = @(@('Gear_Wheel_24T_m1.5__x8.STL', 'Wheel gear 24T', 8), @('Gear_Idler_16T_m1.5__x4.STL', 'Idler gear 16T', 4), @('Gear_Motor_16T_m1.5_DD__x2.STL', 'Motor gear 16T DD', 2))
       opts = @('--layer-height', '0.12', '--first-layer-height', '0.2', '--perimeters', '3', '--top-solid-layers', '6', '--bottom-solid-layers', '5') + $fill + @('--support-material', '--support-material-auto', '--support-material-buildplate-only') },
    @{ name = 'RD07_Wheels_TPU95A'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = 'Prusament TPU 95A @MK4'; parts = @(@('Wheel_OnePiece_R__x4.STL', 'Wheel right (TPU)', 4), @('Wheel_OnePiece_L__x4.STL', 'Wheel left, mirrored tread (TPU)', 4))
       opts = @('--perimeters', '3', '--top-solid-layers', '5', '--bottom-solid-layers', '4') + $fill + $noSup },    # the 4 mirrored LEFT wheels only (tread arrows point forward on both sides) - the reprint needed after 3 Dec
    @{ name = 'RD08_Wheels_Left_TPU95A'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = 'Prusament TPU 95A @MK4'; parts = @(, @('Wheel_OnePiece_L__x4.STL', 'Wheel left, mirrored tread (TPU)', 4))
       opts = @('--perimeters', '3', '--top-solid-layers', '5', '--bottom-solid-layers', '4') + $fill + $noSup },
    @{ name = 'RD01_Tub_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Tub_RD__x1.STL', 'Tub', 1)); opts = $shell + $fill + $tubSup },   # supports everywhere: wall holes, drawer opening, switch cut-out, lock pin
    @{ name = 'RD02_Electronics_Plate_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Plate_RD__x1.STL', 'Electronics plate', 1)); opts = $shell + $fill + $noSup },
    @{ name = 'RD03_Gear_Covers_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Pod_Cover_RD__x2.STL', 'Gear cover', 2)); opts = $shell + $fill + $noSup },
    # 60 % topology-optimised gear cover (smoothed mesh from the Simulation study, outer face down): supports for the lattice struts
    @{ name = 'RD09_Gear_Covers_Topo60_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Pod_Cover_RD_Topo60__x2.STL', 'Gear cover, 60 % topology', 2)); opts = $shell + $fill + $tubSup },
    @{ name = 'RD04_Battery_Drawer_PLA'; print = '0.20mm STRUCTURAL @MK4IS 0.4'; fil = $pla; parts = @(, @('Drawer_RD__x1.STL', 'Battery drawer', 1)); opts = $shell + $fill + $noSup },
    @{ name = 'RD05_Small_Parts_PLA'; print = '0.15mm STRUCTURAL @MK4IS 0.4'; fil = $pla
       parts = @(@('Sensor_Bracket_V2__x1.STL', 'Sensor bracket V2', 1), @('WedgeKey_RD__x6.STL', 'Wedge key', 8), @('Peg_Cap_RD__x13.STL', 'Peg cap', 16), @('Sensor_Pin_Cap__x4.STL', 'Sensor pin cap', 6))
       opts = @('--perimeters', '4') + $fill + $noSup + @('--brim-width', '4') }
)
function Mesh([string]$f) {   # binary STL -> deduplicated vertices + triangles (as XML fragments), bbox
    $b = [IO.File]::ReadAllBytes($f); $n = [BitConverter]::ToUInt32($b, 80)
    $idx = @{}; $vx = New-Object Text.StringBuilder; $tr = New-Object Text.StringBuilder; $nv = 0; $mn = @(1e9, 1e9, 1e9); $mx = @(-1e9, -1e9, -1e9)
    $inv = [Globalization.CultureInfo]::InvariantCulture
    for ($i = 0; $i -lt $n; $i++) {
        $t = @(0, 0, 0)
        for ($v = 0; $v -lt 3; $v++) {
            $o = 84 + 50 * $i + 12 + 12 * $v; $x = [BitConverter]::ToSingle($b, $o); $y = [BitConverter]::ToSingle($b, $o + 4); $z = [BitConverter]::ToSingle($b, $o + 8)
            $k = $x.ToString('R', $inv) + ' ' + $y.ToString('R', $inv) + ' ' + $z.ToString('R', $inv)
            if (-not $idx.ContainsKey($k)) { $idx[$k] = $nv; [void]$vx.Append(('<vertex x="{0}" y="{1}" z="{2}"/>' -f $x.ToString('R', $inv), $y.ToString('R', $inv), $z.ToString('R', $inv))); $nv++
                $c = @($x, $y, $z); for ($a = 0; $a -lt 3; $a++) { if ($c[$a] -lt $mn[$a]) { $mn[$a] = $c[$a] }; if ($c[$a] -gt $mx[$a]) { $mx[$a] = $c[$a] } } }
            $t[$v] = $idx[$k]
        }
        if ($t[0] -ne $t[1] -and $t[1] -ne $t[2] -and $t[0] -ne $t[2]) { [void]$tr.Append(('<triangle v1="{0}" v2="{1}" v3="{2}"/>' -f $t[0], $t[1], $t[2])) }
    }
    return @{ v = $vx.ToString(); t = $tr.ToString(); ntri = ([regex]::Matches($tr.ToString(), '<triangle')).Count; sx = $mx[0] - $mn[0]; sy = $mx[1] - $mn[1]; cx = ($mx[0] + $mn[0]) / 2; cy = ($mx[1] + $mn[1]) / 2; z0 = $mn[2] }
}
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
foreach ($p in $plates) {
    if ($Only -and $p.name -notlike "*$Only*") { continue }
    # 1. full config from the stock profiles + overrides
    $cfg = Join-Path $env:TEMP "$($p.name).ini"; if (Test-Path $cfg) { Remove-Item $cfg }
    $a = @('--printer-profile', $printer, '--print-profile', $p.print, '--material-profile', $p.fil) + $p.opts + @('--save', $cfg, (Join-Path $src $p.parts[0][0]))
    [void](& $ps @a 2>&1); if (-not (Test-Path $cfg)) { throw "config export failed for $($p.name)" }
    # 2. objects and a simple shelf layout (largest first)
    $objs = @(); $id = 1
    foreach ($pt in $p.parts) { $m = Mesh (Join-Path $src $pt[0]); $objs += @{ id = $id; name = $pt[1]; file = $pt[0]; n = [int]$pt[2]; m = $m }; $id++ }
    $items = @(); foreach ($o in $objs) { for ($k = 0; $k -lt $o.n; $k++) { $items += @{ o = $o; w = $o.m.sx; d = $o.m.sy } } }
    $items = @($items | Sort-Object { - $_.d }, { - $_.w })
    $x = 0.0; $y = 0.0; $row = 0.0; $placed = @()
    foreach ($it in $items) {
        if ($x -gt 0 -and $x + $it.w -gt $bedX) { $x = 0.0; $y += $row + $gap; $row = 0.0 }
        $placed += @{ o = $it.o; tx = $x + $it.w / 2; ty = $y + $it.d / 2 }; $x += $it.w + $gap; if ($it.d -gt $row) { $row = $it.d }
    }
    $usedX = ($placed | ForEach-Object { $_.tx + $_.o.m.sx / 2 } | Measure-Object -Maximum).Maximum; $usedY = $y + $row
    $fits = ($usedX -le $bedX) -and ($usedY -le $bedY)
    $offX = ($bedX - $usedX) / 2; $offY = ($bedY - $usedY) / 2
    # 3. 3MF parts
    $inv = [Globalization.CultureInfo]::InvariantCulture
    $res = ($objs | ForEach-Object { '<object id="{0}" type="model"><mesh><vertices>{1}</vertices><triangles>{2}</triangles></mesh></object>' -f $_.id, $_.m.v, $_.m.t }) -join "`n"
    $build = ($objs | ForEach-Object { $o = $_; $placed | Where-Object { $_.o.id -eq $o.id } | ForEach-Object {
                '<item objectid="{0}" transform="1 0 0 0 1 0 0 0 1 {1} {2} {3}" printable="1"/>' -f $o.id, ($_.tx + $offX - $o.m.cx).ToString('0.###', $inv), ($_.ty + $offY - $o.m.cy).ToString('0.###', $inv), (- $o.m.z0).ToString('0.###', $inv) } }) -join "`n"
    $model = @"
<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06">
 <metadata name="slic3rpe:Version3mf">1</metadata>
 <metadata name="Title">$($p.name)</metadata>
 <metadata name="Designer">Case Study CPPS - 8WD robot</metadata>
 <resources>
$res
 </resources>
 <build>
$build
 </build>
</model>
"@
    $mcfg = "<?xml version=`"1.0`" encoding=`"UTF-8`"?>`n<config>`n" + (($objs | ForEach-Object { " <object id=`"$($_.id)`" instances_count=`"$($_.n)`">`n  <metadata type=`"object`" key=`"name`" value=`"$($_.name)`"/>`n  <volume firstid=`"0`" lastid=`"$($_.m.ntri - 1)`">`n   <metadata type=`"volume`" key=`"name`" value=`"$($_.file)`"/>`n  </volume>`n </object>" }) -join "`n") + "`n</config>`n"
    $pecfg = "; generated by PrusaSlicer 2.9.7+win64 on 2026-11-09 at 12:00:00 UTC`n`n" + ((Get-Content $cfg | Where-Object { $_ -match '^\w+ = ' } | ForEach-Object { "; $_" }) -join "`n") + "`n"
    $ct = '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="text/xml"/></Types>'
    $rels = '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
    $f3 = Join-Path $out "$($p.name).3mf"; if (Test-Path $f3) { Remove-Item $f3 }
    $zip = [IO.Compression.ZipFile]::Open($f3, 'Create')
    foreach ($e in @(@('[Content_Types].xml', $ct), @('_rels/.rels', $rels), @('3D/3dmodel.model', $model), @('Metadata/Slic3r_PE.config', $pecfg), @('Metadata/Slic3r_PE_model.config', $mcfg))) {
        $w = New-Object IO.StreamWriter(($zip.CreateEntry($e[0], 'Optimal')).Open(), (New-Object Text.UTF8Encoding($false))); $w.Write($e[1]); $w.Close() }
    $zip.Dispose()
    Write-Output ("{0,-28} {1,2} pieces, layout {2:N0} x {3:N0} mm on 250 x 210 -> {4}; {5:N0} kB" -f $p.name, $placed.Count, $usedX, $usedY, $(if ($fits) { 'fits' } else { 'DOES NOT FIT (arrange in PrusaSlicer)' }), ((Get-Item $f3).Length / 1kB))
}















