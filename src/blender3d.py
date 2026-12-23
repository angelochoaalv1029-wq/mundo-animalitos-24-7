"""Pipeline de animación 3D con Blender, FFmpeg y voces TTS gratuitas."""
import asyncio
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
import edge_tts

VOICE_BY_ROLE = {
    "protagonista": "es-MX-DaliaNeural",
    "amigo": "es-MX-JorgeNeural",
    "narrador": "es-MX-DaliaNeural",
}

def _run(command):
    return subprocess.run(command, check=True, capture_output=True, text=True)

def _duration(path):
    p = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
              "-of", "default=noprint_wrappers=1:nokey=1", str(path)])
    return max(3.0, float(p.stdout.strip()))

async def _voice(text, voice, path):
    await edge_tts.Communicate(text, voice, rate="+2%").save(str(path))

def make_3d_video(title, protagonist, scenes, output, vertical):
    blender = shutil.which("blender")
    if not blender:
        raise RuntimeError("Blender no está instalado; no se generó el video 3D.")
    root = Path(__file__).resolve().parent
    script = root / "blender_scene.py"
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        clips = []
        for i, scene in enumerate(scenes):
            audio = tmp / f"audio_{i:02d}.mp3"
            voice = VOICE_BY_ROLE.get(scene.get("role", "protagonista"), VOICE_BY_ROLE["protagonista"])
            asyncio.run(_voice(scene["line"], voice, audio))
            duration = _duration(audio)
            frames = max(36, int(duration * 12))
            cfg = {
                "outdir": str(tmp), "frames": frames, "vertical": vertical,
                "animal": scene.get("animal", protagonist),
                "place": scene.get("place", "bosque"),
                "companion": scene.get("companion", "pajaro"),
            }
            config = tmp / f"scene_{i:02d}.json"
            config.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            result = subprocess.run(
                [blender, "-b", "--python", str(script), "--", str(config)],
                capture_output=True, text=True
            )
            if result.returncode:
                raise RuntimeError("Blender no pudo renderizar la escena: " + result.stdout[-3000:] + result.stderr[-3000:])
            frames_found = sorted(tmp.glob("frame_*.png"))
            if not frames_found:
                generated = [p.name for p in tmp.iterdir()]
                raise RuntimeError("Blender no generó fotogramas PNG. Salida: " +
                                   result.stdout[-2500:] + result.stderr[-2500:] +
                                   " | Archivos: " + str(generated))
            silent = tmp / f"silent_{i:02d}.mp4"
            _run(["ffmpeg", "-y", "-framerate", "12", "-start_number", "1",
                  "-i", str(tmp / "frame_%04d.png"), "-c:v", "libx264",
                  "-preset", "veryfast", "-pix_fmt", "yuv420p", str(silent)])
            for frame in frames_found:
                frame.unlink(missing_ok=True)
            _run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                  "-show_entries", "stream=codec_name,width,height", "-of", "json", str(silent)])
            clip = tmp / f"clip_{i:02d}.mp4"
            _run(["ffmpeg", "-y", "-i", str(silent), "-i", str(audio),
                  "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264",
                  "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
                  "-shortest", "-movflags", "+faststart", str(clip)])
            clips.append(clip)
            silent.unlink(missing_ok=True)
        listing = tmp / "concat.txt"
        listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
        _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
              "-c", "copy", "-movflags", "+faststart", str(output)])
    if not output.exists() or output.stat().st_size < 100_000:
        raise RuntimeError("El MP4 final no existe o está vacío.")
    _run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
          "-of", "default=noprint_wrappers=1:nokey=1", str(output)])
    return output
