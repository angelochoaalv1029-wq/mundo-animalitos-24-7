import asyncio, os, random, subprocess, tempfile, textwrap
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import quote

import requests
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import edge_tts
import imageio_ffmpeg
from mutagen.mp3 import MP3
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
TZ = ZoneInfo("America/Chihuahua")
VOICE = os.getenv("TTS_VOICE", "es-MX-JorgeNeural")
W, H = 1080, 1920
HEADERS = {"User-Agent": "SabiasQueChannelBot/1.0 (educational video production)"}
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# Datos con fuentes editoriales de referencia. Se rota por día para evitar repetir.
FACTS = [
 {"title":"Los pulpos tienen tres corazones","hook":"¿Sabías que un pulpo tiene TRES corazones?","scenes":[("Un corazón bombea sangre al cuerpo, mientras los otros dos la envían a las branquias.","octopus underwater close up"),("Su sangre es azul porque utiliza hemocianina, una molécula con cobre para transportar oxígeno.","octopus blue blood marine biology"),("Y cuando nada, el corazón principal deja de latir temporalmente. Por eso muchos pulpos prefieren desplazarse caminando por el fondo.","octopus walking ocean floor"),("Son animales increíblemente inteligentes: pueden resolver problemas y abrir recipientes.","octopus intelligence aquarium")],"source":"https://ocean.si.edu/ocean-life/invertebrates/octopuses"},
 {"title":"La Antártida es el desierto más grande","hook":"El desierto más grande del mundo está congelado.","scenes":[("Aunque parece imposible, la Antártida es técnicamente un desierto: recibe poquísima precipitación.","Antarctica aerial ice landscape"),("Es el continente más frío, seco y ventoso del planeta.","Antarctica mountains blizzard"),("Casi toda su superficie está cubierta por hielo, que almacena la mayor parte del agua dulce de la Tierra.","Antarctica ice sheet glacier"),("Así que un desierto no siempre tiene que ser de arena: también puede ser un mundo de hielo.","Antarctica penguins landscape")],"source":"https://www.nationalgeographic.org/encyclopedia/antarctica/"},
 {"title":"Un día en Venus dura más que su año","hook":"En Venus, un día dura más que un año entero.","scenes":[("Venus tarda aproximadamente 243 días terrestres en girar una vez sobre su eje.","planet Venus NASA surface"),("Pero completa una vuelta alrededor del Sol en unos 225 días terrestres.","Venus planet solar system"),("Eso significa que su rotación es más lenta que su viaje alrededor del Sol.","Venus space planet clouds"),("Además, gira en dirección contraria a la mayoría de los planetas del sistema solar.","Venus NASA planet full disk")],"source":"https://science.nasa.gov/venus/"},
 {"title":"Los tiburones son más antiguos que los árboles","hook":"Los tiburones existían antes que los árboles.","scenes":[("Los antepasados de los tiburones aparecieron hace más de 400 millones de años.","ancient shark fossil museum"),("Los primeros árboles conocidos aparecieron mucho después, hace alrededor de 385 millones de años.", "ancient tree fossil forest"),("Eso significa que los tiburones ya nadaban en los océanos antes de que existieran los grandes bosques.","shark swimming underwater"),("Han sobrevivido a enormes cambios del planeta durante cientos de millones de años.","shark ocean underwater")],"source":"https://www.nhm.ac.uk/discover/sharks.html"},
 {"title":"La Luna se aleja de la Tierra","hook":"La Luna se está alejando de nosotros.","scenes":[("La Luna se aleja de la Tierra aproximadamente 3.8 centímetros cada año.","Moon Earth space NASA"),("Los científicos lo saben gracias a reflectores que dejaron las misiones Apolo en la superficie lunar.","Apollo lunar laser ranging reflector"),("Con láseres miden cuánto tarda la luz en viajar hasta la Luna y regresar.","laser lunar ranging observatory"),("Es un cambio pequeñísimo cada año, pero demuestra que nuestro sistema Tierra-Luna está en constante evolución.","Moon orbit Earth space")],"source":"https://science.nasa.gov/moon/"},
 {"title":"Los árboles pueden comunicarse bajo tierra","hook":"Un bosque puede estar conectado bajo tus pies.","scenes":[("Las raíces de muchos árboles conviven con hongos llamados micorrizas.","mycorrhizal fungi tree roots soil"),("Estas asociaciones ayudan a las plantas a absorber nutrientes y agua del suelo.","fungal mycelium forest soil"),("Las redes de hongos pueden conectar raíces de distintas plantas, aunque la forma y alcance de esos intercambios siguen investigándose.","forest roots mycelium"),("El suelo de un bosque es mucho más complejo de lo que parece.","old growth forest aerial")],"source":"https://www.fs.usda.gov/wildflowers/ethnobotany/mycorrhizae.shtml"},
 {"title":"Hay lagos que pueden explotar","hook":"Existen lagos capaces de liberar una nube mortal de gas.","scenes":[("En algunos lagos profundos de origen volcánico puede acumularse dióxido de carbono en el fondo.","Lake Nyos Cameroon aerial"),("Si el agua se mezcla repentinamente, el gas puede salir de golpe en una gran nube.","Lake Nyos Cameroon landscape"),("Este fenómeno se conoce como erupción límnica y es extremadamente raro.","Lake Kivu volcanic lake"),("Por eso algunos lagos de este tipo se monitorean cuidadosamente.","Lake Kivu monitoring")],"source":"https://www.usgs.gov/"},
 {"title":"El espacio tiene un olor descrito por astronautas","hook":"Los astronautas dicen que el espacio tiene un olor peculiar.","scenes":[("Después de una caminata espacial, algunos astronautas describieron un olor en sus trajes al regresar a la estación.","astronaut spacewalk ISS"),("Lo compararon con metal caliente, pólvora o humo de soldadura.","International Space Station astronaut suit"),("No significa que puedan oler el vacío del espacio: describen residuos que quedan en el equipo al volver al interior.","ISS airlock astronaut"),("El espacio sigue sorprendiéndonos incluso por detalles inesperados.","Milky Way stars space")],"source":"https://www.nasa.gov/"},
 {"title":"Las jirafas tienen la misma cantidad de vértebras que tú","hook":"El cuello de una jirafa tiene siete huesos, igual que el tuyo.","scenes":[("Aunque su cuello puede superar el metro y medio, una jirafa normalmente tiene siete vértebras cervicales.","giraffe long neck wildlife"),("En los humanos también son siete, pero las de la jirafa son muchísimo más largas.","giraffe skeleton vertebrae museum"),("Cada vértebra puede medir más de 25 centímetros.","giraffe close up neck"),("La naturaleza consigue resultados sorprendentes con estructuras parecidas.","giraffes savannah")],"source":"https://www.britannica.com/animal/giraffe"},
 {"title":"Saturno flotaría en una bañera gigantesca","hook":"Saturno es tan poco denso que, en teoría, flotaría en agua.","scenes":[("La densidad media de Saturno es menor que la del agua.","Saturn planet rings NASA"),("Por eso suele decirse que podría flotar en una bañera gigantesca.","Saturn rings space illustration"),("Pero no existe una bañera lo bastante grande y el planeta no es una esfera sólida: es principalmente gas.","Saturn gas giant NASA"),("Es una comparación científica curiosa, no un experimento posible.","Saturn planet full view")],"source":"https://science.nasa.gov/saturn/"},
 {"title":"Las abejas pueden reconocer rostros","hook":"Una abeja puede aprender a distinguir patrones parecidos a rostros.","scenes":[("Aunque su cerebro es diminuto, las abejas pueden aprender a reconocer patrones visuales complejos.","honey bee macro flower"),("En experimentos, algunas lograron distinguir imágenes de rostros humanos frente a otras imágenes.","bee vision scientific experiment"),("No reconocen caras como lo hacemos nosotros: aprenden combinaciones de formas y patrones.","honey bee compound eyes macro"),("Su pequeño cerebro es mucho más capaz de lo que imaginamos.","bees hive honeycomb")],"source":"https://www.nature.com/"},
 {"title":"Un rayo es más caliente que la superficie del Sol","hook":"Un rayo puede calentar el aire más que la superficie del Sol.","scenes":[("El canal de un rayo puede alcanzar temperaturas cercanas a los 30 mil grados Celsius.","lightning bolt storm night"),("La superficie visible del Sol ronda los 5 mil 500 grados Celsius.","Sun surface NASA solar observatory"),("Ese calentamiento extremo hace que el aire se expanda rápidamente y produzca el trueno.","thunderstorm lightning clouds"),("La próxima vez que escuches un trueno, recuerda la energía brutal que hay detrás.","lightning storm landscape")],"source":"https://www.nssl.noaa.gov/education/svrwx101/lightning/"},
]

def font(size, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, size) if Path(p).exists() else ImageFont.load_default()

def commons_images(query, limit=5):
    api = "https://commons.wikimedia.org/w/api.php"
    terms = [query, " ".join(query.split()[:2]), query.split()[0]]
    results, seen = [], set()
    import re, html, time
    for term in terms:
        try:
            titles = []
            for offset in (0, 50, 100):
                search = requests.get(api, params={"action":"query","format":"json","formatversion":2,"list":"search","srnamespace":6,"srlimit":50,"sroffset":offset,"srsearch":term}, headers=HEADERS, timeout=35)
                search.raise_for_status()
                hits = search.json().get("query",{}).get("search",[])
                titles.extend(h.get("title") for h in hits if h.get("title"))
                if len(hits) < 50:
                    break
            for start in range(0, len(titles), 20):
                batch = titles[start:start+20]
                response = requests.get(api, params={"action":"query","format":"json","formatversion":2,"titles":"|".join(batch),"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1000}, headers=HEADERS, timeout=35)
                response.raise_for_status()
                for page in response.json().get("query",{}).get("pages",[]):
                    info=(page.get("imageinfo") or [{}])[0]
                    meta=info.get("extmetadata",{})
                    short=meta.get("LicenseShortName",{}).get("value","")
                    lic_url=meta.get("LicenseUrl",{}).get("value","")
                    license_name=html.unescape(re.sub(r"<[^>]+>","",str(short))).strip()
                    lower=(license_name+" "+str(lic_url)).lower().replace("_","-")
                    norm=re.sub(r"[^a-z0-9]+","",license_name.lower())
                    allowed=("public domain" in lower or "publicdomain" in norm or "cc0" in lower or "cc0" in norm or "creativecommons.org/licenses/by/" in lower or "creativecommons.org/licenses/by-sa/" in lower or "creative commons attribution" in lower or "ccby" in norm or "ccbysa" in norm or ("attribution" in lower and "sharealike" in lower))
                    if not allowed: continue
                    title=page.get("title","Wikimedia Commons")
                    if title in seen: continue
                    image_url=info.get("thumburl") or info.get("url")
                    if not image_url: continue
                    try:
                        image_response=None
                        for attempt in range(4):
                            try:
                                image_response=requests.get(image_url,headers=HEADERS,timeout=45)
                                if image_response.status_code == 429:
                                    time.sleep(3 * (attempt + 1))
                                    continue
                                image_response.raise_for_status()
                                break
                            except requests.RequestException:
                                if attempt == 3: raise
                                time.sleep(2 * (attempt + 1))
                        if image_response is None or image_response.status_code == 429:
                            continue
                        if len(image_response.content)<12000: continue
                        photo=Image.open(__import__("io").BytesIO(image_response.content)).convert("RGB")
                        results.append((photo,title,license_name or "Public domain / Creative Commons",info.get("descriptionurl","")))
                        seen.add(title)
                        if len(results)>=limit: return results
                        time.sleep(1.5)
                    except Exception as exc:
                        print("Imagen omitida:",str(exc)[:160])
        except Exception as exc:
            print("Búsqueda Wikimedia omitida:",term,str(exc)[:200])
    if not results:
        raise RuntimeError("Wikimedia Commons no devolvió imágenes con licencia verificable para: "+query)
    return results


def generated_ocean_illustration(query, variant=0):
    # Respaldo original dibujado por código cuando Commons limita las descargas.
    import hashlib, math
    seed=int(hashlib.sha256((query+str(variant)).encode()).hexdigest()[:8],16)
    rng=random.Random(seed)
    img=Image.new("RGB",(W,H))
    px=img.load()
    top=(7+rng.randrange(0,8),28+rng.randrange(0,15),58+rng.randrange(0,18))
    bottom=(2,8,28)
    for y in range(H):
        t=y/(H-1)
        color=tuple(int(top[i]*(1-t)+bottom[i]*t) for i in range(3))
        for x in range(W): px[x,y]=color
    d=ImageDraw.Draw(img,"RGBA")
    # Rayos suaves y partículas submarinas
    for i in range(7):
        x=rng.randint(-250,W+250)
        d.polygon([(x,0),(x+100,0),(x+420,1250),(x+180,1250)],fill=(70,170,210,18))
    for i in range(90):
        x=rng.randint(20,W-20); y=rng.randint(80,H-120); r=rng.randint(3,11)
        d.ellipse((x-r,y-r,x+r,y+r),outline=(150,225,245,rng.randint(45,110)),width=2)
    # Fondo marino y algas
    d.ellipse((-180,1640,W+180,2100),fill=(3,45,55,255))
    for x in range(30,W,115):
        pts=[]
        base=H-120
        for j in range(7):
            pts.append((x+int(35*math.sin(j*.8+x)),base-j*105))
        d.line(pts,fill=(20,130+rng.randrange(50),105,190),width=17,joint="curve")
    # Pulpo ilustrado original con tentáculos curvos y ventosas
    cx=W//2+rng.randint(-45,45); cy=1050+rng.randint(-55,55)
    body=(cx-190,cy-220,cx+190,cy+210)
    for arm in range(8):
        angle=math.pi + arm*math.pi/7
        pts=[]
        for step in range(9):
            t=step/8
            spread=(t*t)*520
            x=cx+math.cos(angle)*spread + math.sin(t*math.pi*2+arm)*35
            y=cy+110+t*560
            pts.append((int(x),int(y)))
        d.line(pts,fill=(185,75,115,255),width=44,joint="curve")
        for j in range(2,8):
            x,y=pts[j]
            for side in (-1,1):
                d.ellipse((x+side*18-7,y-6,x+side*18+7,y+8),fill=(255,205,190,220))
    d.ellipse(body,fill=(215,95,135,255),outline=(255,190,205,255),width=10)
    d.ellipse((cx-95,cy-20,cx-30,cy+65),fill=(255,255,255,255))
    d.ellipse((cx+30,cy-20,cx+95,cy+65),fill=(255,255,255,255))
    d.ellipse((cx-70,cy+5,cx-48,cy+50),fill=(10,20,35,255))
    d.ellipse((cx+52,cy+5,cx+74,cy+50),fill=(10,20,35,255))
    d.arc((cx-75,cy+70,cx+75,cy+160),10,170,fill=(70,20,40,255),width=8)
    d.text((58,90),"ILUSTRACIÓN ORIGINAL",font=font(30,True),fill=(210,245,255,210))
    return img

def make_slide(photo, headline, caption, path, index, total):
    photo=ImageEnhance.Color(photo).enhance(1.08)
    # Recorte vertical cinematográfico con zona oscura para texto.
    iw,ih=photo.size; target=W/H
    if iw/ih>target:
        nw=int(ih*target); left=(iw-nw)//2; photo=photo.crop((left,0,left+nw,ih))
    else:
        nh=int(iw/target); top=max(0,(ih-nh)//2); photo=photo.crop((0,top,iw,top+nh))
    photo=photo.resize((W,H),Image.Resampling.LANCZOS)
    overlay=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(overlay)
    fade_start=int(H*.52)
    for y in range(fade_start,H):
        alpha=int(205*(y-fade_start)/(H-fade_start))
        od.line((0,y,W,y),fill=(0,0,0,alpha))
    photo=Image.alpha_composite(photo.convert("RGBA"),overlay)
    d=ImageDraw.Draw(photo)
    # Etiqueta superior
    d.rounded_rectangle((60,90,510,175),radius=32,fill=(0,0,0,165),outline=(255,255,255,180),width=2)
    d.text((88,108),"¿SABÍAS QUE?",font=font(40,True),fill="white")
    # Caption principal
    f=font(57,True); words=caption.split(); lines=[]; line=""
    for word in words:
        test=(line+" "+word).strip()
        if d.textbbox((0,0),test,font=f)[2] < W-130: line=test
        else:
            if line: lines.append(line)
            line=word
    if line: lines.append(line)
    y=int(H*(.62 if len(lines)<=3 else .57))
    for ln in lines[:5]:
        d.text((65,y),ln,font=f,fill="white",stroke_width=2,stroke_fill=(0,0,0,180)); y+=int(H*.065)
    d.text((65,1780),f"DESCUBRIMIENTOS  •  {index}/{total}",font=font(28,True),fill=(240,240,240))
    photo.convert("RGB").save(path,quality=94)

async def make_audio(text,path):
    # Voz masculina mexicana; reintenta cortes temporales del servicio TTS.
    last_error = None
    for attempt in range(5):
        try:
            await edge_tts.Communicate(
                text, VOICE, rate="-2%", pitch="-10Hz", volume="+0%"
            ).save(str(path))
            if path.exists() and path.stat().st_size > 1000:
                return
            raise RuntimeError("El servicio TTS devolvió un archivo de audio vacío.")
        except Exception as exc:
            last_error = exc
            if attempt < 4:
                await asyncio.sleep(2 ** (attempt + 1))
    raise RuntimeError(f"No se pudo generar la narración después de 5 intentos: {last_error}")

def probe_duration(path):
    return max(2.5,float(MP3(str(path)).info.length))

def render_slide(image,audio,out):
    dur=probe_duration(audio)
    vf=f"scale=1200:2133,zoompan=z='min(zoom+0.0007,1.08)':d=1:s=1080x1920:fps=25,setsar=1,format=yuv420p"
    subprocess.run([FFMPEG,"-y","-loop","1","-i",str(image),"-i",str(audio),"-vf",vf,"-t",str(dur),"-r","25","-c:v","libx264","-preset","veryfast","-crf","21","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(out)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def make_video(fact, vertical, output, day_offset=0):
    scenes=fact["scenes"][:4] if vertical else fact["scenes"][:12]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td); clips=[]; credits=[]; last_asset=None
        used_titles=set()
        for i,(caption,query) in enumerate(scenes,1):
            try:
                # Busca varias opciones por escena y evita reutilizar la misma fotografía
                # dentro del mismo video. Solo acepta licencias verificables.
                images=commons_images(query,limit=8)
                candidate=next((item for item in images if item[1] not in used_titles),None)
                if candidate is None:
                    raise RuntimeError("No se encontró una fotografía distinta para esta escena.")
                photo,title,lic,url=candidate
                used_titles.add(title)
            except Exception as exc:
                # No publicar una escena con una imagen genérica o repetida.
                # Hacer fallar el render permite que Actions reintente el trabajo.
                raise RuntimeError(
                    f"No se encontró una imagen licenciada y distinta para la escena {i} "
                    f"({query}). Se cancela para no publicar un video visualmente incorrecto. "
                    f"Detalle: {exc}"
                ) from exc
            credits.append(f"{title} ({lic}): {url}")
            slide=tmp/f"slide_{i}.jpg"; audio=tmp/f"audio_{i}.mp3"; clip=tmp/f"clip_{i}.mp4"
            make_slide(photo,fact["title"],caption,slide,i,len(scenes))
            asyncio.run(make_audio(caption,audio))
            render_slide(slide,audio,clip); clips.append(clip)
        listing=tmp/"concat.txt"
        listing.write_text("".join("file '"+str(p)+"'\n" for p in clips),encoding="utf-8")
        subprocess.run([FFMPEG,"-y","-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(output)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return credits

def yt_client():
    keys=["YOUTUBE_CLIENT_ID","YOUTUBE_CLIENT_SECRET","YOUTUBE_REFRESH_TOKEN"]
    missing=[k for k in keys if not os.getenv(k)]
    if missing: raise RuntimeError("Faltan secretos: "+", ".join(missing))
    c=Credentials(None,refresh_token=os.environ[keys[2]],token_uri="https://oauth2.googleapis.com/token",
       client_id=os.environ[keys[0]],client_secret=os.environ[keys[1]],scopes=["https://www.googleapis.com/auth/youtube.upload"])
    c.refresh(Request()); return build("youtube","v3",credentials=c)

def upload(youtube,path,title,description,tags,publish_at=None):
    status={"privacyStatus":"public" if publish_at is None else "private","selfDeclaredMadeForKids":False}
    if publish_at is not None:
        status["publishAt"]=publish_at.astimezone(ZoneInfo("UTC")).isoformat().replace("+00:00","Z")
    body={"snippet":{"title":title[:100],"description":description[:4900],"tags":tags,"categoryId":"27"},"status":status}
    media=MediaFileUpload(str(path),mimetype="video/mp4",resumable=True,chunksize=8*1024*1024)
    result=youtube.videos().insert(part="snippet,status",body=body,media_body=media).execute()
    print("PROGRAMADO",title,"videoId=",result.get("id"))

def main():
    OUT.mkdir(exist_ok=True)
    dry=os.getenv("DRY_RUN","false").lower()=="true"
    publish_now=os.getenv("PUBLISH_NOW","false").lower()=="true"
    day=datetime.now(TZ).timetuple().tm_yday
    shorts=[FACTS[(day+i)%len(FACTS)] for i in range(5)]
    long_set=[FACTS[(day+5+i)%len(FACTS)] for i in range(3)]
    long_fact={"title":"3 curiosidades que parecen mentira","scenes":[scene for item in long_set for scene in item["scenes"]],
               "source":" | ".join(item["source"] for item in long_set)}
    if dry:
        fact=FACTS[0]
        path=OUT/"muestra-descubrimientos.mp4"
        credits=make_video(fact,True,path)
        (OUT/"atribuciones.txt").write_text("\\n".join(credits),encoding="utf-8")
        print("PRUEBA LISTA",path,"bytes=",path.stat().st_size)
        return
    if publish_now:
        # Un solo video diario, pero con una historia distinta cada día.
        # La selección rota por el día del año en la lista FACTS.
        fact=FACTS[(day-1) % len(FACTS)]
        youtube=yt_client()
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"short-descubrimiento.mp4"
            credits=make_video(fact,True,path)
            description=(" ".join(c for c,q in fact["scenes"])+ "\\n\\nFuente informativa: "+fact["source"]+
                         "\\n\\nCréditos de imágenes (Wikimedia Commons):\\n"+"\\n".join(credits)+
                         "\\n\\nContenido divulgativo. Fotografías con licencias indicadas y atribución.")
            upload(youtube,path,fact["hook"]+" #Shorts",description,
                   ["sabias que","curiosidades","descubrimientos","ciencia","naturaleza","shorts"],None)
        print("SHORT DIARIO PUBLICADO:",fact["title"])
        return
    now=datetime.now(TZ)
    slots=[now.replace(hour=h,minute=m,second=0,microsecond=0) for h,m in [(9,0),(11,0),(13,0),(15,0),(17,0),(19,0)]]
    slots=[s for s in slots if s>now+timedelta(minutes=25)]
    if len(slots)<6:
        raise RuntimeError("Ejecución fuera de horario: se necesitan seis horarios futuros (5 Shorts y 1 video largo).")
    youtube=yt_client()
    items=[(f'{f["hook"]} #Shorts',f,True,slots[i]) for i,f in enumerate(shorts)]
    items.append((long_fact["title"]+" | Datos que te sorprenderán",long_fact,False,slots[5]))
    for title,fact,vertical,slot in items:
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"video.mp4"
            credits=make_video(fact,vertical,path)
            description=(" ".join(c for c,q in fact["scenes"])+ "\\n\\nFuente informativa: "+fact["source"]+
                         "\\n\\nCréditos de imágenes (Wikimedia Commons):\\n"+"\\n".join(credits)+
                         "\\n\\nContenido divulgativo. Se indican fuentes y atribuciones de los materiales visuales.")
            tags=["sabias que","curiosidades","descubrimientos","datos interesantes","ciencia","historia","naturaleza","espacio","educacion"]
            upload(youtube,path,title,description,tags,slot)
    print("Producción diaria terminada.")

if __name__=="__main__": main()
