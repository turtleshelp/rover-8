param([string]$Dir, [string[]]$Parts)
# Deletes sketches that no feature uses (no children) from the given parts; checks volume is unchanged.
$ErrorActionPreference = 'Stop'
$BF = [Reflection.BindingFlags]
function Call($o, $m, [object[]]$a = @()) { [System.__ComObject].InvokeMember($m, $BF::InvokeMethod, $null, $o, $a) }
function GetP($o, $p) { [System.__ComObject].InvokeMember($p, $BF::GetProperty, $null, $o, $null) }
$sw = [Runtime.InteropServices.Marshal]::GetActiveObject('SldWorks.Application')
function Vol($d) { [math]::Round((GetP (Call (GetP $d 'Extension') 'CreateMassProperty') 'Volume') * 1e9, 3) }
foreach ($p in $Parts) {
    [string]$path = Join-Path $Dir $p
    [void](Call $sw 'OpenDoc' @($path, 1)); [void](Call $sw 'ActivateDoc' @($p)); $doc = GetP $sw 'ActiveDoc'
    if ([string](Call $doc 'GetPathName') -ne $path) { throw "wrong document active for $p" }
    $v0 = Vol $doc
    $idle = @(); $ft = Call $doc 'FirstFeature'
    while ($ft) {
        if ([string](Call $ft 'GetTypeName2') -in 'ProfileFeature', '3DProfileFeature') {
            $kids = @(Call $ft 'GetChildren') | Where-Object { $_ }
            if (-not $kids.Count) { $idle += $ft }
        }
        $ft = Call $ft 'GetNextFeature'
    }
    $names = $idle | ForEach-Object { [string](GetP $_ 'Name') }
    Call $doc 'ClearSelection2' @($true) | Out-Null
    $n = 0; foreach ($f in $idle) { if (Call $f 'Select2' @($true, 0)) { $n++ } }
    if ($n -ne $idle.Count) { throw "$p : selected $n of $($idle.Count)" }
    [void](Call $doc 'EditDelete')
    [void](Call $doc 'ForceRebuild3' @($false))
    $v1 = Vol $doc
    $left = 0; $ft = Call $doc 'FirstFeature'
    while ($ft) { if ([string](Call $ft 'GetTypeName2') -in 'ProfileFeature', '3DProfileFeature' -and -not (@(Call $ft 'GetChildren') | Where-Object { $_ }).Count) { $left++ }; $ft = Call $ft 'GetNextFeature' }
    if ($v0 -ne $v1 -or $left) {
        Call $sw 'CloseDoc' @($p) | Out-Null   # discard: not saved
        throw "$p : volume $v0 -> $v1 mm3, idle left $left - NOT saved"
    }
    $ok = Call $doc 'Save2' @($true)
    Call $sw 'CloseDoc' @($p) | Out-Null
    "{0}: deleted {1} ({2}); volume {3} mm3 unchanged; save status {4}" -f $p, $idle.Count, ($names -join ','), $v1, $ok
}
