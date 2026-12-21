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

def _duration(path):
    p=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],check=True,capture_output=True,text=True)
    return max(3.0,float(p.stdout.strip()))

async def _voice(text, voice, path):
    await edge_tts.Communicate(text,voice,rate="+2%").save(str(path))

def make_3d_video(title, protagonist, scenes, output, vertical):
    blender=shutil.which("blender")
    if not blender:
        raise RuntimeError("Blender no está instalado; no se generó el video 3D.")
    root=Path(__file__).resolve().parent
    script=root/"blender_scene.py"
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td); clips=[]
        for i,scene in enumerate(scenes):
            audio=tmp/f"audio_{i:02d}.mp3"
            voice=VOICE_BY_ROLE.get(scene.get("role","protagonista"),VOICE_BY_ROLE["protagonista"])
            asyncio.run(_voice(scene["line"],voice,audio))
            duration=_duration(audio)
            frames=max(36,int(duration*12))
            cfg={
                "outdir":str(tmp),"frames":frames,"vertical":vertical,
                "animal":scene.get("animal",protagonist),
                "place":scene.get("place","bosque"),
                "companion":scene.get("companion","pajaro"),
            }
            config=tmp/f"scene_{i:02d}.json"
            config.write_text(json.dumps(cfg,ensure_ascii=False),encoding="utf-8")
            subprocess.run([blender,"-b","--python",str(script),"--",str(config)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
            silent=tmp/"scene.mp4"
            clip=tmp/f"clip_{i:02d}.mp4"
            subprocess.run(["ffmpeg","-y","-i",str(silent),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-shortest","-movflags","+faststart",str(clip)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            clips.append(clip)
            silent.unlink(missing_ok=True)
        listing=tmp/"concat.txt"
        listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips),encoding="utf-8")
        subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(output)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
