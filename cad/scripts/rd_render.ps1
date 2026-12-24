# REDESIGN renders: full robot (front and rear iso), top, both sides (tread direction), lower bay (plate + electronics
# hidden) and the electronics plate module alone. Components are hidden only for the capture; nothing is saved.
param([string]$Out = (Join-Path $PSScriptRoot '..\renders'))
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if (-not ([string](Call $asm 'GetPathName')).StartsWith($script:ND)) { throw 'SAFETY: not the Redesign assembly' }
$title = [string](Call $asm 'GetTitle'); $ext = GetP $asm 'Extension'
New-Item -ItemType Directory -Force $Out | Out-Null; $Out = [string](Resolve-Path $Out)
$comps = @{}; foreach ($c in @(Call $asm 'GetComponents' @($true))) { $comps[[string](GetP $c 'Name2')] = GetP (GetP $c 'Transform2') 'ArrayData' }
$all = @($comps.Keys)
function SetVis([string[]]$names, [bool]$show) { foreach ($n in $names) { Call $asm 'ClearSelection2' @($true) | Out-Null; [void](Call $ext 'SelectByID2' @("$n@$title", 'COMPONENT', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0)); if ($show) { Call $asm 'ShowComponent2' | Out-Null } else { Call $asm 'HideComponent2' | Out-Null } }; Call $asm 'ClearSelection2' @($true) | Out-Null }
function Snap([string]$view, [string]$file, [double]$rx = 0, [double]$ry = 0) { [void](Call $asm 'ShowNamedView2' @($view, -1)); if ($rx -or $ry) { [void](Call (GetP $asm 'ActiveView') 'RotateAboutCenter' @($rx, $ry)) }; [void](Call $asm 'ViewZoomtofit2'); [void](Call $asm 'GraphicsRedraw2'); Start-Sleep 1; "{0}: {1}" -f $file, (Call $asm 'SaveAs3' @([string](Join-Path $Out $file), 0, 1)) }
$plateGroup = @($all | Where-Object { $_ -match '^(Plate_RD|L298N_Module|UNO_R3|ESP8266_Shield|Breadboard_Mini|SG90_Servo|SG90_Horn|Sensor_Bracket_V2|HC_SR04|Sensor_Pin_Cap|Screw_M2x8_PT_pan)-' -or ($_ -like 'UNO_Peg_Cap-*' -and $comps[$_][11] * 1000 -gt 56) })
Snap '*Isometric' 'RD_Iso.png'
Snap '*Top' 'RD_Top.png'
Snap '*Back' 'RD_Rear.png' 0.45 0.55
Snap '*Right' 'RD_Side_Right.png'
Snap '*Left' 'RD_Side_Left.png'
SetVis $plateGroup $false
Snap '*Isometric' 'RD_LowerBay_Iso.png'; Snap '*Top' 'RD_LowerBay_Top.png'
SetVis $plateGroup $true
$hide2 = @($all | Where-Object { $plateGroup -notcontains $_ }); SetVis $hide2 $false
Snap '*Isometric' 'RD_Plate_Module.png'
SetVis $hide2 $true
[void](Call $asm 'ShowNamedView2' @('*Isometric', 7)); [void](Call $asm 'ViewZoomtofit2')
