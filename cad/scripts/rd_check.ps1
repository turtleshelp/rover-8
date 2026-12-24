# REDESIGN: rebuild the assembly (collapsed), report mate errors, unmated (floating) components and interferences.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if (-not ([string](Call $asm 'GetPathName')).StartsWith($script:ND)) { throw 'SAFETY: not the Redesign assembly' }
try { [void](Call $asm 'ShowExploded2' @($false, 'Exploded View1')) } catch {}
[void](Call $asm 'ForceRebuild3' @($false))
$mates = 0; $err = @(); $f = Call $asm 'FirstFeature'
while ($f) {
    if ([string](Call $f 'GetTypeName2') -eq 'MateGroup') {
        $s = Call $f 'GetFirstSubFeature'
        while ($s) { $mates++; $e = Call $s 'GetErrorCode'; if ($e -ne 0) { $err += ("{0} (code {1})" -f [string](Call $s 'Name'), $e) }; $s = Call $s 'GetNextSubFeature' }
    }
    $f = Call $f 'GetNextFeature'
}
Write-Output ("mates: {0}, with errors: {1} {2}" -f $mates, $err.Count, ($err -join '; '))
$free = @(); foreach ($c in @(Call $asm 'GetComponents' @($true))) { if (-not (Call $c 'IsFixed') -and -not @(Call $c 'GetMates').Count) { $free += [string](GetP $c 'Name2') } }
Write-Output ("components: {0}, without mates and not fixed: {1} {2}" -f (Call $asm 'GetComponentCount' @($false)), $free.Count, ($free -join ', '))
$idm = GetP $asm 'InterferenceDetectionManager'
SetP $idm 'TreatCoincidenceAsInterference' $false
$n = Call $idm 'GetInterferenceCount'; Write-Output "interferences: $n"
if ($n -gt 0) { foreach ($itf in (Call $idm 'GetInterferences')) { Write-Output ("  {0}  {1:N2} mm3" -f ((@((GetP $itf 'Components') | ForEach-Object { [string](GetP $_ 'Name2') })) -join ' <-> '), ((GetP $itf 'Volume') * 1e9)) } }
Call $idm 'Done' | Out-Null
Write-Output ("save: {0}" -f (Call $asm 'Save2' @($true)))
