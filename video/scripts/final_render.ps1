# Final 1080p render of all chapters -> %USERPROFILE%\Videos\ROVER8_final
$bl = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"; $py = "python"
$v = Split-Path $PSScriptRoot
$R = "$env:USERPROFILE\Videos\ROVER8_final"; New-Item -ItemType Directory -Force "$R\mixed" | Out-Null
$ff = & $py -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
$map = [ordered]@{ intro = "rover8_intro"; design = "rover8_design"; printing = "rover8_printing"; assembly = "rover8_assembly"; wiring = "rover8_anim"; software = "rover8_software"; outro = "rover8_outro" }
foreach ($k in $map.Keys) {
  $t0 = Get-Date; New-Item -ItemType Directory -Force "$R\frames\$k" | Out-Null
  & $bl -b "$v\build\$($map[$k]).blend" -P "$v\scripts\final_frames.py" -o "$R\frames\$k\f_####" -a 2>&1 | Select-String 'Error|Traceback' | Select -Last 3
  & $ff -y -loglevel error -framerate 30 -i "$R\frames\$k\f_%04d.png" -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p "$R\${k}_silent.mp4"
  & $py "$v\scripts\mix_audio.py" "$R\${k}_silent.mp4" "$R\mixed\${k}_preview_voice.mp4" $k
  "$k done in $((Get-Date) - $t0)"
}
& $py "$v\scripts\join_chapters.py" "$R\mixed" "$R\ROVER8_tutorial_1080p.mp4" 17 slow
Copy-Item "$R\ROVER8_tutorial_1080p.mp4", "$R\ROVER8_tutorial_1080p.srt" "$v\" -Force
"ALL DONE"
