# Re-add components whose part file was rebuilt from scratch (new internal ID -> SOLIDWORKS suppresses them on open):
# remember each instance's transform, delete it, add the part again at the same transform and lock it to the plate.
param([string[]]$Parts = @('SG90_Servo', 'SG90_Horn', 'HC_SR04'))
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if ([string](Call $asm 'GetPathName') -ne $p) { throw 'SAFETY: not the Redesign assembly' }
$title = [string](Call $asm 'GetTitle'); $ext = GetP $asm 'Extension'
try { [void](Call $asm 'ShowExploded2' @($false, 'Exploded View1')) } catch {}
function Sel([string]$n, [bool]$app, [int]$mark = 0) { if (-not (Call $ext 'SelectByID2' @("$n@$title", 'COMPONENT', 0.0, 0.0, 0.0, $app, $mark, $NoCallout, 0))) { throw "cannot select $n" } }
$plate = @(Call $asm 'GetComponents' @($true) | ForEach-Object { [string](GetP $_ 'Name2') } | Where-Object { $_ -like 'Plate_RD-*' })[0]
$todo = @(); foreach ($c in @(Call $asm 'GetComponents' @($true))) { $n = [string](GetP $c 'Name2'); foreach ($pt in $Parts) { if ($n -like "$pt-*") { $todo += [pscustomobject]@{ N = $n; P = $pt; X = [double[]](GetP (GetP $c 'Transform2') 'ArrayData') } } } }
Call $asm 'ClearSelection2' @($true) | Out-Null; foreach ($t in $todo) { Sel $t.N $true }
Write-Output ("deleted {0}: {1}" -f ($todo.N -join ', '), (Call $ext 'DeleteSelection2' @([int]0)))
foreach ($t in $todo) {
    [void](Call $sw 'DocumentVisible' @($false, 1)); [void](Call $sw 'OpenDoc' @([string](Join-Path $script:ND "$($t.P).SLDPRT"), 1)); [void](Call $sw 'DocumentVisible' @($true, 1))
    [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM'))
    $c = Call $asm 'AddComponent5' @([string](Join-Path $script:ND "$($t.P).SLDPRT"), 0, '', $false, '', 0.0, 0.0, 0.0)
    SetP $c 'Transform2' (Call $mu 'CreateTransform' @(, $t.X))
    $n = [string](GetP $c 'Name2')
    Call $asm 'ClearSelection2' @($true) | Out-Null; Sel $n $false 1; Sel $plate $true 1
    $a15 = [object[]]@(16, 0, $false, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0, $false, $false, 0, [int]0); $pm = New-Object Reflection.ParameterModifier 15; $pm[14] = $true
    $ok = [bool][System.__ComObject].InvokeMember('AddMate5', $BF::InvokeMethod, $null, $asm, $a15, @($pm), $null, $null)
    Write-Output ("{0} -> {1} at ({2:N2}, {3:N2}, {4:N2}), lock to {5}: {6}" -f $t.N, $n, ($t.X[9] * 1000), ($t.X[10] * 1000), ($t.X[11] * 1000), $plate, $ok)
    Call $sw 'CloseDoc' @("$($t.P).SLDPRT") | Out-Null
}
Call $asm 'ClearSelection2' @($true) | Out-Null
Write-Output ("save: {0}" -f (Call $asm 'Save2' @($true)))
