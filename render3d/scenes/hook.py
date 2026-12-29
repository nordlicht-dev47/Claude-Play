"""Hook background plate (3D): Axion on a lit stage, volumetric light, yellow light blade, sparks, wet floor.
Usage: python3 hook.py <out_dir> <frame_start> <frame_end> [res_pct] [samples]
Text is NOT rendered here; Remotion overlays all typography."""
import bpy, sys, math, os
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, FS, FE = args[0], int(args[1]), int(args[2])
PCT = int(args[3]) if len(args) > 3 else 100
SPP = int(args[4]) if len(args) > 4 else 64
HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, 'assets')

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 4
sc.cycles.volume_bounces = 1
sc.cycles.volume_step_rate = 4.0
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, PCT
sc.render.fps = 60
sc.frame_start, sc.frame_end = FS, FE
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.filepath = os.path.join(OUT, 'f_')

# ---------- world: near-black with volumetric haze ----------
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.004, 0.005, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 1.0

def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links

# haze volume box
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 2, 2)); vb = bpy.context.object; vb.scale = (16, 16, 8)
m, n, l = mat('Haze'); n.remove(n['Principled BSDF'])
vs = n.new('ShaderNodeVolumePrincipled'); vs.inputs['Density'].default_value = 0.0
tex = n.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = 0.35; tex.inputs['Detail'].default_value = 2
mp = n.new('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = 0.35; mp.inputs['From Max'].default_value = 0.75
mp.inputs['To Min'].default_value = 0.0008; mp.inputs['To Max'].default_value = 0.02
tc = n.new('ShaderNodeTexCoord'); mpn = n.new('ShaderNodeMapping')
l.new(tc.outputs['Object'], mpn.inputs['Vector']); l.new(mpn.outputs['Vector'], tex.inputs['Vector'])
l.new(tex.outputs['Fac'], mp.inputs['Value']); l.new(mp.outputs['Result'], vs.inputs['Density'])
vs.inputs['Anisotropy'].default_value = 0.55
l.new(vs.outputs[0], n['Material Output'].inputs['Volume'])
vb.data.materials.append(m)
# drift the fog
mpn.inputs['Location'].default_value = (0, 0, 0); mpn.inputs['Location'].keyframe_insert('default_value', frame=1)
mpn.inputs['Location'].default_value = (0.25, 0.1, 0.15); mpn.inputs['Location'].keyframe_insert('default_value', frame=400)

# ---------- wet floor ----------
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -1.25)); fl = bpy.context.object
m, n, l = mat('Floor'); b = n['Principled BSDF']
b.inputs['Base Color'].default_value = (0.012, 0.012, 0.014, 1); b.inputs['Roughness'].default_value = 0.18; b.inputs['Metallic'].default_value = 0.2
nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; cr = n.new('ShaderNodeMapRange')
cr.inputs['To Min'].default_value = 0.06; cr.inputs['To Max'].default_value = 0.5
l.new(nz.outputs['Fac'], cr.inputs['Value']); l.new(cr.outputs['Result'], b.inputs['Roughness'])
fl.data.materials.append(m)

# ---------- yellow light blade (emissive slash) ----------
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1.6, 0.0)); bl = bpy.context.object
bl.scale = (14, 1.15, 1); bl.rotation_euler = (math.radians(90), math.radians(-8), 0)
m, n, l = mat('Blade'); n.remove(n['Principled BSDF']); em = n.new('ShaderNodeEmission')
em.inputs['Color'].default_value = (1.0, 0.55, 0.0, 1); em.inputs['Strength'].default_value = 1.1
l.new(em.outputs[0], n['Material Output'].inputs['Surface']); bl.data.materials.append(m)
bl.scale.x = 0.001; bl.keyframe_insert('scale', frame=1)
bl.scale.x = 14; bl.keyframe_insert('scale', frame=22)
# thin red line under it
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1.55, -1.05)); rl = bpy.context.object
rl.scale = (14, 0.06, 1); rl.rotation_euler = (math.radians(90), math.radians(-8), 0)
m, n, l = mat('Red'); n.remove(n['Principled BSDF']); em = n.new('ShaderNodeEmission')
em.inputs['Color'].default_value = (1.0, 0.08, 0.03, 1); em.inputs['Strength'].default_value = 5
l.new(em.outputs[0], n['Material Output'].inputs['Surface']); rl.data.materials.append(m)
rl.scale.x = 0.001; rl.keyframe_insert('scale', frame=8); rl.scale.x = 14; rl.keyframe_insert('scale', frame=30)

# ---------- the gun (official render as a lit card) ----------
img = bpy.data.images.load(os.path.join(ASSET, 'Axion.png'))
asp = img.size[0] / img.size[1]
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.2, -0.1)); g = bpy.context.object
g.scale = (2.7, 2.7 / asp, 1); g.rotation_euler = (math.radians(90), math.radians(-6), math.radians(-8))
m, n, l = mat('Gun'); b = n['Principled BSDF']; t = n.new('ShaderNodeTexImage'); t.image = img
l.new(t.outputs['Color'], b.inputs['Base Color']); l.new(t.outputs['Alpha'], b.inputs['Alpha'])
b.inputs['Roughness'].default_value = 0.35; b.inputs['Metallic'].default_value = 0.35
b.inputs['Emission Strength'].default_value = 0.35; l.new(t.outputs['Color'], b.inputs['Emission Color'])
m.blend_method = 'HASHED' if hasattr(m, 'blend_method') else None
g.data.materials.append(m)
# fly-in + float
g.location = (7.5, 0.2, -0.1); g.keyframe_insert('location', frame=10)
g.location = (0.15, 0.2, -0.1); g.keyframe_insert('location', frame=36)
g.location = (0.0, 0.2, -0.05); g.keyframe_insert('location', frame=400)
for fc in g.animation_data.action.fcurves if hasattr(g.animation_data.action, 'fcurves') else []:
    for k in fc.keyframe_points: k.interpolation = 'EXPO'; k.easing = 'EASE_OUT'

# ---------- lights ----------
def light(kind, loc, energy, color, size=1.0, rot=(0, 0, 0)):
    d = bpy.data.lights.new(kind + str(len(bpy.data.lights)), kind); d.energy = energy; d.color = color
    if kind == 'AREA': d.size = size
    if kind == 'SPOT': d.spot_size = math.radians(40); d.spot_blend = 0.6
    o = bpy.data.objects.new(d.name, d); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o); return o
light('SPOT', (-3, -2, 5.5), 1500, (1.0, 0.92, 0.82), rot=(math.radians(30), math.radians(-25), 0))   # key from top-left
light('AREA', (3.5, 1.5, 1.0), 900, (1.0, 0.15, 0.05), size=2, rot=(math.radians(80), 0, math.radians(110)))  # red rim right
light('SPOT', (0.5, 4.5, 9.0), 6000, (1.0, 0.72, 0.3), rot=(math.radians(-25), 0, 0))  # back light -> god rays through haze

# ---------- sparks (emissive particles with motion blur) ----------
bpy.ops.mesh.primitive_ico_sphere_add(radius=0.013, subdivisions=1, location=(0, -50, 0)); sp = bpy.context.object
m, n, l = mat('Spark'); n.remove(n['Principled BSDF']); em = n.new('ShaderNodeEmission')
em.inputs['Color'].default_value = (1.0, 0.55, 0.12, 1); em.inputs['Strength'].default_value = 35
l.new(em.outputs[0], n['Material Output'].inputs['Surface']); sp.data.materials.append(m)
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.4, 0.9, 0.5)); emi = bpy.context.object; emi.scale = (2.5, 0.2, 1)
emi.show_instancer_for_render = False
ps = emi.modifiers.new('P', 'PARTICLE_SYSTEM').particle_system.settings
ps.count = 260; ps.frame_start = 20; ps.frame_end = 400; ps.lifetime = 50; ps.lifetime_random = 0.6
ps.normal_factor = 3.2; ps.factor_random = 1.5; ps.object_align_factor = (-2.0, 0, 1.0)
ps.render_type = 'OBJECT'; ps.instance_object = sp; ps.particle_size = 1.0; ps.size_random = 0.7
ps.effector_weights.gravity = 1.0; ps.use_rotations = False

# ---------- camera ----------
cd = bpy.data.cameras.new('Cam'); cd.lens = 36; cd.sensor_width = 36; cd.sensor_fit = 'VERTICAL'
cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.2
cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('T', None); tgt.location = (0, 0.2, 1.35); sc.collection.objects.link(tgt)
cd.dof.focus_object = g
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
cam.location = (-1.2, -9.6, 1.0); cam.keyframe_insert('location', frame=1)
cam.location = (0.4, -8.4, 1.25); cam.keyframe_insert('location', frame=400)
# hit shake at gun impact
for f, dx in [(36, 0.05), (38, -0.04), (40, 0.025), (42, 0)]:
    cam.location = (0.4 * (f / 400) - 1.2 * (1 - f / 400) + dx, -9.6 + 1.2 * f / 400, 1.0 + 0.25 * f / 400 + dx * 0.6)
    cam.keyframe_insert('location', frame=f)

bpy.ops.render.render(animation=True)
print('DONE', FS, FE)
