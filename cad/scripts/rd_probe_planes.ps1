# Read-only: list the large planar faces normal to one axis (position along the axis, area, face box), to find a
# PCB bottom or a switch flange in a downloaded model. Axis 0 = X, 1 = Y, 2 = Z.
param([Parameter(Mandatory)][string]$Path, [int]$Axis = 2, [double]$MinArea = 30)
. (Join-Path $PSScriptRoot 'rd_common.ps1')
Call $sw 'CloseAllDocuments' @($true) | Out-Null
[void](Call $sw 'DocumentVisible' @($false, 1)); $doc = Call $sw 'OpenDoc' @([string]$Path, 1); [void](Call $sw 'DocumentVisible' @($true, 1))
$r = @()
foreach ($b in @(Call $doc 'GetBodies2' @(0, $true))) { foreach ($f in @(Call $b 'GetFaces')) {
    $s = Call $f 'GetSurface'; if (-not (Call $s 'IsPlane')) { continue }
    $pp = @(GetP $s 'PlaneParams'); if ([math]::Abs($pp[$Axis]) -lt 0.99) { continue }
    $a = (GetP $f 'GetArea') * 1e6; if ($a -lt $MinArea) { continue }
    $bx = @(GetP $f 'GetBox') | ForEach-Object { $_ * 1000 }
    $r += [pscustomobject]@{ pos = [math]::Round($pp[3 + $Axis] * 1000, 2); n = [int]$pp[$Axis]; area = [math]::Round($a); box = ('{0:N1}..{1:N1} / {2:N1}..{3:N1} / {4:N1}..{5:N1}' -f $bx[0], $bx[3], $bx[1], $bx[4], $bx[2], $bx[5]) }
} }
$r | Sort-Object area -Descending | Select-Object -First 12 | Format-Table -AutoSize | Out-String -Width 200
Call $sw 'CloseAllDocuments' @($true) | Out-Null
