"""Renderizador 3D gratuito con Blender (personajes originales de formas 3D)."""
import bpy
import json
import math
import sys
from pathlib import Path

args = sys.argv[sys.argv.index("--") + 1:]
cfg = json.loads(Path(args[0]).read_text(encoding="utf-8"))
outdir = Path(cfg["outdir"])
frames = int(cfg["frames"])
vertical = bool(cfg["vertical"])
animal = cfg.get("animal", "conejo")
scene_name = cfg.get("place", "bosque")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(name, color, rough=0.78):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(*color,1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=rough
    return m

fur_colors={"conejo":(0.82,0.72,0.61),"tortuga":(0.20,0.55,0.29),"zorro":(0.88,0.34,0.10),"oso":(0.35,0.19,0.10),"leon":(0.83,0.53,0.12),"ardilla":(0.55,0.25,0.09),"pajaro":(0.10,0.48,0.78),"mariposa":(0.75,0.28,0.65)}
fur=mat("Pelaje",fur_colors.get(animal,(0.8,0.7,0.6)))
cream=mat("Hocico",(1.0,0.88,0.72)); dark=mat("Ojos",(0.025,0.018,0.02),0.25)
white=mat("Brillo",(1,1,1),0.2); green=mat("Hierba",(0.13,0.43,0.18))
trunk=mat("Tronco",(0.27,0.12,0.055)); leaf=mat("Copas",(0.08,0.34,0.12))
skycolors={"noche":(0.025,0.06,0.16),"rio":(0.25,0.65,0.82),"pradera":(0.62,0.82,0.40)}
sky=mat("Cielo",skycolors.get(scene_name,(0.35,0.68,0.88)))
water=mat("Agua",(0.08,0.48,0.75),0.28)

def uv(name, loc, scale, material, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=16, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material)
    bpy.ops.object.shade_smooth(); return o

def cube(name, loc, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(material); return o

# Suelo, cielo y decorado tridimensional
cube("Suelo",(0,0,-0.35),(22,22,0.7),green)
cube("Fondo",(0,7,5),(22,0.3,12),sky)
if scene_name=="rio":
    cube("Rio",(0,-0.1,0.015),(22,3.4,0.04),water)
for x in (-5.8,5.8):
    cube("Tronco",(x,2,1.2),(0.48,0.55,2.4),trunk)
    uv("Copa",(x,2,3.0),(1.35,1.0,1.35),leaf)
for x in (-3.7,3.8):
    uv("Arbusto",(x,0.7,0.5),(1.15,0.75,0.55),leaf)
# Sol o luna
sunmat=mat("Sol",(1.0,0.72,0.16),0.35)
uv("Sol",(-5,4,5.3),(0.65,0.65,0.65),sunmat)

def character(prefix, kind, x, y, scale, material):
    body=uv(prefix+" cuerpo",(x,y,0.95*scale),(0.62*scale,0.48*scale,0.78*scale),material)
    head=uv(prefix+" cabeza",(x,y-0.05,1.95*scale),(0.78*scale,0.67*scale,0.72*scale),material)
    # Orejas reconocibles según especie
    if kind=="conejo":
        uv(prefix+" oreja izq",(x-.38*scale,y,2.85*scale),(.22*scale,.20*scale,.72*scale),material)
        uv(prefix+" oreja der",(x+.38*scale,y,2.85*scale),(.22*scale,.20*scale,.72*scale),material)
    elif kind in ("oso","leon","zorro","ardilla"):
        uv(prefix+" oreja izq",(x-.63*scale,y,2.42*scale),(.25*scale,.23*scale,.28*scale),material)
        uv(prefix+" oreja der",(x+.63*scale,y,2.42*scale),(.25*scale,.23*scale,.28*scale),material)
    # Ojos frontales, hocico y boca
    for ex in (x-.27*scale,x+.27*scale):
        uv(prefix+" ojo",(ex,y-.625*scale,2.08*scale),(.095*scale,.055*scale,.13*scale),dark)
        uv(prefix+" brillo",(ex-.025*scale,y-.68*scale,2.13*scale),(.028*scale,.02*scale,.035*scale),white,12)
    uv(prefix+" hocico",(x,y-.66*scale,1.78*scale),(.27*scale,.12*scale,.17*scale),cream)
    mouth=uv(prefix+" boca",(x,y-.765*scale,1.64*scale),(.13*scale,.035*scale,.09*scale),dark)
    # Brazos y patas
    limbs=[]
    for dx in (-.48,.48):
        limbs.append(uv(prefix+" brazo",(x+dx*scale,y-.02,1.05*scale),(.19*scale,.2*scale,.48*scale),material))
    for dx in (-.32,.32):
        uv(prefix+" pata",(x+dx*scale,y-.08,.28*scale),(.25*scale,.3*scale,.28*scale),material)
    return body,head,mouth,limbs

body,head,mouth,arms=character("Protagonista",animal,-1.3,-1.0,1.0,fur)
comp_kind=cfg.get("companion","pajaro")
compmat=mat("Color amigo",fur_colors.get(comp_kind,(0.12,0.5,0.8)))
cbody,chead,cmouth,carms=character("Amigo",comp_kind,2.0,-0.5,.68,compmat)

# Cámara ortográfica con encuadre de cine infantil
bpy.ops.object.camera_add(location=(0,-13,5.0))
cam=bpy.context.object; cam.data.type="ORTHO"; cam.data.ortho_scale=10.5 if vertical else 13.5
cam.rotation_euler=(math.radians(72),0,0)
# Apuntar hacia el centro de los personajes
from mathutils import Vector
direction=Vector((0,0,1.6))-cam.location
cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene; scene.camera=cam
# Luz suave
bpy.ops.object.light_add(type="AREA", location=(-4,-6,8))
light=bpy.context.object; light.data.energy=950; light.data.shape="DISK"; light.data.size=7
light.rotation_euler=(math.radians(25),0,math.radians(-25))

if bpy.app.version >= (5, 0, 0):
    scene.render.engine = "BLENDER_EEVEE"
elif bpy.app.version >= (4, 0, 0):
    scene.render.engine = "BLENDER_EEVEE_NEXT"
else:
    scene.render.engine = "BLENDER_EEVEE"
if hasattr(scene, "eevee"):
    scene.eevee.taa_render_samples = 16
scene.render.resolution_x=540 if vertical else 960
scene.render.resolution_y=960 if vertical else 540
scene.render.resolution_percentage=100
scene.render.fps=12
scene.frame_start=1; scene.frame_end=frames
# Renderizar secuencia PNG: evita diferencias entre builds de Blender sin FFmpeg.
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.use_file_extension = True
scene.render.filepath = str(outdir / "frame_")
scene.world.color=(0.32,0.32,0.32)
# Movimiento suave: caminar y rebotar; boca se anima al hablar
for f in (1, max(2,frames//2), frames):
    t=(f-1)/max(1,frames-1)
    body.location.x=-1.3+1.6*t
    head.location.x=body.location.x
    mouth.location.x=body.location.x
    for j,arm in enumerate(arms):
        arm.location.x=body.location.x+(-.48 if j==0 else .48)
        arm.rotation_euler[1]=(-.18 if j==0 else .18)*math.sin(t*math.pi*4)
    body.location.z=.95+0.08*math.sin(t*math.pi*4)
    head.location.z=1.95+0.08*math.sin(t*math.pi*4)
    body.keyframe_insert(data_path="location",frame=f)
    head.keyframe_insert(data_path="location",frame=f)
    mouth.keyframe_insert(data_path="location",frame=f)
    for arm in arms:
        arm.keyframe_insert(data_path="location",frame=f); arm.keyframe_insert(data_path="rotation_euler",frame=f)
# Interpolación suave
for obj in (body,head,mouth,*arms):
    if obj.animation_data:
        for fc in obj.animation_data.action.fcurves:
            for key in fc.keyframe_points: key.interpolation="BEZIER"
scene.render.image_settings.color_mode="RGB"
bpy.ops.render.render(animation=True)
# Blender/FFmpeg puede añadir sufijos de fotogramas según la versión.
# El wrapper localiza el MP4 generado mediante scene*.mp4.
