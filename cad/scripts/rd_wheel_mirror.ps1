# Mirrored wheel for the LEFT side (+Y), so the tread arrows point forward on both sides. Copy of Wheel_OnePiece mirrored
# through its Top Plane (XY, contains the wheel axis = part X; the Front Plane is normal to the axis and would swap the
# inner and outer faces). Hub, hex socket, snap cap and outer face stay where they are; only the tread is reversed.
. (Join-Path $PSScriptRoot 'rd_common.ps1')
[void](Call $sw 'CloseAllDocuments' @($true))
[string]$src = Join-Path $script:ND 'Wheel_OnePiece.SLDPRT'; [string]$dst = Join-Path $script:ND 'Wheel_OnePiece_L.SLDPRT'
Copy-Item $src $dst -Force
Open-ND 'Wheel_OnePiece_L'
$b0 = @(Call $script:doc 'GetBodies2' @(0, $true))[0]; $bn = [string](GetP $b0 'Name'); $box0 = (Call $b0 'GetBodyBox' | % { [math]::Round($_ * 1000, 2) }) -join ', '
Call $script:doc 'ClearSelection2' @($true) | Out-Null
if (-not (Call $script:ext 'SelectByID2' @('Top Plane', 'PLANE', 0.0, 0.0, 0.0, $false, 2, $NoCallout, 0))) { throw 'no Top Plane' }
if (-not (Call $script:ext 'SelectByID2' @($bn, 'SOLIDBODY', 0.0, 0.0, 0.0, $true, 256, $NoCallout, 0))) { throw "cannot select body $bn" }
if (-not (Call (GetP $script:doc 'FeatureManager') 'InsertMirrorFeature2' @($true, $false, $false, $false, 0))) { throw 'mirror failed' }
Call $script:doc 'ClearSelection2' @($true) | Out-Null
if (-not (Call $script:ext 'SelectByID2' @($bn, 'SOLIDBODY', 0.0, 0.0, 0.0, $false, 0, $NoCallout, 0))) { throw "cannot select original body $bn" }
if (-not (Call (GetP $script:doc 'FeatureManager') 'InsertDeleteBody2' @($false))) { throw 'delete original body failed' }
$b = @(Call $script:doc 'GetBodies2' @(0, $true))
Write-Output ("left wheel: {0} body; box before {1}; after {2}" -f $b.Count, $box0, ((Call $b[0] 'GetBodyBox' | % { [math]::Round($_ * 1000, 2) }) -join ', '))
Save-ND 'Wheel_OnePiece_L'
