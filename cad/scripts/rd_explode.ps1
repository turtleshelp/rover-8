# REDESIGN: exploded view in the build order of the README (motors -> gears -> covers + wedge keys -> wheels ->
# drawer + battery -> electronics plate + caps), with explode lines. Replaces the stale "Exploded View1" of the old deck
# design. Axes: X forward, Y left, Z up. The steps are listed in DISASSEMBLY order (outermost part first), which is what
# SOLIDWORKS plays when it animates the explode. Saves the assembly only with -Save (a backup is made first).
param([switch]$Save)
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
# backup BEFORE SolidWorks opens the file: touching the folder while it is open made the next explode API calls fail
if ($Save) {
    $bk = Join-Path $script:ND ('_backup_{0:yyyy-MM-dd}_before_explode' -f (Get-Date)); $bakFile = Join-Path $bk '8WD_Redesign.SLDASM'
    if (Test-Path $bakFile) { "backup kept: $bakFile" } else { New-Item -ItemType Directory -Force $bk | Out-Null; Copy-Item $p $bakFile; "backup: $bakFile" }   # not $bf: PowerShell names ignore case, $bf would overwrite $BF (binding flags)
}
$asm = GetP $sw 'ActiveDoc'   # reuse the assembly when it is already open (a 2nd OpenDoc on it can fail)
if (-not $asm -or [string](Call $asm 'GetPathName') -ne $p) { [void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc' }
if (-not ([string](Call $asm 'GetPathName')).StartsWith($script:ND)) { throw 'SAFETY: not the Redesign assembly' }
$title = [string](Call $asm 'GetTitle'); $ext = GetP $asm 'Extension'; $cfg = Call $asm 'GetActiveConfiguration'; $cfgName = [string](GetP $cfg 'Name')
$comps = @{}; foreach ($c in @(Call $asm 'GetComponents' @($true))) { $comps[[string](GetP $c 'Name2')] = GetP (GetP $c 'Transform2') 'ArrayData' }
$all = @($comps.Keys)
function Pick([string]$rx, [scriptblock]$where = { $true }) { @($all | Where-Object { $_ -match $rx } | Where-Object { $t = $comps[$_]; & $where $t } | Sort-Object) }

# ---- groups (origin t[9..11] in m) ----
$plateCaps  = @(Pick '^UNO_Peg_Cap-' { param($t) $t[11] * 1000 -gt 50 -and $t[11] * 1000 -lt 56 -and [math]::Abs($t[9] * 1000) -gt 100 })
$drawerCap  = @(Pick '^UNO_Peg_Cap-' { param($t) $t[9] * 1000 -lt -115 })
$boardCaps  = @(Pick '^UNO_Peg_Cap-' { param($t) $t[11] * 1000 -gt 56 })
$plateMod   = @(Pick '^(Plate_RD|L298N_Module|UNO_R3|ESP8266_Shield|Breadboard_Mini|SG90_Servo|SG90_Horn|Sensor_Bracket_V2|HC_SR04|Sensor_Pin_Cap|Screw_M2x8_PT_pan)-') + $boardCaps
$drawer     = @(Pick '^Drawer_RD-'); $battery = @(Pick '^Battery_4xAA-'); $switch = @(Pick '^KCD11_Rocker_Switch-')
$L = { $comps[$_][10] -gt 0 }; $R = { $comps[$_][10] -lt 0 }
$wheels     = @(Pick '^Wheel_OnePiece')
$keys       = @(Pick '^WedgeKey_RD-')
$covers     = @(Pick '^Pod_Cover_RD-')
$gears      = @(Pick '^Gear_')
$motors     = @(Pick '^TT_Motor-'); $screws = @(Pick '^Screw_M3x30_ISO7045-'); $nuts = @(Pick '^Nut_M3_ISO4032-')
$side = { param($names, [int]$s) @($names | Where-Object { [math]::Sign($comps[$_][10]) -eq $s }) }
"plate caps {0}, drawer cap {1}, board caps {2}, plate module {3}, wheels {4}, keys {5}, covers {6}, gears {7}, motors {8}, screws {9}, nuts {10}" -f $plateCaps.Count, $drawerCap.Count, $boardCaps.Count, $plateMod.Count, $wheels.Count, $keys.Count, $covers.Count, $gears.Count, $motors.Count, $screws.Count, $nuts.Count
$counted = @($plateCaps + $drawerCap + $plateMod + $drawer + $battery + $switch + $wheels + $keys + $covers + $gears + $motors + $screws + $nuts | Sort-Object -Unique)
"exploded: {0} of {1} components; not moved: {2}" -f $counted.Count, $all.Count, (($all | Where-Object { $counted -notcontains $_ }) -join ', ')

# ---- replace the stale exploded view ----
if ((Call $asm 'GetExplodedViewCount2' @($cfgName)) -gt 0) { $oldViews = @(Call $asm 'GetExplodedViewNames2' @($cfgName)) } else { $oldViews = @() }
foreach ($v in $oldViews) {
    if (-not $v) { continue }
    Call $asm 'ClearSelection2' @($true) | Out-Null
    if (-not (Call $ext 'SelectByID2' @([string]$v, 'EXPLODEDVIEWS', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0))) { throw "cannot select $v" }
    if (-not (Call $ext 'DeleteSelection2' @([int]0))) { throw "cannot delete $v" }; "deleted old view: $v"
}
if (-not (Call $asm 'CreateExplodedView')) { throw 'CreateExplodedView failed' }
# SW 2026 seeds a new view with an automatic step ('Chain1') that scatters all 71 components, the fixed tub too: remove it
for ($k = 1; $k -le 5 -and (Call $cfg 'GetNumberOfExplodeSteps') -gt 0; $k++) { [void](Call $cfg 'DeleteExplodeStep' @([string]"Chain$k")) }
if ((Call $cfg 'GetNumberOfExplodeSteps') -ne 0) { throw 'could not clear the automatic explode step of the new view' }

$BF2 = [Reflection.BindingFlags]::InvokeMethod
function Step([string]$label, [string[]]$names, [int]$axis, [double]$mm) {   # axis 0 X, 1 Y, 2 Z (assembly); mm signed
    if (-not $names.Count) { return }
    Call $asm 'ClearSelection2' @($true) | Out-Null
    foreach ($n in $names) { if (-not (Call $ext 'SelectByID2' @("$n@$title", 'COMPONENT', 0.0, 0.0, 0.0, $true, 1, $NoCallout, 0))) { throw "cannot select $n" } }
    $args2 = [object[]]@(([math]::Abs($mm) / 1000), $axis, ($mm -lt 0), 0.0, 0, $false, $false, $false, 0)
    $pm = [Reflection.ParameterModifier]::new(9); $pm[8] = $true
    $s = [System.__ComObject].InvokeMember('AddExplodeStep2', $BF2, $null, $cfg, $args2, [Reflection.ParameterModifier[]]@($pm), $null, $null)
    if (-not $s) { throw "explode step '$label' failed (error $($args2[8]))" }
    "{0,-34} {1,2} comps  {2}{3,5} mm" -f $label, $names.Count, ('X', 'Y', 'Z')[$axis], $mm
}
# explode distances (mm) - wide enough that every part stands free in the iso picture
$D = @{ Plate = 240; PlateCaps = 60; BoardCaps = 35; DrawerCap = 70; Drawer = 190; Battery = 60; Switch = 60
        Wheels = 200; Keys = 60; Covers = 120; Gears = 45; Motors = 110; Screws = 60; Nuts = 25 }
Step 'plate caps up'              $plateCaps 2 ($D.Plate + $D.PlateCaps)
Step 'electronics plate module up' $plateMod 2 $D.Plate
Step 'board caps up'              $boardCaps 2 $D.BoardCaps
Step 'drawer cap out the back'    $drawerCap 0 (-$D.DrawerCap)
Step 'drawer + battery out'       ($drawer + $battery) 0 (-$D.Drawer)
Step 'battery out of the drawer'  $battery 2 $D.Battery
Step 'power switch out the back'  $switch 0 (-$D.Switch)
Step 'left wheels'                (& $side $wheels 1) 1 $D.Wheels
Step 'right wheels'               (& $side $wheels -1) 1 (-$D.Wheels)
Step 'wedge keys up'              $keys 2 $D.Keys
Step 'left cover'                 (& $side $covers 1) 1 $D.Covers
Step 'right cover'                (& $side $covers -1) 1 (-$D.Covers)
Step 'left gears'                 (& $side $gears 1) 1 $D.Gears
Step 'right gears'                (& $side $gears -1) 1 (-$D.Gears)
Step 'motors + kit screws up'     ($motors + $screws + $nuts) 2 $D.Motors
Step 'left screws out'            (& $side $screws 1) 1 $D.Screws
Step 'right screws out'           (& $side $screws -1) 1 (-$D.Screws)
Step 'left nuts in'               (& $side $nuts 1) 1 (-$D.Nuts)
Step 'right nuts in'              (& $side $nuts -1) 1 $D.Nuts
Call $asm 'ClearSelection2' @($true) | Out-Null
$views = @(Call $asm 'GetExplodedViewNames2' @($cfgName)); "views now: " + ($views -join ', ')
[void](Call $asm 'ShowExploded2' @($true, [string]$views[-1]))

# ---- explode lines (3D sketch in the exploded view): from the assembled position to the exploded one ----
$skm = GetP $asm 'SketchManager'; SetP $skm 'AddToDB' $true
Call $skm 'InsertExplodeLineSketch' | Out-Null
function Ln($a, $b) {   # one line, then fixed on its own so the sketch ends fully defined (black lines, not under-defined blue)
    $seg = Call $skm 'CreateLine' @(($a[0] / 1000), ($a[1] / 1000), ($a[2] / 1000), ($b[0] / 1000), ($b[1] / 1000), ($b[2] / 1000)); if (-not $seg) { throw 'explode line failed' }
    Call $asm 'ClearSelection2' @($true) | Out-Null; [void](Call $seg 'Select4' @($false, $NoCallout)); Call $asm 'SketchAddConstraints' @('sgFIXED') | Out-Null; Call $asm 'ClearSelection2' @($true) | Out-Null }
$nl = 0
foreach ($x in -90.6, -30.2, 30.2, 90.6) { foreach ($s in 1, -1) { Ln @($x, ($s * 88.5), 28) @($x, ($s * (89.5 + $D.Wheels)), 28); $nl++ } }   # wheel axles: gear, cover hole, wheel
foreach ($x in -60.4, 0, 60.4) { foreach ($s in 1, -1) { Ln @($x, ($s * 66.7), 51.3) @($x, ($s * 66.7), (40.3 + $D.Keys)); $nl++ } }      # wedge keys up out of the slots
foreach ($x in -107.9, 107.9) { foreach ($y in -65.5, 65.5) { Ln @($x, $y, 54.5) @($x, $y, (54.5 + $D.Plate + $D.PlateCaps)); $nl++ } }  # plate pins -> plate -> caps
Ln @(-120, 0, 45) @((-117.1 - $D.DrawerCap), 0, 45); $nl++                                                              # drawer cap
Ln @(-129, 0, 30) @((-47.7 - $D.Drawer), 0, 30); $nl++                                                                  # drawer slides out the back
foreach ($s in 1, -1) { Ln @(-20.6, ($s * 60.7), 39.2) @(-20.6, ($s * 60.7), (16.8 + $D.Motors)); $nl++ }                   # motors up
$st = Call (GetP $skm 'ActiveSketch') 'GetConstrainedStatus'; SetP $skm 'AddToDB' $false
Call $skm 'InsertExplodeLineSketch' | Out-Null
"explode line sketch status: $st (3 = fully defined)"
"explode lines: $nl"

[void](Call $asm 'ShowNamedView2' @('*Isometric', 7)); [void](Call $asm 'ViewZoomtofit2'); [void](Call $asm 'GraphicsRedraw2')
if ($Save) {
    [void](Call $asm 'ShowExploded2' @($false, [string]$views[-1]))
    $e = Call $asm 'Save2' @($true); "saved (status $e); SW {0:N0} MB" -f ((Get-Process SLDWORKS).WorkingSet64 / 1MB)
}
