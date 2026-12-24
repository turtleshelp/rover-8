# REDESIGN assembly: (re)places the chassis parts, the electronics (shortest wiring), the left motor facing the rear,
# the wedge keys and the pin caps, and locks everything. Safe to re-run: it removes and re-adds the parts it manages.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if (-not ([string](Call $asm 'GetPathName')).StartsWith($script:ND)) { throw 'SAFETY: not the Redesign assembly' }
$title = [string](Call $asm 'GetTitle'); $ext = GetP $asm 'Extension'
try { [void](Call $asm 'ShowExploded2' @($false, 'Exploded View1')) } catch {}
function Sel([string]$n, [bool]$app, [int]$mark = 0) { if (-not (Call $ext 'SelectByID2' @("$n@$title", 'COMPONENT', 0.0, 0.0, 0.0, $app, $mark, $NoCallout, 0))) { throw "cannot select $n" } }
function Names { @(@(Call $asm 'GetComponents' @($true)) | ForEach-Object { [string](GetP $_ 'Name2') }) }
# ---- 1. remove the managed parts (and any left over from the first design) ----
$old = @(Names | Where-Object { $_ -match '^(Tub_8WD|Pod_Cover_L|Deck_8WD_Slide|Deck_Key|Belly_Clip|KCD11_Rocker_Switch|L298N_Module|Battery_4xAA|UNO_R3|ESP8266_Shield|UNO_Peg_Cap|Tub_RD|Pod_Cover_RD|Plate_RD|Drawer_RD|Breadboard_Mini|TieBar_RD|WedgeKey_RD)-' })
$m = @{}; foreach ($c in @(Call $asm 'GetComponents' @($true))) { $m[[string](GetP $c 'Name2')] = GetP (GetP $c 'Transform2') 'ArrayData' }
$old += @(Names | Where-Object { ($_ -like 'TT_Motor-*' -or $_ -like 'Screw_M3x30_ISO7045-*' -or $_ -like 'Nut_M3_ISO4032-*') -and $m[$_][10] -gt 0 })   # left motor + its screws/nuts
if ($old.Count) { Call $asm 'ClearSelection2' @($true) | Out-Null; foreach ($n in $old) { Sel $n $true }; Write-Output ("removed {0}: {1}" -f $old.Count, (Call $ext 'DeleteSelection2' @([int]0))) }
# ---- 2. add ----
$parts = 'WedgeKey_RD', 'Breadboard_Mini', 'Tub_RD', 'Pod_Cover_RD', 'Plate_RD', 'Drawer_RD', 'Battery_4xAA', 'KCD11_Rocker_Switch', 'L298N_Module', 'UNO_R3', 'ESP8266_Shield', 'UNO_Peg_Cap', 'TT_Motor', 'Screw_M3x30_ISO7045', 'Nut_M3_ISO4032'
foreach ($k in $parts) { [void](Call $sw 'DocumentVisible' @($false, 1)); [void](Call $sw 'OpenDoc' @([string](Join-Path $script:ND "$k.SLDPRT"), 1)); [void](Call $sw 'DocumentVisible' @($true, 1)) }
[void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM'))
function Lock([string]$n, [string]$to) {
    Call $asm 'ClearSelection2' @($true) | Out-Null; Sel $n $false 1; Sel $to $true 1
    $a15 = [object[]]@(16, 0, $false, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0, $false, $false, 0, [int]0); $pm = New-Object Reflection.ParameterModifier 15; $pm[14] = $true
    [bool][System.__ComObject].InvokeMember('AddMate5', $BF::InvokeMethod, $null, $asm, $a15, @($pm), $null, $null)
}
$script:added = @()
function Add([string]$part, [double[]]$rot, [double[]]$pos, [string]$lockTo) {
    $c = Call $asm 'AddComponent5' @([string](Join-Path $script:ND "$part.SLDPRT"), 0, '', $false, '', 0.0, 0.0, 0.0)
    if (-not $c) {   # the part document was closed meanwhile (seen with big downloaded models): open it again and retry
        [void](Call $sw 'DocumentVisible' @($false, 1)); [void](Call $sw 'OpenDoc' @([string](Join-Path $script:ND "$part.SLDPRT"), 1)); [void](Call $sw 'DocumentVisible' @($true, 1))
        [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM'))
        $c = Call $asm 'AddComponent5' @([string](Join-Path $script:ND "$part.SLDPRT"), 0, '', $false, '', 0.0, 0.0, 0.0)
        if (-not $c) { throw "cannot add $part" }
    }
    SetP $c 'Transform2' (Call $mu 'CreateTransform' @(, [double[]]($rot + @(($pos[0] / 1000), ($pos[1] / 1000), ($pos[2] / 1000), 1, 0, 0, 0))))
    $n = [string](GetP $c 'Name2'); $script:added += $n
    if ($lockTo) { $ok = Lock $n $lockTo } else { Call $asm 'ClearSelection2' @($true) | Out-Null; Sel $n $false 0; Call $asm 'FixComponent' | Out-Null; $ok = 'fixed' }
    Write-Host ("  {0,-26} ({1:N2}, {2:N2}, {3:N2}) -> {4}: {5}" -f $n, $pos[0], $pos[1], $pos[2], $(if ($lockTo) { $lockTo } else { 'ground' }), $ok)
    return $n
}
$I = [double[]]@(1, 0, 0, 0, 1, 0, 0, 0, 1); $Rz = [double[]]@(-1, 0, 0, 0, -1, 0, 0, 0, 1)
$tub = Add 'Tub_RD' $I @(0, 0, 0) ''
[void](Add 'Pod_Cover_RD' $I @(0, 2.5, 0) $tub); [void](Add 'Pod_Cover_RD' $Rz @(0, -2.5, 0) $tub)
$plate = Add 'Plate_RD' $I @(0, 0, 0) $tub
[void](Add 'Drawer_RD' $I @(0, 0, 0) $tub)
[void](Add 'Battery_4xAA' $I @(-80.9, 0, 17.6) $tub)
[void](Add 'KCD11_Rocker_Switch' ([double[]]@(0, -1, 0, 0, 0, 1, -1, 0, 0)) @(-114.1, -45, 30) $tub)
# left TT motor, facing the rear like the right one (turned 180 deg about its shaft), + kit screws and nuts
[void](Add 'TT_Motor' ([double[]]@(0, 0, 1, 0, -1, 0, 1, 0, 0)) @(0, 60.7, 28) $tub)
foreach ($z in 19.2, 36.8) { [void](Add 'Screw_M3x30_ISO7045' $I @(-20.6, 73, $z) $tub); [void](Add 'Nut_M3_ISO4032' ([double[]]@(1, 0, 0, 0, 0, -1, 0, 1, 0)) @(-20.6, 51.4, $z) $tub) }
# electronics on the plate
[void](Add 'L298N_Module' ([double[]]@(0, 1, 0, -1, 0, 0, 0, 0, 1)) @(-82, 0, 58.5) $plate)   # turned 90 deg: heatsink to the rear (-X)
[void](Add 'Breadboard_Mini' $I @(-6.5, 37.5, 54.5) $plate)                                       # mini breadboard, stuck on beside the UNO
$Ru = [double[]]@(0, 1, 0, -1, 0, 0, 0, 0, 1)                                                           # UNO turned 90 deg
[void](Add 'UNO_R3' $Ru @(15, -70, 60.5) $plate); [void](Add 'ESP8266_Shield' $Ru @(15, -70, 74) $plate)
foreach ($h in @(@(13.97, 2.54), @(15.24, 50.8), @(66.04, 7.62), @(66.04, 35.56))) { [void](Add 'UNO_Peg_Cap' $I @((15 - $h[1]), (-70 + $h[0]), 62.1) $plate) }
foreach ($dx in -18.5, 18.5) { foreach ($dy in -18.5, 18.5) { [void](Add 'UNO_Peg_Cap' $I @((-82 + $dx), $dy, 60.1) $plate) } }
# caps on the plate corners and the drawer lock; wedge keys lock the covers
foreach ($x in -107.85, 107.85) { foreach ($y in -65.5, 65.5) { [void](Add 'UNO_Peg_Cap' $I @($x, $y, 54.5) $tub) } }
foreach ($x in -60.4, 0, 60.4) { [void](Add 'WedgeKey_RD' $I @($x, 0, 0) $tub); [void](Add 'WedgeKey_RD' $Rz @($x, 0, 0) $tub) }   # cover locks: wedge keys
[void](Add 'UNO_Peg_Cap' ([double[]]@(0, -1, 0, 0, 0, 1, -1, 0, 0)) @(-117.1, 0, 45) $tub)
foreach ($k in $parts) { Call $sw 'CloseDoc' @("$k.SLDPRT") | Out-Null }
# ---- 3. lock what lost its mates: sensor module to the plate, the rest to the tub ----
foreach ($c in @(Call $asm 'GetComponents' @($true))) {
    $n = [string](GetP $c 'Name2'); if ($script:added -contains $n -or (Call $c 'IsFixed')) { continue }
    if (@(Call $c 'GetMates').Count) { continue }
    $to = if ($n -match '^(SG90_Servo|SG90_Horn|Sensor_Bracket_V2|HC_SR04|Sensor_Pin_Cap|Screw_M2x8_PT_pan)-') { $plate } else { $tub }
    Write-Output ("  relock {0,-26} -> {1}: {2}" -f $n, $to, (Lock $n $to))
}
Call $asm 'ClearSelection2' @($true) | Out-Null
Write-Output ("save: {0}; components {1}" -f (Call $asm 'Save2' @($true)), (Call $asm 'GetComponentCount' @($false)))
