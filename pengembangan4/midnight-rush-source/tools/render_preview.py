"""Render pratinjau (Blender Cycles) dari route.txt + layout.txt + prefabs + tekstur yang sama dengan game.
Pakai: python3 render_preview.py <folder_keluaran> [meter_dari_start,...]"""
import bpy, math, sys, os, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
RES = f'{HERE}/../project/Assets/Resources/ArenaCikampek'; W = f'{RES}/World'; T = f'{RES}/Tex'
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
SHOTS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['0:chase']
MATS = {i['name']: i for i in json.load(open(f'{W}/mats.json'))['items']}
SUN = Vector((0.533, -0.382, 0.755))
lines = open(f'{W}/route.txt').read().split('\n')
_, START, FINISH, VIS0, VIS1, LEN = lines[0].split(); START, FINISH, VIS0, VIS1, LEN = map(float, (START, FINISH, VIS0, VIS1, LEN))
zones = [tuple(map(float, l.split()[1:])) for l in lines if l.startswith('Z')]
ctrl = [tuple(map(float, l.split()[1:])) for l in lines if l.startswith('P')]
def catmull(p0,p1,p2,p3,t):
    return tuple(.5*(2*p1[k]+(-p0[k]+p2[k])*t+(2*p0[k]-5*p1[k]+4*p2[k]-p3[k])*t*t+(-p0[k]+3*p1[k]-3*p2[k]+p3[k])*t**3) for k in (0,1))
n=len(ctrl); raw=[catmull(ctrl[(i-1)%n],ctrl[i],ctrl[(i+1)%n],ctrl[(i+2)%n],j/48) for i in range(n) for j in range(48)]
pts=[raw[0]]; acc=0
for i in range(1,len(raw)+1):
    acc+=math.dist(raw[i-1],raw[i%len(raw)])
    if acc>=2: pts.append(raw[i%len(raw)]); acc=0
C=[0]
for a,b in zip(pts,pts[1:]): C.append(C[-1]+math.dist(a,b))
import bisect
def at(s):
    s%=LEN; i=max(0,bisect.bisect_right(C,s)-1); j=(i+1)%len(pts)
    seg=(LEN if j==0 else C[j])-C[i]; t=(s-C[i])/max(seg,1e-3)
    p=(pts[i][0]+(pts[j][0]-pts[i][0])*t, pts[i][1]+(pts[j][1]-pts[i][1])*t)
    a,b=pts[i-2],pts[(i+3)%len(pts)]; d=math.dist(a,b)
    return p,((b[0]-a[0])/d,(b[1]-a[1])/d)

def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial')
    if name == 'bayang':
        tr = N('ShaderNodeBsdfTransparent'); tx = N('ShaderNodeTexImage'); tx.image = bpy.data.images.load(f'{T}/bayang.jpg')
        L(tx.outputs['Color'], tr.inputs['Color']); L(tr.outputs[0], out.inputs[0]); return m
    d = MATS[name]; bs = N('ShaderNodeBsdfPrincipled')
    col = d['col']; lin = [c**2.2 for c in col]
    bs.inputs['Base Color'].default_value = (*lin, 1)
    bs.inputs['Roughness'].default_value = d['rough']; bs.inputs['Metallic'].default_value = d['metal']
    if d['d']:
        path = f'{T}/{d["d"]}' + ('.png' if d['cut'] else '.jpg')
        tx = N('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path, check_existing=True)
        mul = N('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1; mul.inputs[2].default_value = (*lin,1)
        L(tx.outputs['Color'], mul.inputs[1]); L(mul.outputs[0], bs.inputs['Base Color'])
        if d['cut']:
            gt = N('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .45
            L(tx.outputs['Alpha'], gt.inputs[0]); L(gt.outputs[0], bs.inputs['Alpha'])
    if name in ('rumput', 'tanah'):   # sama dengan variasi makro di shader game
        geo = N('ShaderNodeNewGeometry'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .09
        L(geo.outputs['Position'], nz.inputs['Vector'])
        mr2 = N('ShaderNodeMapRange'); mr2.inputs[1].default_value = .3; mr2.inputs[2].default_value = .7; mr2.inputs[3].default_value = .62; mr2.inputs[4].default_value = 1.3
        L(nz.outputs['Fac'], mr2.inputs[0]); mm = N('ShaderNodeVectorMath'); mm.operation = 'SCALE'
        src_col = bs.inputs['Base Color'].links[0].from_socket
        L(src_col, mm.inputs[0]); L(mr2.outputs[0], mm.inputs['Scale']); L(mm.outputs[0], bs.inputs['Base Color'])
    if d['n']:
        tn = N('ShaderNodeTexImage'); tn.image = bpy.data.images.load(f'{T}/{d["n"]}.jpg', check_existing=True); tn.image.colorspace_settings.name = 'Non-Color'
        nm = N('ShaderNodeNormalMap'); L(tn.outputs['Color'], nm.inputs['Color']); L(nm.outputs[0], bs.inputs['Normal'])
    if d['a']:
        ta = N('ShaderNodeTexImage'); ta.image = bpy.data.images.load(f'{T}/{d["a"]}.jpg', check_existing=True); ta.image.colorspace_settings.name = 'Non-Color'
        sp = N('ShaderNodeSeparateColor'); mr = N('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = d['rough']
        L(ta.outputs['Color'], sp.inputs[0]); L(sp.outputs['Green'], mr.inputs[0]); L(mr.outputs[0], bs.inputs['Roughness'])
    L(bs.outputs[0], out.inputs[0]); return m

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import shutil, tempfile
    tmp = tempfile.mktemp('.glb'); shutil.copy(f'{W}/prefabs.glb.bytes', tmp)
    bpy.ops.import_scene.gltf(filepath=tmp)
    meshes = {o.name: o.data for o in bpy.data.objects if o.type == 'MESH'}
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    mats = {}
    def M(nm):
        if nm not in mats: mats[nm] = material(nm)
        return mats[nm]
    for me in meshes.values():
        for i, mm in enumerate(me.materials):
            me.materials[i] = M(mm.name.split('.')[0])
    return meshes, M

def mesh_obj(name, verts, faces, uvs, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.materials.append(mat)
    lay = me.uv_layers.new(); lay.data.foreach_set('uv', [c for u in uvs for c in u])
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o

def strip(M, s0, s1, a, ya, b, yb, mat, step=3.0, dash=None):
    tile = MATS[mat]['tile']; V=[]; F=[]; U=[]
    s = s0
    while s < s1:
        e = min(s+(dash[0] if dash else step), s1)
        base = len(V)
        for ss in (s, e):
            p, d = at(ss); r = (d[1], -d[0])
            V.append((p[0]+r[0]*a, p[1]+r[1]*a, ya)); V.append((p[0]+r[0]*b, p[1]+r[1]*b, yb))
        F.append([base, base+1, base+3, base+2])
        w = math.hypot(b-a, yb-ya)
        U += ([(0, s/22), (1, s/22), (1, e/22), (0, e/22)] if mat == 'jalan'
              else [(0, s/tile), (w/tile, s/tile), (w/tile, e/tile), (0, e/tile)])
        s += dash[1] if dash else step
    if V: mesh_obj('s', V, F, U, M(mat))

def road(M, s0, s1):
    strip(M, s0, s1, -5.5, 0, 5.5, 0, 'jalan')
    for x in (-5.25, 5.1): strip(M, s0, s1, x, .008, x+.15, .008, 'marka')
    for x in (-.17, .05): strip(M, s0, s1, x, .008, x+.12, .008, 'marka_kuning')
    for x in (-2.75, 2.65): strip(M, s0, s1, x, .008, x+.12, .008, 'marka', dash=(3, 9))
    for a, b, town in zones:
        a, b = max(a, s0), min(b, s1)
        if a >= b: continue
        for side in (-1, 1):
            def band(x0, y0, x1, y1, mat):
                if side > 0: strip(M, a, b, x0, y0, x1, y1, mat)
                else: strip(M, a, b, -x1, y1, -x0, y0, mat)
            band(5.5, 0, 7.0, -.005, 'beton_gelap' if town else 'kerikil')
            if town:
                band(7.0, -.005, 7.15, .1, 'beton'); band(7.15, .1, 7.2, -.35, 'beton_gelap'); band(7.2, -.35, 7.7, -.35, 'lumpur')
                band(7.7, -.35, 7.75, .12, 'beton_gelap'); band(7.75, .12, 10.6, .12, 'paving'); band(10.6, .12, 11, -.02, 'beton')
                band(11, -.02, 70, -.02, 'rumput')
            else:
                band(7.0, -.005, 9.2, -.02, 'tanah'); band(9.2, -.02, 70, -.02, 'rumput')

def world(meshes, M, sc):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; tx = nt.nodes.new('ShaderNodeTexEnvironment'); tx.image = bpy.data.images.load(f'{T}/langit.jpg')
    nt.links.new(tx.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .75
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 3.6; l.color = (1, .93, .82); l.angle = .02
    o = bpy.data.objects.new('sun', l); sc.collection.objects.link(o); o.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler()

def shot(spec, idx):
    parts = spec.split(':'); dist = float(parts[0]); kind = parts[1] if len(parts) > 1 else 'chase'
    s = START + dist
    meshes, M = build(); sc = bpy.context.scene
    world(meshes, M, sc)
    p, d = at(s)
    for l in open(f'{W}/layout.txt'):
        f = l.split()
        if len(f) < 6: continue
        x, z, yaw, k = float(f[1]), float(f[3]), float(f[4]), float(f[5])
        rx, rz = x-p[0], z-p[1]; fw = rx*d[0]+rz*d[1]; dd = math.hypot(rx, rz)
        if dd > (330 if kind != 'aerial' else 260) or (fw < -45 and kind != 'aerial'): continue
        o = bpy.data.objects.new(f[0], meshes[f[0]]); sc.collection.objects.link(o)
        o.location = (x, z, float(f[2])); o.rotation_euler = (0, 0, -math.radians(yaw)); o.scale = (k, k, k)
    road(M, max(VIS0, s-80), min(VIS1, s+420))
    mesh_obj('ground', [(p[0]-900,p[1]-900,-.12),(p[0]+900,p[1]-900,-.12),(p[0]+900,p[1]+900,-.12),(p[0]-900,p[1]+900,-.12)], [[0,1,2,3]], [(0,0),(360,0),(360,360),(0,360)], M('rumput'))
    cam = bpy.data.cameras.new('c'); c = bpy.data.objects.new('c', cam); sc.collection.objects.link(c); sc.camera = c
    if kind == 'aerial':
        cp, _ = at(s-70); pos = Vector((cp[0]+d[1]*35, cp[1]-d[0]*35, 45)); look = Vector((p[0]+d[0]*25, p[1]+d[1]*25, 0)); cam.lens = 28
    else:
        cp, _ = at(s-8); pos = Vector((cp[0], cp[1], 3.0)); q, _ = at(s+22); look = Vector((q[0], q[1], 1.6)); cam.lens = 22
    c.location = pos; c.rotation_euler = (look-pos).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SPP', '20')); sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 12
    sc.render.resolution_x, sc.render.resolution_y = [int(v) for v in os.environ.get('RES', '960x540').split('x')]
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 86
    sc.render.filepath = f'{OUT}/{idx}.jpg'; bpy.ops.render.render(write_still=True)

for i, spec in enumerate(SHOTS): shot(spec, os.environ.get('PREFIX', 'shot') + str(i))
