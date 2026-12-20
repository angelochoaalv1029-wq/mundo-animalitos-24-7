import asyncio
import subprocess
import tempfile
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

VOICE_BY_ROLE = {
    "protagonista": "es-MX-DaliaNeural",
    "amigo": "es-MX-JorgeNeural",
    "narrador": "es-MX-DaliaNeural",
}

def _font(size, bold=False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

async def _say(text, voice, path):
    await edge_tts.Communicate(text, voice, rate="+2%").save(str(path))

def _duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True
    )
    return max(2.2, float(result.stdout.strip()))

def _animal(draw, kind, x, y, scale, talking=False):
    colors = {"conejo":"#E8DCCB","tortuga":"#72B879","zorro":"#E98B45","mariposa":"#D98BCB","leon":"#D9A441","oso":"#987052","ardilla":"#B87543","pajaro":"#68BDE0"}
    fur = colors.get(kind, "#E8DCCB")
    r = int(76*scale)
    if kind == "conejo":
        draw.ellipse((x-r*.65,y-r*2.1,x-r*.12,y-r*.25),fill=fur,outline="#543D36",width=3)
        draw.ellipse((x+r*.12,y-r*2.1,x+r*.65,y-r*.25),fill=fur,outline="#543D36",width=3)
    elif kind in ("oso","leon","zorro","ardilla"):
        draw.ellipse((x-r*1.45,y-r*1.25,x-r*.65,y-r*.45),fill=fur,outline="#543D36",width=3)
        draw.ellipse((x+r*.65,y-r*1.25,x+r*1.45,y-r*.45),fill=fur,outline="#543D36",width=3)
    draw.ellipse((x-r,y-r,x+r,y+r),fill=fur,outline="#543D36",width=4)
    if kind == "tortuga":
        draw.ellipse((x-r*1.18,y-r*.7,x+r*1.18,y+r*.9),outline="#376C49",width=10)
    if kind == "mariposa":
        draw.ellipse((x-r*2.0,y-r*.8,x-r*.35,y+r*.8),fill="#E8A6D8",outline="#704B78",width=3)
        draw.ellipse((x+r*.35,y-r*.8,x+r*2.0,y+r*.8),fill="#E8A6D8",outline="#704B78",width=3)
    for ex in (x-r*.34,x+r*.34):
        draw.ellipse((ex-7*scale,y-r*.15-7*scale,ex+7*scale,y-r*.15+7*scale),fill="#201D1D")
    if talking:
        draw.ellipse((x-r*.18,y+r*.2,x+r*.18,y+r*.57),fill="#6E3030")
    else:
        draw.arc((x-r*.25,y+r*.12,x+r*.25,y+r*.52),0,180,fill="#543D36",width=4)

def _frame(path, title, scene, protagonist, frame_no, frame_count, width, height):
    im = Image.new("RGB",(width,height),"#BCE8F5")
    d = ImageDraw.Draw(im)
    # Fondo cambia según el lugar de cada escena.
    place = scene.get("place","bosque")
    sky = {"bosque":"#BCE8F5","rio":"#A8DFF0","pradera":"#D7F0B2","cueva":"#AAB6D0","noche":"#29395D","jardin":"#D7EFC0"}.get(place,"#BCE8F5")
    im = Image.new("RGB",(width,height),sky); d=ImageDraw.Draw(im)
    ground = "#75B979" if place != "noche" else "#344C4B"
    d.rectangle((0,int(height*.72),width,height),fill=ground)
    # Árboles y detalles para dar profundidad.
    for tx in (int(width*.08),int(width*.88)):
        d.rectangle((tx-int(width*.012),int(height*.38),tx+int(width*.012),int(height*.76)),fill="#8A5A3B")
        d.ellipse((tx-int(width*.09),int(height*.22),tx+int(width*.09),int(height*.52)),fill="#4F9B65")
    d.ellipse((int(width*.78),int(height*.07),int(width*.9),int(height*.19)),fill="#FFE58B")
    progress = frame_no / max(1,frame_count-1)
    bob = int(10 * __import__("math").sin(progress*6.283))
    cx = int(width*(.35 + .3*progress))
    cy = int(height*.57)+bob
    scale = 1.0 if width < height else .82
    _animal(d, protagonist, cx, cy, scale, talking=(frame_no % 5 in (1,2,3)))
    companion = scene.get("companion")
    if companion:
        _animal(d, companion, int(width*.76), int(height*.61)-bob//2, scale*.72, talking=False)
    # Cartela de diálogo con el personaje que habla.
    margin=int(width*.055); top=int(height*.055)
    d.rounded_rectangle((margin,top,width-margin,top+int(height*.22)),radius=28,fill="#FFFFFF",outline="#4A7890",width=4)
    speaker = scene.get("speaker","")
    line = scene.get("line","")
    f1=_font(max(22,int(width*.027)),True)
    f2=_font(max(24,int(width*.031)),False)
    d.text((margin+24,top+16),speaker,font=f1,fill="#28566B")
    words=line.split(); lines=[]; cur=""
    maxw=width-2*margin-50
    for word in words:
        test=(cur+" "+word).strip()
        if d.textbbox((0,0),test,font=f2)[2] <= maxw: cur=test
        else:
            if cur: lines.append(cur)
            cur=word
    if cur: lines.append(cur)
    yy=top+int(height*.085)
    for ln in lines[:2]:
        d.text((margin+24,yy),ln,font=f2,fill="#263238"); yy+=int(height*.055)
    # Subtítulo inferior y nombre del canal.
    d.rounded_rectangle((margin,int(height*.87),width-margin,int(height*.96)),radius=18,fill="#FFFFFF")
    d.text((margin+18,int(height*.89)),title[:55],font=_font(max(18,int(width*.022)),True),fill="#28566B")
    im.save(path)

def make_animated_video(title, protagonist, scenes, output, vertical):
    width,height=(720,1280) if vertical else (1280,720)
    fps=12
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td); clips=[]
        for i,scene in enumerate(scenes):
            audio=tmp/f"line_{i:02d}.mp3"
            voice=VOICE_BY_ROLE.get(scene.get("role","protagonista"),VOICE_BY_ROLE["protagonista"])
            asyncio.run(_say(scene["line"],voice,audio))
            duration=_duration(audio)
            count=max(24,int(duration*fps))
            frames=tmp/f"scene_{i:02d}"; frames.mkdir()
            for n in range(count):
                _frame(frames/f"{n:05d}.jpg",title,scene,scene.get("animal",protagonist),n,count,width,height)
            silent=tmp/f"silent_{i:02d}.mp4"
            subprocess.run(["ffmpeg","-y","-framerate",str(fps),"-i",str(frames/"%05d.jpg"),"-c:v","libx264","-pix_fmt","yuv420p",str(silent)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            clip=tmp/f"clip_{i:02d}.mp4"
            subprocess.run(["ffmpeg","-y","-i",str(silent),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-shortest","-movflags","+faststart",str(clip)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            clips.append(clip)
        listing=tmp/"concat.txt"
        listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips),encoding="utf-8")
        subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(output)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
