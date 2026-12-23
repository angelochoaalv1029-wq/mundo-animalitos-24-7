import asyncio
import os
import random
import subprocess
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import edge_tts
from PIL import Image, ImageDraw, ImageFont
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from blender3d import make_3d_video

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
TZ = ZoneInfo(os.getenv("TIME_ZONE", "America/Chihuahua"))
VOICE = "es-MX-DaliaNeural"
SLOTS = [(10, 0), (13, 0), (16, 0), (18, 0)]
ANIMALS = [
    ("Tito el conejo", "conejo", "La paciencia también es una forma de valentía."),
    ("Luna la tortuga", "tortuga", "Cada quien tiene su propio ritmo y eso está bien."),
    ("Milo el zorrito", "zorro", "Compartir hace más bonita cualquier aventura."),
    ("Nina la mariposa", "mariposa", "Los cambios pequeños pueden traer cosas maravillosas."),
    ("Paco el león", "leon", "Ser valiente también significa pedir ayuda."),
    ("Coco el osito", "oso", "La amistad se demuestra con cariño y respeto."),
]

def make_scripts():
    day = datetime.now(TZ).timetuple().tm_yday
    chosen = [ANIMALS[(day + i) % len(ANIMALS)] for i in range(4)]
    shorts = []
    for name, animal, lesson in chosen[:3]:
        scenes = [
            {"place":"bosque","speaker":name,"role":"protagonista","animal":animal,"companion":"pajaro","line":"¡Hola! ¿Qué haces aquí, amiguito?"},
            {"place":"rio","speaker":"Pajarito","role":"amigo","animal":"pajaro","companion":animal,"line":"No encuentro el camino de regreso a mi nido. ¿Me ayudas?"},
            {"place":"bosque","speaker":name,"role":"protagonista","animal":animal,"companion":"pajaro","line":"¡Claro! Vamos juntos, y recuerda: " + lesson},
        ]
        shorts.append((f"{name}: una gran lección", scenes, animal))
    name, animal, lesson = chosen[3]
    long_scenes = [
        {"place":"bosque","speaker":"Narrador","role":"narrador","animal":animal,"line":f"En un bosque lleno de colores vivía {name}. Hoy quería preparar una fiesta para todos sus amigos."},
        {"place":"pradera","speaker":name,"role":"protagonista","animal":animal,"companion":"ardilla","line":"¡Hola, ardillita! ¿Quieres ayudarme a recoger frutas para la fiesta?"},
        {"place":"pradera","speaker":"Ardillita","role":"amigo","animal":"ardilla","companion":animal,"line":"¡Sí! Pero estas nueces pesan mucho. ¿Me echas una patita?"},
        {"place":"rio","speaker":name,"role":"protagonista","animal":animal,"companion":"tortuga","line":"¡Por supuesto! Y tú, tortuguita, ¿qué idea tienes para decorar?"},
        {"place":"rio","speaker":"Tortuguita","role":"amigo","animal":"tortuga","companion":animal,"line":"Podemos usar flores y hojas. ¡Así todos participamos!"},
        {"place":"noche","speaker":name,"role":"protagonista","animal":animal,"companion":"ardilla","line":"¡Lo logramos! Aunque llovió, trabajando juntos hicimos una fiesta preciosa."},
        {"place":"jardin","speaker":"Narrador","role":"narrador","animal":animal,"line":f"Y aprendieron que {lesson} Gracias por acompañarnos. ¿Qué harías tú para ayudar a un amigo?"},
    ]
    return shorts, (f"La gran aventura de {name}", long_scenes, animal)

def get_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def draw_animal(draw, animal, cx, cy, scale=1):
    # Personajes originales hechos con formas simples, sin imágenes protegidas.
    r = int(95 * scale)
    fur = {"conejo":"#E7D9C9","tortuga":"#72B879","zorro":"#E98B45",
           "mariposa":"#D98BCB","leon":"#D9A441","oso":"#8B654D"}.get(animal, "#E7D9C9")
    draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill=fur, outline="#543D36", width=max(2,int(5*scale)))
    if animal == "conejo":
        draw.ellipse((cx-r+15,cy-r-105*scale,cx-15,cy-r+35*scale),fill=fur,outline="#543D36",width=4)
        draw.ellipse((cx+15,cy-r-105*scale,cx+r-15,cy-r+35*scale),fill=fur,outline="#543D36",width=4)
    elif animal == "oso" or animal == "leon":
        draw.ellipse((cx-r-35*scale,cy-r-35*scale,cx-r+35*scale,cy-r+35*scale),fill=fur,outline="#543D36",width=4)
        draw.ellipse((cx+r-35*scale,cy-r-35*scale,cx+r+35*scale,cy-r+35*scale),fill=fur,outline="#543D36",width=4)
    elif animal == "tortuga":
        draw.arc((cx-r-35*scale,cy-r-35*scale,cx+r+35*scale,cy+r+35*scale),0,360,fill="#376C49",width=9)
    elif animal == "mariposa":
        draw.ellipse((cx-r-90*scale,cy-r,cx+5,cy+25*scale),fill="#E8A6D8")
        draw.ellipse((cx-5,cy-r,cx+r+90*scale,cy+25*scale),fill="#E8A6D8")
    # ojos y sonrisa
    eye = max(4,int(8*scale))
    draw.ellipse((cx-42*scale,cy-15*scale,cx-42*scale+eye*2,cy-15*scale+eye*2),fill="#292323")
    draw.ellipse((cx+25*scale,cy-15*scale,cx+25*scale+eye*2,cy-15*scale+eye*2),fill="#292323")
    draw.arc((cx-30*scale,cy+5*scale,cx+30*scale,cy+55*scale),0,180,fill="#543D36",width=max(2,int(5*scale)))

def wrap_text(draw, text, font, max_width):
    words, lines, line = text.split(), [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0,0), test, font=font)[2] <= max_width:
            line = test
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    return lines

def make_card(title, animal, vertical, path):
    w,h = (1080,1920) if vertical else (1920,1080)
    img = Image.new("RGB",(w,h),"#BFE8F2")
    d = ImageDraw.Draw(img)
    d.rectangle((0,int(h*.68),w,h),fill="#A6D89B")
    # sol, nubes y colinas
    d.ellipse((int(w*.77),int(h*.08),int(w*.91),int(h*.22)),fill="#FFE28A")
    d.ellipse((int(w*.05),int(h*.55),int(w*.62),int(h*.9)),fill="#8DCB8A")
    d.ellipse((int(w*.43),int(h*.61),int(w*1.02),int(h*.96)),fill="#79BD83")
    cx,cy = w//2, int(h*(.43 if vertical else .42))
    draw_animal(d,animal,cx,cy,1.35 if vertical else 1.0)
    title_font = get_font(64 if vertical else 58,True)
    small_font = get_font(42 if vertical else 36,True)
    lines = wrap_text(d,title,title_font,int(w*.82))
    y = int(h*.76)
    for line in lines[:3]:
        box=d.textbbox((0,0),line,font=title_font)
        x=(w-(box[2]-box[0]))//2
        d.text((x+3,y+3),line,font=title_font,fill="#31505A",stroke_width=3,stroke_fill="#31505A")
        d.text((x,y),line,font=title_font,fill="#FFFFFF",stroke_width=1,stroke_fill="#FFFFFF")
        y += 82 if vertical else 70
    brand="LA JUNGLA DE LOS PEQUES"
    bb=d.textbbox((0,0),brand,font=small_font)
    d.text(((w-(bb[2]-bb[0]))//2,int(h*.93)),brand,font=small_font,fill="#28566B")
    img.save(path,quality=92)

async def make_audio(text, path):
    communicate = edge_tts.Communicate(text, VOICE, rate="+3%")
    await communicate.save(str(path))

def render_video(image, audio, output, vertical):
    size = "1080:1920" if vertical else "1920:1080"
    cmd = [
        "ffmpeg","-y","-loop","1","-i",str(image),"-i",str(audio),
        "-c:v","libx264","-tune","stillimage","-vf",
        f"scale={size}:force_original_aspect_ratio=decrease,pad={size}:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
        "-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(output)
    ]
    subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def youtube_client():
    required = ["YOUTUBE_CLIENT_ID","YOUTUBE_CLIENT_SECRET","YOUTUBE_REFRESH_TOKEN"]
    missing = [k for k in required if not os.getenv(k)]
    if missing:
        raise RuntimeError("Faltan secretos de GitHub Actions: " + ", ".join(missing))
    creds = Credentials(
        None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    return build("youtube","v3",credentials=creds)

def upload_video(youtube, path, title, description, publish_at):
    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": ["La Jungla de los Peques","cuentos infantiles","animales","aprende jugando","contenido para niños"],
            "categoryId": "15",
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": publish_at.isoformat().replace("+00:00","Z"),
            "selfDeclaredMadeForKids": True,
        },
    }
    media = MediaFileUpload(str(path),mimetype="video/mp4",resumable=True)
    result = youtube.videos().insert(part="snippet,status",body=body,media_body=media).execute()
    print(f"Programado: {title} | videoId={result.get('id')}")

def main():
    OUT.mkdir(exist_ok=True)
    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
    shorts, long_video = make_scripts()
    if dry_run:
        # La prueba de render no depende de la hora ni de los horarios de publicación.
        title, scenes, animal = shorts[0]
        print("MODO PRUEBA: se renderizará un Short sin conectarse ni publicar en YouTube.")
        video = OUT / "prueba.mp4"
        make_3d_video(title + " #Shorts", animal, scenes, video, True)
        print(f"PRUEBA CORRECTA: {video} | {video.stat().st_size} bytes | {title}")
        return

    now = datetime.now(TZ)
    slots = [now.replace(hour=h,minute=m,second=0,microsecond=0) for h,m in SLOTS]
    slots = [t for t in slots if t > now + timedelta(minutes=20)]
    if len(slots) < 4:
        print("Aviso: la ejecución comenzó tarde; se programarán solo los horarios que aún permitan 20 minutos de anticipación.")
    items = [(s[0] + " #Shorts",s[1],s[2],True,slot) for s,slot in zip(shorts,slots[:3])]
    if len(slots) >= 4:
        items.append((long_video[0],long_video[1],long_video[2],False,slots[3]))
    elif len(slots) == 3:
        print("No hay un horario futuro suficiente para el video largo; se omitirá hoy.")
    if not items:
        raise RuntimeError("No quedan horarios futuros para programar. Ejecuta el flujo más temprano.")
    youtube = youtube_client()
    for idx, (title,scenes,animal,vertical,publish_at) in enumerate(items,1):
        with tempfile.TemporaryDirectory() as tmp:
            video=Path(tmp)/"video.mp4"
            make_3d_video(title,animal,scenes,video,vertical)
            desc = ("Cuento animado con personajes que hablan y viven una aventura. "
                    "Contenido creado para niños. #LaJunglaDeLosPeques #Shorts" if vertical else
                    "Cuento infantil animado con diálogos, personajes y una enseñanza positiva. "
                    "Contenido creado para niños. #LaJunglaDeLosPeques")
            upload_video(youtube,video,title,desc,publish_at.astimezone(ZoneInfo("UTC")))

if __name__ == "__main__":
    main()
