# REDESIGN: pictures of the exploded view (rd_explode.ps1) - front iso and rear iso (drawer side). The explode lines
# (kept in the assembly) are left out of the pictures unless -Lines is given. Points/origins are hidden only for the capture and the empty background is cropped off for the slides. Nothing is saved.
param([string]$Out = (Join-Path $PSScriptRoot '..\renders'), [int]$Margin = 40, [double]$Zoom = 0.5, [switch]$Lines)
. (Join-Path $PSScriptRoot 'rd_common.ps1')
Add-Type -AssemblyName System.Drawing
[string]$p = Join-Path $script:ND '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($p, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM')); $asm = GetP $sw 'ActiveDoc'
if (-not ([string](Call $asm 'GetPathName')).StartsWith($script:ND)) { throw 'SAFETY: not the Redesign assembly' }
$ext = GetP $asm 'Extension'; $Out = [string](Resolve-Path $Out)
$cfgName = [string](GetP (Call $asm 'GetActiveConfiguration') 'Name')
$view = @(Call $asm 'GetExplodedViewNames2' @($cfgName))[0]; if (-not $view) { throw 'no exploded view - run rd_explode.ps1 -Save first' }
# hide points, origins, planes, axes for the capture (document view toggles), restore afterwards
$tg = @{ EntityPoints = 2; Axes = 4; Planes = 5; Origins = 6; TempAxes = 7; RefPoints = 19; CoordSys = 13 }; $old = @{}
foreach ($k in $tg.Keys) { $old[$k] = Call $ext 'GetUserPreferenceToggle' @($tg[$k], 0); [void](Call $ext 'SetUserPreferenceToggle' @($tg[$k], 0, $false)) }
# SW draws each explode-line endpoint a second time, offset from the line: hide entity points (a SYSTEM option) for the capture
$oldPts = Call $sw 'GetUserPreferenceToggle' @(2); [void](Call $sw 'SetUserPreferenceToggle' @(2, $false))
[void](Call $asm 'ShowExploded2' @($true, [string]$view))
# explode-line sketches: hidden for the capture (no lines in the pictures), shown again afterwards. Zoom-to-fit only
# frames the COLLAPSED robot, so each view is fitted and then zoomed out by -Zoom; the crop removes the spare margin.
$lineSk = @(); if (-not $Lines) { for ($k = 1; $k -le 5; $k++) { $fs = Call $asm 'FeatureByName' @([string]"3DExplode$k"); if ($fs) { $lineSk += $fs } } }
function LinesVis([bool]$show) { foreach ($fs in $lineSk) { Call $asm 'ClearSelection2' @($true) | Out-Null; [void](Call $fs 'Select2' @($false, 0)); if ($show) { Call $asm 'UnblankSketch' | Out-Null } else { Call $asm 'BlankSketch' | Out-Null } }; Call $asm 'ClearSelection2' @($true) | Out-Null }

function Crop([string]$file) {   # crop to the model: pixels that are coloured or darker than the light-grey gradient
    $ms = New-Object IO.MemoryStream (, [IO.File]::ReadAllBytes($file)); $bmp = New-Object Drawing.Bitmap $ms; $w = $bmp.Width; $h = $bmp.Height   # from memory: no file lock
    $r = New-Object Drawing.Rectangle 0, 0, $w, $h
    $d = $bmp.LockBits($r, [Drawing.Imaging.ImageLockMode]::ReadOnly, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $buf = New-Object byte[] ($d.Stride * $h); [Runtime.InteropServices.Marshal]::Copy($d.Scan0, $buf, 0, $buf.Length); $bmp.UnlockBits($d)
    $x0 = $w; $y0 = $h; $x1 = 0; $y1 = 0
    for ($y = 0; $y -lt $h; $y += 2) { $o = $y * $d.Stride; for ($x = 0; $x -lt $w; $x += 2) {
        $i = $o + 3 * $x; $b = $buf[$i]; $g = $buf[$i + 1]; $rr = $buf[$i + 2]
        $mx = [math]::Max($rr, [math]::Max($g, $b)); $mn = [math]::Min($rr, [math]::Min($g, $b))
        if (($mx - $mn) -gt 18 -or $mx -lt 170) { if ($x -lt $x0) { $x0 = $x }; if ($x -gt $x1) { $x1 = $x }; if ($y -lt $y0) { $y0 = $y }; if ($y -gt $y1) { $y1 = $y } } } }
    $script:lastCrop = $(if ($x0 -le 2 -or $y0 -le 2 -or $x1 -ge $w - 3 -or $y1 -ge $h - 3) { 'full' } else { 'ok' })   # model touches the frame?
    $x0 = [math]::Max(0, $x0 - $Margin); $y0 = [math]::Max(0, $y0 - $Margin); $x1 = [math]::Min($w - 1, $x1 + $Margin); $y1 = [math]::Min($h - 1, $y1 + $Margin)
    $c = $bmp.Clone((New-Object Drawing.Rectangle $x0, $y0, ($x1 - $x0 + 1), ($y1 - $y0 + 1)), $bmp.PixelFormat)
    $bmp.Dispose(); $ms.Dispose(); Remove-Item $file -Force; $c.Save($file, [Drawing.Imaging.ImageFormat]::Png); "  cropped to {0} x {1}" -f $c.Width, $c.Height; $c.Dispose()
}
function Snap([string]$v, [string]$file, [double]$rx = 0, [double]$ry = 0, [double]$z = $Zoom) {
    [void](Call $asm 'ShowNamedView2' @($v, -1)); if ($rx -or $ry) { [void](Call (GetP $asm 'ActiveView') 'RotateAboutCenter' @($rx, $ry)) }
    [void](Call $asm 'ViewZoomtofit2'); $mv = GetP $asm 'ActiveView'; SetP $mv 'Scale2' ((GetP $mv 'Scale2') * $z)
    [void](Call $asm 'GraphicsRedraw2'); Start-Sleep 1
    $fp = [string](Join-Path $Out $file); "{0}: {1}" -f $file, (Call $asm 'SaveAs3' @($fp, 0, 1)); Crop $fp
    if ($script:lastCrop -eq 'full') { Write-Warning "$file touches the image edge - lower -Zoom" }
}
LinesVis $false
try {
    Snap '*Isometric' 'RD_Exploded_Iso.png'
    Snap '*Back' 'RD_Exploded_Rear.png' 0.45 0.55 ($Zoom * 0.8)   # rotated view sits off-centre: zoom out more
}
finally {
    LinesVis $true
    [void](Call $sw 'SetUserPreferenceToggle' @(2, [bool]$oldPts))
    foreach ($k in $tg.Keys) { [void](Call $ext 'SetUserPreferenceToggle' @($tg[$k], 0, [bool]$old[$k])) }
    [void](Call $asm 'ShowExploded2' @($false, [string]$view)); [void](Call $asm 'ShowNamedView2' @('*Isometric', 7)); [void](Call $asm 'ViewZoomtofit2')
}
