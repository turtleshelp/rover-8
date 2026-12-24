# Read-only probe of a part: overall box and the mounting holes (cylindrical faces, diameter MinD..MaxD mm).
# Used to compare a downloaded model with the simplified part it replaces. Opens read-only, saves nothing.
param([Parameter(Mandatory)][string]$Path, [double]$MinD = 2.6, [double]$MaxD = 3.6)
. (Join-Path $PSScriptRoot 'rd_common.ps1')
Call $sw 'CloseAllDocuments' @($true) | Out-Null
[void](Call $sw 'DocumentVisible' @($false, 1))
$doc = Call $sw 'OpenDoc' @([string]$Path, 1)
[void](Call $sw 'DocumentVisible' @($true, 1))
if (-not $doc) { throw "cannot open $Path" }
$bodies = @(Call $doc 'GetBodies2' @(0, $true))
$bx = @(1e9, 1e9, 1e9, -1e9, -1e9, -1e9)
$holes = @()
foreach ($b in $bodies) {
    $q = @(Call $b 'GetBodyBox'); for ($i = 0; $i -lt 3; $i++) { $bx[$i] = [math]::Min($bx[$i], $q[$i]); $bx[$i + 3] = [math]::Max($bx[$i + 3], $q[$i + 3]) }
    foreach ($f in @(Call $b 'GetFaces')) {
        $s = Call $f 'GetSurface'
        if (Call $s 'IsCylinder') {
            $c = @(GetP $s 'CylinderParams'); $d = $c[6] * 2000
            if ($d -ge $MinD -and $d -le $MaxD) { $holes += ('{0,8:N2} {1,8:N2} {2,8:N2}  axis {3:N0},{4:N0},{5:N0}  D {6:N2}' -f ($c[0] * 1000), ($c[1] * 1000), ($c[2] * 1000), $c[3], $c[4], $c[5], $d) }
        }
    }
}
Write-Output ("{0}: {1} bodies" -f (Split-Path $Path -Leaf), $bodies.Count)
Write-Output ("box mm: X {0:N2}..{1:N2}  Y {2:N2}..{3:N2}  Z {4:N2}..{5:N2}" -f ($bx[0] * 1000), ($bx[3] * 1000), ($bx[1] * 1000), ($bx[4] * 1000), ($bx[2] * 1000), ($bx[5] * 1000))
$holes | Sort-Object -Unique | ForEach-Object { Write-Output "  hole $_" }
Call $sw 'CloseAllDocuments' @($true) | Out-Null
