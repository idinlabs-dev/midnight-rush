"""Render dekat beberapa prefab untuk cek livery. Pakai: python3 render_detail.py <folder>"""
import sys, os, math
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = ['x', OUT, '']
src = open(f'{HERE}/render_preview.py').read().split('for i, spec in enumerate(SHOTS)')[0]
exec(src)
import bpy
from mathutils import Vector
def scene(name, items, cam, look, lens=45):
    meshes, M = build(); sc = bpy.context.scene; world(meshes, M, sc)
    for n, x, y, yaw in items:
        o = bpy.data.objects.new(n, meshes[n]); sc.collection.objects.link(o); o.location = (x, y, 0); o.rotation_euler = (0, 0, math.radians(yaw))
    mesh_obj('g', [(-200,-200,-.01),(200,-200,-.01),(200,200,-.01),(-200,200,-.01)], [[0,1,2,3]], [(0,0),(66,0),(66,66),(0,66)], M('paving' if name != 'kendaraan' else 'aspal'))
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c
    c.data.lens = lens; c.location = Vector(cam); c.rotation_euler = (Vector(look)-c.location).to_track_quat('-Z','Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 12
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88
    sc.render.filepath = f'{OUT}/{name}.jpg'; bpy.ops.render.render(write_still=True)
scene('kendaraan', [('angkot', -3.2, -2.5, -22), ('motor', .2, -3.6, -28), ('angkot2', 3.6, -1.5, 205), ('truk', -3.5, 2.8, -15), ('bus', 6, 6.5, 195), ('baliho0', -10, 8, 10), ('baliho3', 14, 9, -10)],
      (1.5, -13, 3.2), (0.5, 0, 1.5), 36)
scene('toko', [('ruko0', -8, 3, 0), ('warung0', 1.8, -1, 0), ('rumah1', 9.5, 3, 0), ('motor', -1.5, -3.5, 10), ('pohon1', 16, 6, 0)], (1, -18, 3.4), (.5, 0, 2.6), 36)
