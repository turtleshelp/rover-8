# Import a downloaded STEP and save it as one multi-body SLDPRT next to it (assemblies are saved as a part with all
# components), so rd_probe.ps1 / rd_real_part.ps1 can work on it. Nothing in cad\SolidWorks is touched.
param([Parameter(Mandatory)][string]$Step)
. (Join-Path $PSScriptRoot 'rd_common.ps1')
if ($Step.StartsWith($script:ND)) { throw 'SAFETY: convert copies outside cad\SolidWorks only' }
[string]$out = [IO.Path]::ChangeExtension($Step, '.SLDPRT')
Call $sw 'CloseAllDocuments' @($true) | Out-Null
[void](Call $sw 'LoadFile2' @([string]$Step, '')); $doc = GetP $sw 'ActiveDoc'
if (-not $doc) { throw "STEP import failed: $Step" }
$type = Call $doc 'GetType'   # 1 part, 2 assembly
if ($type -eq 2) { [void](Call $sw 'SetUserPreferenceIntegerValue' @(236, 2)) }   # save assembly as part: all components
$e = Call $doc 'SaveAs3' @($out, 0, 1)
Write-Output ("{0}: type {1}, saved {2} (status {3})" -f (Split-Path $Step -Leaf), $type, (Split-Path $out -Leaf), $e)
Call $sw 'CloseAllDocuments' @($true) | Out-Null
