param([string]$Dir, [string]$Out)
# Read-only audit of every SOLIDWORKS part/assembly feature tree in $Dir.
$ErrorActionPreference = 'Stop'
$BF = [Reflection.BindingFlags]
function Call($o, $m, [object[]]$a = @()) { [System.__ComObject].InvokeMember($m, $BF::InvokeMethod, $null, $o, $a) }
function GetP($o, $p) { [System.__ComObject].InvokeMember($p, $BF::GetProperty, $null, $o, $null) }
$sw = [Runtime.InteropServices.Marshal]::GetActiveObject('SldWorks.Application')
$sketchTypes = 'ProfileFeature', '3DProfileFeature'
$refTypes = 'RefPlane', 'RefAxis', 'RefPoint', 'CoordSys'
$skipTypes = 'CommentsFolder', 'FavoriteFolder', 'HistoryFolder', 'SelectionSetFolder', 'SensorFolder', 'DocsFolder', 'DetailCabinet',
    'SurfaceBodyFolder', 'SolidBodyFolder', 'EnvFolder', 'InkMarkupFolder', 'EqnFolder', 'MaterialFolder', 'OriginProfileFeature',
    'MateReferenceGroupFolder', 'Attribute', 'BlockFolder', 'LiveSectionFolder', 'MarkupCommentFolder', 'ProfileCenter', 'GridFeature', 'SketchSetFolder', 'DimXpertManagerFolder', 'NotesAreaFtrFolder', 'MbdViewFolder', '3DViewFolder', 'TableFolder', 'BodyFolder', 'BurstViewFolder'
$std = 'Front Plane', 'Top Plane', 'Right Plane', 'Origin'
$rep = New-Object System.Collections.Generic.List[string]
$files = Get-ChildItem $Dir -File | Where-Object { $_.Extension -in '.SLDPRT', '.SLDASM' -and $_.Name -notlike '~$*' } | Sort-Object { $_.Extension -eq '.SLDASM' }, Name
foreach ($f in $files) {
    $type = if ($f.Extension -eq '.SLDASM') { 2 } else { 1 }
    [void](Call $sw 'OpenDoc' @([string]$f.FullName, $type))
    $doc = Call $sw 'ActivateDoc' @($f.Name)
    $doc = GetP $sw 'ActiveDoc'; [void](Call $doc 'ForceRebuild3' @($false))
    $tree = @(); $issues = @()
    $ft = Call $doc 'FirstFeature'
    while ($ft) {
        $tn = [string](Call $ft 'GetTypeName2'); $nm = [string](GetP $ft 'Name')
        if ($tn -notin $skipTypes) {
            $kids = @(Call $ft 'GetChildren') | Where-Object { $_ }
            $sup = [bool](Call $ft 'IsSuppressed')
            $err = [int](Call $ft 'GetErrorCode')
            $subs = @(); $s = Call $ft 'GetFirstSubFeature'
            while ($s) { $subs += [string](GetP $s 'Name'); $s = Call $s 'GetNextSubFeature' }
            $line = "  $nm [$tn]"; if ($subs) { $line += " <- " + ($subs -join ', ') }
            if ($kids.Count) { $line += "  (used by " + (($kids | ForEach-Object { [string](GetP $_ 'Name') }) -join ', ') + ")" }
            if ($sup) { $line += '  SUPPRESSED'; $issues += "suppressed: $nm" }
            if ($err) { $line += "  ERROR $err"; $issues += "error $err : $nm" }
            if ($tn -in $sketchTypes -and -not $kids.Count) { $line += '  <== IDLE SKETCH'; $issues += "idle sketch: $nm" }
            if ($tn -in $sketchTypes -and [int](GetP $ft 'Visible') -eq 2) { $line += '  <== SKETCH SHOWN'; $issues += "visible sketch: $nm" }
            if ($tn -eq 'MateGroup') { $m = Call $ft 'GetFirstSubFeature'; $nm2 = 0; while ($m) { $nm2++; if ([int](Call $m 'GetErrorCode') -or [bool](Call $m 'IsSuppressed')) { $issues += "mate problem: $(GetP $m 'Name')" }; $m = Call $m 'GetNextSubFeature' }; $line += "  ($nm2 mates)" }
            if ($tn -in $refTypes -and $nm -notin $std -and -not $kids.Count) { $line += '  <== UNUSED REFERENCE'; $issues += "unused ref: $nm" }
            $tree += $line
        }
        $ft = Call $ft 'GetNextFeature'
    }
    $rep.Add("=== $($f.Name): " + $(if ($issues) { "$($issues.Count) ISSUE(S)" } else { 'clean' }))
    $issues | ForEach-Object { $rep.Add("  ! $_") }
    $rep.Add("  --- tree ---"); $tree | ForEach-Object { $rep.Add($_) }
    Call $sw 'CloseDoc' @($f.Name) | Out-Null
}
$rep | Set-Content -Path $Out -Encoding utf8
$rep | Where-Object { $_ -like '===*' -or $_ -like '  !*' }

