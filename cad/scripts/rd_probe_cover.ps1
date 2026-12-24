# Lists the faces of the cover working copy (cylinders by diameter/axis, planes by position) for the topology setup.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[string]$p = 'C:\CPPS_Topology\Pod_Cover_RD_Topology.SLDPRT'
Call $sw 'CloseAllDocuments' @($true) | Out-Null
$doc = Call $sw 'OpenDoc' @($p, 1)
$body = @(Call $doc 'GetBodies2' @(0, $true))[0]
$rows = foreach ($f in @(Call $body 'GetFaces')) {
    $s = Call $f 'GetSurface'; $bx = @(Call $f 'GetBox') | ForEach-Object { $_ * 1000 }
    $t = 'other'; $d = ''; $ax = ''
    if (Call $s 'IsCylinder') { $q = @(GetP $s 'CylinderParams'); $t = 'cyl'; $d = [math]::Round($q[6] * 2000, 2); $ax = if ([math]::Abs($q[4]) -gt 0.9) { 'Y' } elseif ([math]::Abs($q[5]) -gt 0.9) { 'Z' } else { 'X' } }
    elseif (Call $s 'IsPlane') { $t = 'plane'; $q = @(GetP $s 'PlaneParams'); $ax = if ([math]::Abs($q[1]) -gt 0.9) { 'Y' } elseif ([math]::Abs($q[2]) -gt 0.9) { 'Z' } elseif ([math]::Abs($q[0]) -gt 0.9) { 'X' } else { '?' } }
    [pscustomobject]@{ T = $t; D = $d; Ax = $ax; A = [math]::Round((Call $f 'GetArea') * 1e6, 1); X0 = [math]::Round($bx[0], 1); X1 = [math]::Round($bx[3], 1); Y0 = [math]::Round($bx[1], 1); Y1 = [math]::Round($bx[4], 1); Z0 = [math]::Round($bx[2], 1); Z1 = [math]::Round($bx[5], 1) }
}
"faces: $(@($rows).Count)"
$rows | Where-Object T -eq 'cyl' | Sort-Object D, X0 | Format-Table -AutoSize | Out-String -Width 200
$rows | Where-Object { $_.T -ne 'cyl' } | Sort-Object A -Descending | Select-Object -First 40 | Format-Table -AutoSize | Out-String -Width 200
