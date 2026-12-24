# How the video was made

**[Watch it on YouTube](https://youtu.be/iSHuT3RrFcs)**

The video is animated in Blender 5.2 with Python. The printed parts come from the SolidWorks assembly, the electronics are modelled in `scripts/components.py`.

| File | Contents |
|---|---|
| `narration_script.md` | the spoken text, chapter by chapter |
| `ROVER8_tutorial_1080p.srt` | subtitles |
| `scripts/sw_export.ps1`, `build_scene.py`, `components.py` | build the scene |
| `scripts/wiring.py` | all 26 wires as 3D cables |
| `scripts/animate_*.py` | one script per chapter |
| `scripts/tts.py`, `mix_audio.py`, `join_chapters.py`, `final_render.ps1` | voice, sound, joining and the final render |

The scripts are here for reference. The Blender scenes, meshes and audio they create are not included, because they are large.
