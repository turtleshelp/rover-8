# Tutorial video: export every component of 8WD_Redesign.SLDASM for Blender.
# Writes one STL per unique part (part coordinates) + scene.json (component -> part, transform, bbox, colour).
# Read-only for the CAD: parts are exported with SaveAs to STL (the SLDPRT is not changed) and closed without saving.
$ErrorActionPreference = 'Stop'
$BF = [Reflection.BindingFlags]
function Call($o, $m, [object[]]$a = @()) { [System.__ComObject].InvokeMember($m, $BF::InvokeMethod, $null, $o, $a) }
function GetP($o, $p) { [System.__ComObject].InvokeMember($p, $BF::GetProperty, $null, $o, $null) }
function SetP($o, $p, $v) { [void][System.__ComObject].InvokeMember($p, $BF::SetProperty, $null, $o, [object[]]@(, $v)) }

$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
$cad = Join-Path $root 'cad\SolidWorks'
$out = Join-Path $PSScriptRoot '..\build\meshes'; New-Item -ItemType Directory -Force $out | Out-Null; $out = [string](Resolve-Path $out)

try { $sw = [Runtime.InteropServices.Marshal]::GetActiveObject('SldWorks.Application') }
catch { Write-Host 'starting SOLIDWORKS...'; $sw = New-Object -ComObject SldWorks.Application; SetP $sw 'Visible' $true; Start-Sleep 20 }

# STL quality: fine, units mm (pref ids: 78 = STL quality? -> leave defaults, bbox check in Blender fixes scale)
[string]$asmPath = Join-Path $cad '8WD_Redesign.SLDASM'
[void](Call $sw 'OpenDoc' @($asmPath, 2)); [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM'))
$asm = GetP $sw 'ActiveDoc'
if (-not ([string](Call $asm 'GetPathName')).StartsWith($cad)) { throw 'SAFETY: not the Redesign assembly' }
try { [void](Call $asm 'ShowExploded2' @($false, 'Exploded View1')) } catch { Write-Host "ShowExploded2: $($_.Exception.InnerException.Message)" }
try { [void](Call $asm 'ViewCollapseAssembly') } catch { Write-Host "ViewCollapseAssembly: $($_.Exception.InnerException.Message)" }
[void](Call $asm 'EditRebuild3')
$cfg = Call $asm 'GetActiveConfiguration'
try { Write-Host ("exploded views: {0}" -f ((@(Call $cfg 'GetExplodedViewNames')) -join ', ')) } catch {}

$comps = @(); $parts = @{}
foreach ($c in @(Call $asm 'GetComponents' @($false))) {
    if (Call $c 'IsSuppressed') { continue }
    $path = [string](Call $c 'GetPathName')
    if (-not $path.ToUpper().EndsWith('.SLDPRT')) { continue }
    $t = [double[]](GetP (GetP $c 'Transform2') 'ArrayData')
    $col = $null; try { $col = [double[]](Call $c 'GetMaterialPropertyValues2' @(1, $null)) } catch {}
    $name = [System.IO.Path]::GetFileNameWithoutExtension($path)
    $comps += [ordered]@{ name = [string](GetP $c 'Name2'); part = $name; xf = $t; visible = [int](GetP $c 'Visible'); color = $col }
    $parts[$name] = $path
}
Write-Host ("components: {0}, unique parts: {1}" -f $comps.Count, $parts.Count)

$info = @{}
foreach ($name in $parts.Keys) {
    $p = $parts[$name]
    [void](Call $sw 'DocumentVisible' @($false, 1)); [void](Call $sw 'OpenDoc' @($p, 1)); [void](Call $sw 'DocumentVisible' @($true, 1))
    [void](Call $sw 'ActivateDoc' @([string]"$name.SLDPRT")); $d = GetP $sw 'ActiveDoc'
    $box = [double[]](Call $d 'GetPartBox' @($true))
    $mpv = $null; try { $mpv = [double[]](GetP $d 'MaterialPropertyValues') } catch {}
    # exact minimum corner from the B-rep (GetPartBox is a loose box): extreme point in -X, -Y, -Z over all bodies
    $mn = @(1e9, 1e9, 1e9)
    foreach ($bd in @(Call $d 'GetBodies2' @(0, $true))) {
        foreach ($k in 0, 1, 2) {
            $dir = @(0.0, 0.0, 0.0); $dir[$k] = -1.0
            $a = [object[]]@($dir[0], $dir[1], $dir[2], [double]0, [double]0, [double]0)
            $pm = New-Object Reflection.ParameterModifier 6; $pm[3] = $true; $pm[4] = $true; $pm[5] = $true
            [void][System.__ComObject].InvokeMember('GetExtremePoint', $BF::InvokeMethod, $null, $bd, $a, @($pm), $null, $null)
            if ($a[3 + $k] -lt $mn[$k]) { $mn[$k] = [double]$a[3 + $k] }
        }
    }
    $stl = Join-Path $out "$name.stl"
    $e = 'kept'; if (-not (Test-Path $stl)) { $e = Call $d 'SaveAs3' @([string]$stl, 0, 2) }   # 2 = swSaveAsOptions_Copy: export only, the part keeps its file
    Call $sw 'CloseDoc' @([string]"$name.SLDPRT") | Out-Null
    [void](Call $sw 'ActivateDoc' @([string]'8WD_Redesign.SLDASM'))
    $info[$name] = [ordered]@{ bbox_m = $box; min_m = $mn; color = $mpv; stl = "$name.stl" }
    Write-Host ("  {0,-28} status {1}  {2:N1} KB" -f $name, $e, ((Get-Item $stl).Length / 1KB))
}
[ordered]@{ components = $comps; parts = $info } | ConvertTo-Json -Depth 6 | Set-Content -Encoding utf8 (Join-Path $out 'scene.json')
Write-Host "wrote scene.json"
