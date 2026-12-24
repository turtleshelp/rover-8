# Put the mirrored wheel (Wheel_OnePiece_L) on the 4 LEFT wheel positions (+Y), so the tread arrows point forward on
# both sides. Same transform as the wheel it replaces; locked to the wheel gear it sits on. Re-runnable.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if (-not ([string](Call $asm 'GetPathName')).StartsWith($script:ND)) { throw 'SAFETY: not the Redesign assembly' }
$title = [string](Call $asm 'GetTitle'); $ext = GetP $asm 'Extension'
function Sel([string]$n, [bool]$app, [int]$mark = 0) { if (-not (Call $ext 'SelectByID2' @("$n@$title", 'COMPONENT', 0.0, 0.0, 0.0, $app, $mark, $NoCallout, 0))) { throw "cannot select $n" } }
$t = @{}; foreach ($c in @(Call $asm 'GetComponents' @($true))) { $t[[string](GetP $c 'Name2')] = GetP (GetP $c 'Transform2') 'ArrayData' }
$left = @($t.Keys | Where-Object { ($_ -like 'Wheel_OnePiece-*' -or $_ -like 'Wheel_OnePiece_L-*') -and $t[$_][10] -gt 0 } | Sort-Object)
$gears = @($t.Keys | Where-Object { $_ -like 'Gear_Wheel_24T_m1.5-*' -and $t[$_][10] -gt 0 })
if ($left.Count -ne 4) { throw "expected 4 left wheels, found $($left.Count)" }
$keep = @{}; foreach ($n in $left) { $keep[$n] = $t[$n] }
Call $asm 'ClearSelection2' @($true) | Out-Null; foreach ($n in $left) { Sel $n $true }
Write-Output ("removed left wheels {0}: {1}" -f ($left -join ', '), (Call $ext 'DeleteSelection2' @([int]0)))
[string]$wp = Join-Path $script:ND 'Wheel_OnePiece_L.SLDPRT'
[void](Call $sw 'DocumentVisible' @($false, 1)); [void](Call $sw 'OpenDoc' @($wp, 1)); [void](Call $sw 'DocumentVisible' @($true, 1)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM'))
foreach ($n in $left) {
    $a = $keep[$n]
    $g = $gears | Sort-Object { [math]::Abs($t[$_][9] - $a[9]) } | Select-Object -First 1
    $c = Call $asm 'AddComponent5' @($wp, 0, '', $false, '', 0.0, 0.0, 0.0)
    SetP $c 'Transform2' (Call $mu 'CreateTransform' @(, [double[]]@($a[0..11] + @(1, 0, 0, 0))))
    [void](Call $asm 'ForceRebuild3' @($false)); $new = [string](GetP $c 'Name2')
    Call $asm 'ClearSelection2' @($true) | Out-Null; Sel $new $false 1; Sel $g $true 1
    $a15 = [object[]]@(16, 0, $false, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0, $false, $false, 0, [int]0); $pm = New-Object Reflection.ParameterModifier 15; $pm[14] = $true
    $ok = [bool][System.__ComObject].InvokeMember('AddMate5', $BF::InvokeMethod, $null, $asm, $a15, @($pm), $null, $null)
    Write-Output ("  {0} at X {1:N1} (was {2}) locked to {3}: {4}" -f $new, ($a[9] * 1000), $n, $g, $ok)
}
Call $sw 'CloseDoc' @('Wheel_OnePiece_L.SLDPRT') | Out-Null
Call $asm 'ClearSelection2' @($true) | Out-Null
Write-Output ("save: {0}" -f (Call $asm 'Save2' @($true)))
