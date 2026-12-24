# REDESIGN: pictures of the battery drawer - robot from behind, and the drawer with the battery alone. Nothing is saved.
param([string]$Out = (Join-Path $PSScriptRoot '..\renders'))
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if (-not ([string](Call $asm 'GetPathName')).StartsWith($script:ND)) { throw 'SAFETY: not the Redesign assembly' }
$title = [string](Call $asm 'GetTitle'); $ext = GetP $asm 'Extension'; $Out = [string](Resolve-Path $Out)
$all = @(Call $asm 'GetComponents' @($true) | ForEach-Object { [string](GetP $_ 'Name2') })
function SetVis([string[]]$names, [bool]$show) { foreach ($n in $names) { Call $asm 'ClearSelection2' @($true) | Out-Null; [void](Call $ext 'SelectByID2' @("$n@$title", 'COMPONENT', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0)); if ($show) { Call $asm 'ShowComponent2' | Out-Null } else { Call $asm 'HideComponent2' | Out-Null } }; Call $asm 'ClearSelection2' @($true) | Out-Null }
function Snap([string]$view, [string]$file, [double]$rx = 0, [double]$ry = 0) { [void](Call $asm 'ShowNamedView2' @($view, -1)); if ($rx -or $ry) { [void](Call (GetP $asm 'ActiveView') 'RotateAboutCenter' @($rx, $ry)) }; [void](Call $asm 'ViewZoomtofit2'); [void](Call $asm 'GraphicsRedraw2'); Start-Sleep 1; "{0}: {1}" -f $file, (Call $asm 'SaveAs3' @([string](Join-Path $Out $file), 0, 1)) }
Snap '*Back' 'RD_Rear.png' 0.45 0.55
$hide = @($all | Where-Object { $_ -notmatch '^(Drawer_RD|Battery_4xAA)-' }); SetVis $hide $false
Snap '*Back' 'RD_Drawer.png' 0.45 0.55
SetVis $hide $true
[void](Call $asm 'ShowNamedView2' @('*Isometric', 7)); [void](Call $asm 'ViewZoomtofit2')
