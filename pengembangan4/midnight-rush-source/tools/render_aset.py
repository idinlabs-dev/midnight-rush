"""Render galeri prefab. Pakai: python3 render_aset.py <keluaran.jpg>"""
import sys, math, os
import bpy
from mathutils import Vector
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render_preview.py')).read().replace("for i, spec in enumerate(SHOTS)", "for i, spec in []").replace("OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)", "OUT = sys.argv[1]").replace("SHOTS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['0:chase']", "SHOTS = []"))
meshes, M = build(); sc = bpy.context.scene; world(meshes, M, sc)
for name, x, y in [('masjid',-24,14), ('stasiun',20,28), ('spbu',-24,-8), ('pasar',8,4), ('rumah0',-8,-16), ('rumah5',6,-16), ('ruko1',24,-10), ('angkot',-2,-23), ('motor',3,-23), ('pisang',11,-22), ('kelapa0',-15,-17), ('pohon0',33,6), ('warung0',17,-21)]:
    o = bpy.data.objects.new(name, meshes[name]); sc.collection.objects.link(o); o.location = (x, y, 0)
mesh_obj('g', [(-200,-200,-.05),(200,-200,-.05),(200,200,-.05),(-200,200,-.05)], [[0,1,2,3]], [(0,0),(130,0),(130,130),(0,130)], M('paving'))
cam = bpy.data.cameras.new('c'); c = bpy.data.objects.new('c', cam); sc.collection.objects.link(c); sc.camera = c
c.location = (-6, -58, 27); c.rotation_euler = (Vector((2,0,1))-c.location).to_track_quat('-Z','Y').to_euler(); cam.lens = 33
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 86
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
