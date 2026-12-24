# REDESIGN: pictures of the cover lock - one cover with its 3 wedge keys (seen from the tub side), and the lower bay
# with the plate removed. Components are hidden only for the capture; nothing is saved.
param([string]$Out = (Join-Path $PSScriptRoot '..\renders'))
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if (-not ([string](Call $asm 'GetPathName')).StartsWith($script:ND)) { throw 'SAFETY: not the Redesign assembly' }
$title = [string](Call $asm 'GetTitle'); $ext = GetP $asm 'Extension'; $Out = [string](Resolve-Path $Out)
$comps = @{}; foreach ($c in @(Call $asm 'GetComponents' @($true))) { $comps[[string](GetP $c 'Name2')] = GetP (GetP $c 'Transform2') 'ArrayData' }
function SetVis([string[]]$names, [bool]$show) { foreach ($n in $names) { Call $asm 'ClearSelection2' @($true) | Out-Null; [void](Call $ext 'SelectByID2' @("$n@$title", 'COMPONENT', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0)); if ($show) { Call $asm 'ShowComponent2' | Out-Null } else { Call $asm 'HideComponent2' | Out-Null } }; Call $asm 'ClearSelection2' @($true) | Out-Null }
function Snap([string]$view, [string]$file, [double]$rx = 0, [double]$ry = 0) { [void](Call $asm 'ShowNamedView2' @($view, -1)); if ($rx -or $ry) { [void](Call (GetP $asm 'ActiveView') 'RotateAboutCenter' @($rx, $ry)) }; [void](Call $asm 'ViewZoomtofit2'); [void](Call $asm 'GraphicsRedraw2'); Start-Sleep 1; "{0}: {1}" -f $file, (Call $asm 'SaveAs3' @([string](Join-Path $Out $file), 0, 1)) }
# left cover (+Y, unrotated) and its 3 keys alone, seen from inside the tub
$keep = @($comps.Keys | Where-Object { ($_ -like 'Pod_Cover_RD-*' -or $_ -like 'WedgeKey_RD-*') -and $comps[$_][0] -gt 0 })
$hide = @($comps.Keys | Where-Object { $keep -notcontains $_ }); SetVis $hide $false
Snap '*Isometric' 'RD_Cover_Keys.png' 0 ([math]::PI * 0.75)
SetVis $hide $true
[void](Call $asm 'ShowNamedView2' @('*Isometric', 7)); [void](Call $asm 'ViewZoomtofit2')
