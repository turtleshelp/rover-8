# Replace the downloaded bought-part models in the assembly by our own block models (rd_own_blocks.ps1), all instances,
# keeping position and mates. Map: old part name -> new part name.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
$map = [ordered]@{ 'TT_Motor_Adafruit3777' = 'TT_Motor'; 'HC_SR04_FreeCAD' = 'HC_SR04'; 'SG90_Horn_1Arm_FreeCAD' = 'SG90_Horn'; 'SG90_FreeCAD' = 'SG90_Servo' }
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
Call $sw 'CloseAllDocuments' @($true) | Out-Null
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if ([string](Call $asm 'GetPathName') -ne $p) { throw 'SAFETY: not the Redesign assembly' }
$title = [string](Call $asm 'GetTitle'); $ext = GetP $asm 'Extension'
try { [void](Call $asm 'ShowExploded2' @($false, 'Exploded View1')) } catch {}
function Names { @(@(Call $asm 'GetComponents' @($true)) | ForEach-Object { [string](GetP $_ 'Name2') }) }
foreach ($old in $map.Keys) {
    $inst = @(Names | Where-Object { $_ -like "$old-*" })
    if (-not $inst.Count) { Write-Output "$old : no instances"; continue }
    Call $asm 'ClearSelection2' @($true) | Out-Null
    if (-not (Call $ext 'SelectByID2' @("$($inst[0])@$title", 'COMPONENT', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0))) { throw "cannot select $($inst[0])" }
    $ok = Call $asm 'ReplaceComponents2' @([string](Join-Path $script:ND "$($map[$old]).SLDPRT"), '', $true, 0, $true)
    Write-Output ("{0} ({1} instances) -> {2}: {3}" -f $old, $inst.Count, $map[$old], $ok)
}
Call $asm 'ForceRebuild3' @($false) | Out-Null
$left = @(Names | Where-Object { $_ -match 'Adafruit|FreeCAD' }); Write-Output "left with old names: $($left -join ', ')"
Write-Output ("save: {0}" -f (Call $asm 'Save2' @($true)))
