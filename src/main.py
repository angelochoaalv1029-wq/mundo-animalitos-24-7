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
    for i, (name, animal, lesson) in enumerate(chosen[:3], 1):
        scripts = [
            f"¡Hola, amiguitos! Hoy conoceremos a {name}. Una mañana encontró a un pajarito que no podía volver a su nido. {name} quiso ayudarlo, pero primero se detuvo a escuchar. El pajarito señaló una rama bajita. Con mucho cuidado, {name} lo acompañó hasta allí y esperó a que su mamá llegara. ¡Qué alegría! Todos celebraron juntos. ¿La enseñanza de hoy? {lesson} ¡Hasta la próxima aventura!",
            f"En un bosque lleno de colores vivía {name}. Un día vio que sus amigos estaban tristes porque nadie quería jugar con ellos. Entonces tuvo una idea: organizó un juego donde todos podían participar. Al principio algunos tenían miedo, pero {name} los animó con una sonrisa. Pronto todos reían y compartían. El bosque se llenó de alegría. Recuerda: {lesson} ¡Nos vemos pronto!",
            f"¡Aventura animal! {name} salió a explorar y encontró un camino lleno de flores. Quería llegar rápido al otro lado, pero escuchó un sonido suave. Era un pequeño amigo que necesitaba compañía. {name} decidió detenerse y ayudar. Juntos descubrieron que el camino era más divertido cuando nadie se quedaba atrás. Y aprendieron algo importante: {lesson}."
        ]
        shorts.append((f"{name}: una gran lección", scripts[i-1], animal))
    name, animal, lesson = chosen[3]
    long_script = (
        f"¡Bienvenidos a Mundo Animalitos! Hoy viviremos una aventura especial con {name}. "
        f"En un bosque tranquilo, rodeado de árboles, flores y un río brillante, {name} se despertó con una misión: "
        "preparar una fiesta para todos sus amigos. Quería que fuera el día más alegre del año. "
        "Primero buscó frutas maduras. Caminó por el sendero, saludó a las aves y recogió manzanas que habían caído al suelo. "
        "Después encontró a una ardillita que intentaba cargar demasiadas nueces. "
        f"{name} se acercó y preguntó si necesitaba ayuda. La ardillita sonrió y aceptó. "
        "Entre los dos llevaron todo hasta un árbol grande. "
        "Más adelante encontraron a dos conejitos que no se ponían de acuerdo sobre dónde decorar. "
        f"{name} escuchó las dos ideas y propuso combinar las decoraciones. Así todos pudieron participar. "
        "Cuando el sol comenzó a bajar, una nube cubrió el cielo y cayó una lluvia suave. "
        "Los amigos corrieron a refugiarse. Por un momento pensaron que la fiesta tendría que cancelarse. "
        "Pero {name} tuvo otra idea: podían celebrar bajo las ramas grandes del árbol. "
        "Colocaron hojas como adornos, acomodaron las frutas y prepararon canciones. "
        "Poco a poco llegaron más animales. Cada uno llevó algo: unos trajeron flores, otros contaron historias y otros ayudaron a ordenar. "
        "La lluvia pasó y apareció un arcoíris precioso. Todos salieron a mirarlo y dieron las gracias por estar juntos. "
        "Después de la lluvia, los amigos descubrieron que algunas flores se habían doblado y que el pequeño puente de madera estaba cubierto de hojas. "
        "Nadie se preocupó demasiado. La ardillita reunió ramitas, los conejitos acomodaron las hojas y las aves cantaron para animar el trabajo. "
        f"{name} organizó pequeñas tareas para que todos pudieran colaborar sin cansarse. "
        "Mientras trabajaban, una mariposa encontró una flor que todavía tenía gotas de lluvia. "
        "La observó con cuidado y llamó a los demás para compartir aquel pequeño tesoro. "
        "Todos aprendieron que la naturaleza tiene sorpresas hermosas cuando la miramos con atención. "
        "Cuando terminaron de limpiar el puente, pudieron cruzarlo juntos para llegar a un claro lleno de luciérnagas. "
        "Esperaron a que anocheciera y vieron cómo las lucecitas aparecían entre los árboles, como pequeñas estrellas que habían bajado del cielo. "
        "Los amigos se sentaron en círculo y cada uno contó algo bueno que le había pasado durante el día. "
        "Uno agradeció la ayuda recibida, otro habló de una nueva amistad y otro dijo que se sentía feliz por haber participado. "
        "La tortuguita recordó que al principio del día pensaba que no podría terminar sus tareas a tiempo. "
        "Pero sus amigos le explicaron que no tenía que hacerlo todo de prisa: podía avanzar poco a poco y pedir apoyo cuando lo necesitara. "
        "La ardillita contó que antes le daba vergüenza hablar con los demás, pero que aquella tarde se sintió escuchada. "
        "Los conejitos dijeron que combinar sus ideas había sido mucho mejor que discutir para decidir quién tenía la razón. "
        "Cada animal descubrió que podía aprender algo de los demás. "
        "Para cerrar la noche, inventaron una canción sencilla sobre cuidar el bosque, respetar a los amigos y agradecer las cosas buenas. "
        "La cantaron despacito, acompañados por el sonido del río y el canto de los grillos. "
        "Después apagaron las pequeñas lámparas y caminaron juntos por el sendero iluminado por la luna. "
        "Antes de separarse, acordaron que al día siguiente revisarían el puente y plantarían nuevas flores junto al camino. "
        "Así, la celebración también se convirtió en el comienzo de un proyecto para cuidar su hogar. "
        f"{name} escuchó cada historia y comprendió que todos tenían algo importante que aportar. "
        "Entonces propuso que, cada semana, organizaran una tarde para ayudarse y compartir juegos. "
        "Todos estuvieron de acuerdo. Antes de volver a casa, guardaron la comida que había sobrado para compartirla al día siguiente. "
        "También dejaron el lugar limpio, porque cuidar el bosque era responsabilidad de todos. "
        "Al despedirse, prometieron recordar aquella aventura cada vez que necesitaran trabajar en equipo. "
        "Y así, una tarde que parecía arruinada por la lluvia terminó convirtiéndose en una de las celebraciones más bonitas del bosque. "
        f"Al final, {name} comprendió que una fiesta no necesita ser perfecta para ser especial. "
        "Lo que la hace inolvidable es la amistad, la colaboración y el cariño que compartimos. "
        f"Lo importante es compartir, escuchar y ayudar. Y hoy aprendimos: {lesson} "
        "Piensa un momento: ¿qué pequeño gesto podrías hacer mañana para ayudar a alguien? "
        "Puede ser compartir un juguete, escuchar a un amigo o cuidar una planta. Las acciones pequeñas también hacen una gran diferencia. "
        "Gracias por acompañarnos en esta aventura de Mundo Animalitos. Si te gustó, vuelve mañana para conocer otra historia. "
        "¡Hasta pronto, pequeños exploradores!"
    )
    return shorts, (f"La gran aventura de {name}", long_script, animal)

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
    brand="MUNDO ANIMALITOS"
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
            "tags": ["Mundo Animalitos","cuentos infantiles","animales","aprende jugando","contenido para niños"],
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
    now = datetime.now(TZ)
    slots = [now.replace(hour=h,minute=m,second=0,microsecond=0) for h,m in SLOTS]
    slots = [t for t in slots if t > now + timedelta(minutes=20)]
    if len(slots) < 4:
        print("Aviso: la ejecución comenzó tarde; se programarán solo los horarios que aún permitan 20 minutos de anticipación.")
    shorts, long_video = make_scripts()
    items = [(t,s[0] + " #Shorts",s[1],s[2],True,slot) for t,s,slot in zip(["short"]*3,shorts,slots[:3])]
    if len(slots) >= 4:
        items.append(("long",long_video[0],long_video[1],long_video[2],False,slots[3]))
    elif len(slots) == 3:
        print("No hay un horario futuro suficiente para el video largo; se omitirá hoy.")
    if not items:
        raise RuntimeError("No quedan horarios futuros para programar. Ejecuta el flujo más temprano.")
    youtube = youtube_client()
    for idx, (kind,title,script,animal,vertical,publish_at) in enumerate(items,1):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            image=tmp/"card.jpg"
            audio=tmp/"voice.mp3"
            video=tmp/"video.mp4"
            make_card(title,animal,vertical,image)
            asyncio.run(make_audio(script,audio))
            render_video(image,audio,video,vertical)
            desc = ("Un cuento breve para aprender y divertirnos con animales. "
                    "Contenido creado para niños. #MundoAnimalitos #Shorts" if vertical else
                    "Una historia infantil de animales con una enseñanza positiva. "
                    "Contenido creado para niños. #MundoAnimalitos")
            upload_video(youtube,video,title,desc,publish_at.astimezone(ZoneInfo("UTC")))

if __name__ == "__main__":
    main()
