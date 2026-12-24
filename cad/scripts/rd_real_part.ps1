# Replace a simplified purchased part by a realistic downloaded model (GrabCAD etc.).
# The downloaded model is opened, all its bodies are rotated/moved into the frame of the simplified part
# (one Move/Copy Body feature per step, so the order is unambiguous), and it is saved under the SAME name in
# cad\SolidWorks, so rd_assembly.ps1 places it with the unchanged transform. The simplified part is kept as
# _source\<Name>_simple.SLDPRT. Steps: @('rx', 90), @('rz', -90), @('t', dx, dy, dz) (mm, degrees).
param([Parameter(Mandatory)][string]$Src, [Parameter(Mandatory)][string]$Name, [Parameter(Mandatory)][object[]]$Steps)
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$dst = Join-Path $script:ND "$Name.SLDPRT"
[string]$bak = Join-Path $script:ND "_source\${Name}_simple.SLDPRT"
if (-not (Test-Path $bak)) { if (-not (Test-Path $dst)) { throw "no simplified part $dst" }; Copy-Item $dst $bak; Write-Output "kept simplified part as $bak" }
Call $sw 'CloseAllDocuments' @($true) | Out-Null
[void](Call $sw 'DocumentVisible' @($false, 1)); $doc = Call $sw 'OpenDoc' @([string]$Src, 1); [void](Call $sw 'DocumentVisible' @($true, 1))
if (-not $doc) { throw "cannot open $Src" }
[void](Call $sw 'ActivateDoc' @([string](Split-Path $Src -Leaf)))
$ext = GetP $doc 'Extension'; $fm = GetP $doc 'FeatureManager'
function SelAll {
    Call $doc 'ClearSelection2' @($true) | Out-Null
    $sm = GetP $doc 'SelectionManager'; $sd = Call $sm 'CreateSelectData'; SetP $sd 'Mark' 1
    $n = 0; foreach ($b in @(Call $doc 'GetBodies2' @(0, $true))) { if (Call $b 'Select2' @($true, $sd)) { $n++ } }; return $n
}
foreach ($s in $Steps) {
    $n = SelAll
    $r = @(0.0, 0.0, 0.0); $t = @(0.0, 0.0, 0.0)
    # measured on 4 Dec 2026: the 1st angle argument turns about Z and the 3rd about X (right-hand rule, positive)
    switch ($s[0]) { 'rx' { $r[2] = $s[1] * [math]::PI / 180 } 'ry' { $r[1] = $s[1] * [math]::PI / 180 } 'rz' { $r[0] = $s[1] * [math]::PI / 180 } 't' { $t = @(($s[1] / 1000), ($s[2] / 1000), ($s[3] / 1000)) } }
    $f = Call $fm 'InsertMoveCopyBody2' @($t[0], $t[1], $t[2], 0.0, 0.0, 0.0, 0.0, $r[0], $r[1], $r[2], $false, 1)
    Write-Output ("step {0}: {1} bodies, feature {2}" -f ($s -join ' '), $n, $(if ($f) { 'ok' } else { 'FAILED' }))
    if (-not $f) { throw 'move/copy body failed' }
}
Call $doc 'ForceRebuild3' @($false) | Out-Null
$e = Call $doc 'SaveAs3' @($dst, 0, 1)
Write-Output ("saved {0} (status {1})" -f $dst, $e)
Call $sw 'CloseAllDocuments' @($true) | Out-Null
