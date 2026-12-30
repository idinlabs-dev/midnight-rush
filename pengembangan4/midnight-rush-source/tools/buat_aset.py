"""Bangun prefab 3D detail (PBR, UV meter) dengan Blender (bpy) -> World/prefabs.glb.bytes.
Sumbu Blender: Z atas, muka depan bangunan = -Y. Pakai: python3 buat_aset.py"""
import bpy, bmesh, math, random, json, os
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
W = f'{HERE}/../project/Assets/Resources/ArenaCikampek/World'
MATS = {i['name']: i for i in json.load(open(f'{W}/mats.json'))['items']}
MATS['bayang'] = dict(name='bayang', tile=1)
PAPAN = json.load(open(f'{W}/papan.json'))
V = Vector
Z = V((0, 0, 1))
JENDELA = [(682,1024,1022,1364), (1022,1024,1362,1364), (682,1364,1022,1704), (1022,1364,1362,1704)]
BALIHO = [(1362,1024,1704,1366), (1704,1024,2046,1366), (1362,1366,1704,1708), (1704,1366,2046,1708)]

class B:
    def __init__(s): s.f = []; s.xf = Matrix.Identity(4); s.lite = False
    # ---- dasar
    def face(s, pts, mat, uv=None, nor=None):
        pts = [s.xf @ V(p) for p in pts]
        n = V((0,0,0))
        for i in range(len(pts)):
            a, b = pts[i], pts[(i+1) % len(pts)]
            n += V(((a.y-b.y)*(a.z+b.z), (a.z-b.z)*(a.x+b.x), (a.x-b.x)*(a.y+b.y)))
        if n.length < 1e-9: return
        n.normalize()
        if uv is None:
            t = Z.cross(n)
            t = V((1,0,0)) if t.length < 1e-4 else t.normalized()
            bt = n.cross(t); tile = MATS[mat]['tile']
            uv = [(p.dot(t)/tile, p.dot(bt)/tile) for p in pts]
        if nor is None: nor = [n]*len(pts)
        else: nor = [(s.xf.to_3x3() @ V(x)).normalized() for x in nor]
        s.f.append((pts, uv, mat, nor))
    def box(s, c, size, mat, bev=0.0, rz=0.0, bottom=False):
        cx, cy, cz = c; hx, hy, hz = (v/2 for v in size)
        old = s.xf; s.xf = old @ Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z')
        if bev > 0:
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
            bmesh.ops.scale(bm, vec=size, verts=bm.verts)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bev, min(size)*.45), segments=1 if s.lite else 2, affect='EDGES', profile=.5)
            bm.normal_update()
            for f in bm.faces:
                if not bottom and f.normal.z < -.99: continue
                s.face([v.co.copy() for v in f.verts], mat)
            bm.free()
        else:
            p = lambda x, y, z: (x*hx, y*hy, z*hz)
            s.face([p(-1,-1,1), p(1,-1,1), p(1,1,1), p(-1,1,1)], mat)
            s.face([p(-1,-1,-1), p(1,-1,-1), p(1,-1,1), p(-1,-1,1)], mat)
            s.face([p(1,1,-1), p(-1,1,-1), p(-1,1,1), p(1,1,1)], mat)
            s.face([p(1,-1,-1), p(1,1,-1), p(1,1,1), p(1,-1,1)], mat)
            s.face([p(-1,1,-1), p(-1,-1,-1), p(-1,-1,1), p(-1,1,1)], mat)
            if bottom: s.face([p(-1,1,-1), p(1,1,-1), p(1,-1,-1), p(-1,-1,-1)], mat)
        s.xf = old
    def cyl(s, p0, p1, r0, mat, seg=10, r1=None, cap=True):
        p0, p1 = V(p0), V(p1); r1 = r0 if r1 is None else r1
        if not s.lite and seg >= 6: seg = max(seg, min(28, int(seg*1.7)))
        ax = (p1-p0).normalized(); u = ax.orthogonal().normalized(); w = ax.cross(u)
        L = (p1-p0).length; tile = MATS[mat]['tile']; circ = max(1, round(6.283*r0/tile))
        for i in range(seg):
            a0, a1 = i/seg*6.28319, (i+1)/seg*6.28319
            d0 = u*math.cos(a0)+w*math.sin(a0); d1 = u*math.cos(a1)+w*math.sin(a1)
            s.face([p0+d0*r0, p0+d1*r0, p1+d1*r1, p1+d0*r1], mat,
                   [(i/seg*circ, 0), ((i+1)/seg*circ, 0), ((i+1)/seg*circ, L/tile), (i/seg*circ, L/tile)], [d0, d1, d1, d0])
            if cap:
                s.face([p1, p1+d0*r1, p1+d1*r1], mat)
    def dome(s, c, r, mat, seg=28, rings=10, hs=1.0, onion=0.12):
        c = V(c)
        def pt(i, j):
            t = j/rings*math.pi/2; a = i/seg*6.28319
            k = 1 + onion*math.sin(min(1, t*2.2)*math.pi*.9)
            d = V((math.cos(t)*math.cos(a)*k, math.cos(t)*math.sin(a)*k, math.sin(t)*hs))
            return c + d*r, V((d.x, d.y, d.z/(hs*hs))).normalized()
        for j in range(rings):
            for i in range(seg):
                q = [pt(i,j), pt(i+1,j), pt(i+1,j+1), pt(i,j+1)]
                if j == rings-1: q = q[:3]
                s.face([x[0] for x in q], mat, nor=[x[1] for x in q])
    def ball(s, c, r, mat, seg=8, rings=5):
        c = V(c)
        if not s.lite and r > .15: seg, rings = max(seg, 14), max(rings, 9)
        for j in range(rings):
            for i in range(seg):
                q = []
                for ii, jj in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
                    t = -math.pi/2 + jj/rings*math.pi; a = ii/seg*6.28319
                    q.append(V((math.cos(t)*math.cos(a), math.cos(t)*math.sin(a), math.sin(t))))
                if j == 0: q = [q[0], q[2], q[3]]
                elif j == rings-1: q = q[:3]
                s.face([c+d*r for d in q], mat, nor=q)
    # ---- arsitektur
    def roof(s, x0, x1, y0, y1, z, h, mat, over=0.7, hip=False, wall=None, thick=0.12, ridge=True):
        X0, X1, Y0, Y1 = x0-over, x1+over, y0-over, y1+over
        cy = (y0+y1)/2; ze = z - over*h/((y1-y0)/2)*0.6
        inset = min((Y1-Y0)/2, (X1-X0)/2-.3) if hip else 0
        r0, r1 = V((X0+inset, cy, z+h)), V((X1-inset, cy, z+h))
        a, b, c, d = V((X0,Y0,ze)), V((X1,Y0,ze)), V((X1,Y1,ze)), V((X0,Y1,ze))
        for tri in ([a,b,r1,r0], [c,d,r0,r1]): s.face(tri, mat)
        if hip:
            s.face([b,c,r1], mat); s.face([d,a,r0], mat)
        elif wall:
            s.face([(x0,y0,z), (x0,cy,z+h-thick), (x0,y1,z)][::-1], wall)
            s.face([(x1,y0,z), (x1,cy,z+h-thick), (x1,y1,z)], wall)
        t = V((0,0,thick))
        edges = [(a,b),(b,c),(c,d),(d,a)] if hip else [(a,b),(b,r1),(r1,c),(c,d),(d,r0),(r0,a)]
        for p, q in edges: s.face([p-t, q-t, q, p], 'kayu')
        s.face([d-t, c-t, b-t, a-t], 'kayu')   # plafon teras
        if ridge:
            tm = 'genteng_tua' if mat.startswith('genteng') else 'logam_gelap'
            s.cyl(r0, r1, .11, tm, 8)
            if hip:
                for p, q in ((a,r0),(d,r0),(b,r1),(c,r1)): s.cyl(p+Z*.02, q+Z*.02, .09, tm, 6)
    def rect(s, x, y, z0, x0, x1, z1, mat, px, face=-1):
        """bidang tegak berisi potongan atlas 2048 (px = x0,y0,x1,y1 piksel)"""
        u0, u1 = (px[0]+1)/2048, (px[2]-1)/2048; v1, v0 = 1-(px[1]+1)/2048, 1-(px[3]-1)/2048
        a, c = (x0, x1) if face < 0 else (x1, x0)
        s.face([(x+a, y, z0), (x+c, y, z0), (x+c, y, z1), (x+a, y, z1)], mat, [(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
    def window(s, x, y, z, w, h, face=-1, frame='kayu', grill=True):
        px = JENDELA[random.randrange(4) if frame == 'kayu' else random.choice((1, 3))]
        s.rect(x, y+face*0.035, z-h/2, -w/2, w/2, z+h/2, 'jendela', px, face)
        yf = y + face*0.06
        for dx in (-w/2, w/2): s.box((x+dx, yf, z), (.07, .1, h+.07), frame)
        for dz in (-h/2, h/2): s.box((x, yf, z+dz), (w+.07, .1, .07), frame)
        s.box((x, y+face*.1, z-h/2-.08), (w+.25, .2, .08), 'beton')
        s.box((x, y+face*.11, z+h/2+.1), (w+.3, .22, .06), 'cat_putih')
    def side_window(s, x, y, z, w, h, face):
        old = s.xf; s.xf = old @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(face*math.pi/2, 4, 'Z')
        s.window(0, 0, z, w, h, -1, grill=False); s.xf = old
    def door(s, x, y, z0=0, w=1.0, h=2.2):
        s.box((x, y-.04, z0+h/2), (w, .08, h), 'kayu', .015)
        for dz in (.55, 1.6): s.box((x, y-.085, z0+dz), (w*.7, .02, .6), 'kayu', .008)
        s.ball((x+w*.33, y-.11, z0+1.05), .045, 'emas', 6, 4)
        for dx in (-w/2-.05, w/2+.05): s.box((x+dx, y-.05, z0+h/2), (.1, .12, h+.1), 'cat_putih')
        s.box((x, y-.05, z0+h+.08), (w+.3, .14, .12), 'cat_putih')
    def sign(s, idx, c, w, h, face=-1):
        x, y, z = c; col, row = idx % 2, idx // 2
        u0, u1 = col*.5, col*.5+.5; v1 = 1-row/20; v0 = 1-(row+1)/20
        s.face([(x-w/2, y, z-h/2), (x+w/2, y, z-h/2), (x+w/2, y, z+h/2), (x-w/2, y, z+h/2)], 'papan', [(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
        s.box((x, y+.05, z), (w+.08, .06, h+.08), 'logam_gelap')
    def shadow(s, w, d, cx=0, cy=0):
        s.face([(cx-w/2-1, cy-d/2-1, .03), (cx+w/2+1, cy-d/2-1, .03), (cx+w/2+1, cy+d/2+1, .03), (cx-w/2-1, cy+d/2+1, .03)],
               'bayang', [(0,0),(1,0),(1,1),(0,1)])
    def fence(s, x0, x1, y, h=1.0, gap=1.4):
        for a, b in ((x0, -gap/2), (gap/2, x1)):
            s.box(((a+b)/2, y, .2), (b-a, .18, .4), 'beton', .02)
            for k in range(int((b-a)/.34)+1):
                s.box((a+k*.34, y, .4+(h-.4)/2), (.04, .04, h-.4), 'logam_gelap')
            s.box(((a+b)/2, y, h-.06), (b-a, .05, .05), 'logam_gelap')
            for e in (a, b): s.box((e, y, h/2+.06), (.24, .24, h+.12), 'cat_putih', .03)
    def pot(s, x, y):
        s.cyl((x,y,0), (x,y,.35), .14, 'genteng_tua', 10, .2)
        for i in range(7):
            a = i*.9; s.card((x+math.cos(a)*.1, y+math.sin(a)*.1, .55), .4, .4, a, 'semak')
    def ac(s, x, y, z):
        s.box((x, y-.18, z), (.8, .3, .55), 'plastik_putih', .03)
        s.cyl((x+.14, y-.34, z), (x+.14, y-.36, z), .2, 'logam_gelap', 14)
    def toren(s, x, y, z):
        for dx in (-.4,.4):
            for dy in (-.4,.4): s.box((x+dx, y+dy, z+.45), (.08,.08,.9), 'logam_gelap')
        s.cyl((x,y,z+.9), (x,y,z+2.0), .58, 'plastik_oranye', 18)
        s.dome((x,y,z+2.0), .58, 'plastik_oranye', 18, 4, .4, 0)
    # ---- vegetasi
    def card(s, c, w, h, yaw, mat, tilt=0.0, center=None):
        c = V(c); r = V((math.cos(yaw), math.sin(yaw), 0))*w/2
        up = V((-math.sin(yaw)*math.sin(tilt), math.cos(yaw)*math.sin(tilt), math.cos(tilt)))*h/2
        pts = [c-r-up, c+r-up, c+r+up, c-r+up]
        if center is None: nor = [V((0,0,1))]*4
        else: nor = [((p-V(center)).normalized() + V((0,0,.35))).normalized() for p in pts]
        s.face(pts, mat, [(0,0),(1,0),(1,1),(0,1)], nor)

def blade(b, base, yaw, length, width, droop, lift, mat, seg=7, fold=.25):
    """pelepah/daun panjang melengkung; U sepanjang tulang daun"""
    d = V((math.cos(yaw), math.sin(yaw), 0)); side = V((-d.y, d.x, 0))
    pts = []
    for i in range(seg+1):
        t = i/seg
        p = V(base) + d*length*t*(1-.15*t*droop) + Z*(length*(lift*t - droop*t*t))
        w = width*(.35 + .65*math.sin(math.pi*min(.92, t*.9+.08)))
        pts.append((p - side*w/2 - Z*w*fold, p, p + side*w/2 - Z*w*fold))
    for i in range(seg):
        a, c = pts[i], pts[i+1]; u0, u1 = i/seg, (i+1)/seg
        b.face([a[0], c[0], c[1], a[1]], mat, [(u0,0),(u1,0),(u1,.5),(u0,.5)], [Z]*4)
        b.face([a[1], c[1], c[2], a[2]], mat, [(u0,.5),(u1,.5),(u1,1),(u0,1)], [Z]*4)

# ================================================================ prefab
P = {}; FOOT = {}
def prefab(name, w, d):
    def deco(fn):
        b = B(); b.lite = name.endswith('_jauh'); random.seed(sum(map(ord, name))); fn(b); P[name] = b; FOOT[name] = (w, d); return fn
    return deco

def house(b, w, d, wall, roofm, hip, style):
    h = 3.1
    b.box((0,0,.2), (w+.3, d+.3, .4), 'beton', .04)
    b.box((0,.6,.4+h/2), (w, d-1.2, h), wall, .025)
    b.roof(-w/2, w/2, -d/2+.6, d/2, .4+h, 1.7 if not hip else 1.8, roofm, .65, hip, wall)
    yf = -d/2+1.2
    # teras + atap teras
    b.box((-w*.22, -d/2+.6, .43), (w*.55, 1.6, .08), 'keramik')
    for x in (-w*.48, -w*.02):
        b.box((x, -d/2+.05, .4+1.3), (.18,.18,2.6), 'cat_putih', .03)
    b.face([(-w*.54,-d/2-.35,2.75), (w*.04,-d/2-.35,2.75), (w*.04,yf,3.25), (-w*.54,yf,3.25)], roofm)
    b.box((-w*.25, -d/2-.33, 2.7), (w*.6, .08, .14), 'kayu')
    b.door(-w*.3, yf, .4)
    b.window(-w*.1, yf, 1.75, 1.0, 1.2)
    b.window(w*.27, yf, 1.75, 1.7 if style % 2 else 1.3, 1.2)
    for s in (-1, 1):
        for y in (-d*.1, d*.27): b.side_window(s*w/2, y, 1.8, 1.0, 1.0, s)
    b.ac(w*.42, yf, 2.9)
    if style % 3 == 0: b.toren(w/2+.8, d*.3, 0)
    if style % 2 == 0:  # parabola
        b.cyl((w*.3, .5, .4+h+.8), (w*.3, .5, .4+h+1.7), .03, 'logam', 6)
        b.cyl((w*.3, .45, .4+h+1.75), (w*.3, .38, .4+h+1.78), .42, 'logam', 16)
    b.pot(w*.05, -d/2+.1); b.pot(w*.45, -d/2+.2)
    b.fence(-w/2-.6, w/2+.6, -d/2-1.3)
    b.shadow(w+.6, d+.6)

for i,(w,d,wm,rm,hip) in enumerate([(7,8,'cat_krem','genteng',False), (8,9,'cat_putih','genteng_tua',True), (6.5,8,'cat_hijau','genteng',True),
        (7.5,8.5,'cat_biru','seng',False), (7,7.5,'cat_pink','genteng_tua',False), (9,9,'cat_kuning','genteng',True), (6,7,'bata','seng_merah',False)]):
    prefab(f'rumah{i}', w+2, d+2.6)(lambda b, a=(w,d,wm,rm,hip,i): house(b, *a))

def ruko(b, floors, wall, units, sig):
    uw = 4.2; w = uw*units; d = 8; fh = 3.2
    for u in range(units):
        x = -w/2 + uw*(u+.5); wm = wall[u % len(wall)]
        b.box((x, .5, fh*floors/2), (uw-.06, d-1, fh*floors), wm, .03)
        unit = (u + sig[0]) % 3; x0 = unit*682
        yf = -d/2+.97
        b.rect(x, yf, 0, -uw/2+.05, uw/2-.05, fh*2, 'fasad', (x0, 0, x0+682, 1024))
        if floors > 2: b.rect(x, yf, fh*2, -uw/2+.05, uw/2-.05, fh*floors, 'fasad', (x0, 30, x0+682, 500))
        for f in range(1, floors):   # lis lantai + AC luar yang menonjol
            b.box((x, -d/2+.88, fh*f+.04), (uw, .26, .12), 'cat_putih', .02)
        b.face([(x-uw/2+.15, -d/2+.15, 2.72), (x+uw/2-.15, -d/2+.15, 2.72), (x+uw/2-.15, -d/2+.96, 3.0), (x-uw/2+.15, -d/2+.96, 3.0)],
               random.choice(['seng','seng_merah','plastik_biru','plastik_hijau']))
        for dx in (-uw/2+.04, uw/2-.04): b.box((x+dx, -d/2+.92, fh*floors/2), (.16, .28, fh*floors), 'cat_putih', .03)
        b.box((x, -d/2+.95, fh*floors+.25), (uw, .34, .5), 'cat_putih', .05)
    b.sign(sig[1 % len(sig)], (0, -d/2+.7, fh*floors+.72), 3.6, .55)
    for f in range(floors):
        for sd in (-1,1):
            for y in (-1.6, 2.0): b.side_window(sd*(w/2-.02), y, fh*f+1.75, 1.2, 1.2, sd)
    b.box((0, .5, fh*floors+.08), (w-.2, d-1.2, .1), 'beton_gelap')
    b.toren(w/2-1.2, 2, fh*floors)
    b.box((0, -d/2+.3, .07), (w, 1.5, .14), 'paving', .03)
    b.shadow(w, d)
prefab('ruko0', 13, 9)(lambda b: ruko(b, 2, ['cat_krem','cat_putih','cat_oranye'], 3, [14,15,17]))
prefab('ruko1', 13, 9)(lambda b: ruko(b, 3, ['cat_abu','cat_putih'], 3, [13,16,18]))
prefab('ruko2', 9, 9)(lambda b: ruko(b, 2, ['cat_biru','cat_kuning'], 2, [12,11]))

def warung(b, sig, tarp):
    b.box((0,.8,1.2), (3.6,1.6,2.4), 'kayu', .02)
    b.box((0,-.3,.55), (3.4,.5,1.1), 'cat_hijau', .03); b.box((0,-.35,1.13), (3.6,.7,.07), 'kayu', .02)
    for x in (-1.75,1.75): b.box((x,-.8,1.2), (.09,.09,2.4), 'kayu')
    b.face([(-2.2,-1.3,2.3), (2.2,-1.3,2.3), (2.2,1.8,2.85), (-2.2,1.8,2.85)], 'seng')
    b.face([(-2.2,-1.75,1.95), (2.2,-1.75,1.95), (2.2,-1.3,2.3), (-2.2,-1.3,2.3)], tarp)
    b.sign(sig, (0,-1.77,2.13), 3.0, .3)
    b.rect(-.85, -.012, 1.16, -.85, .85, 1.84, 'fasad', (0, 1030, 682, 1302))
    b.rect(.85, -.012, 1.16, -.85, .85, 1.84, 'fasad', (0, 1420, 682, 1692))
    for x in (-1.45, -1.2, 1.2, 1.45):   # toples di ujung meja
        b.cyl((x,-.45,1.17), (x,-.45,1.42), .09, random.choice(['plastik_oranye','plastik_merah','plastik_hijau']), 8)
    b.box((0,-1.3,.45), (2.2,.35,.06), 'kayu', .01)
    for x in (-1,1): b.box((x,-1.3,.21), (.08,.3,.42), 'kayu')
    b.shadow(4, 3)
prefab('warung0', 5, 4)(lambda b: warung(b, 11, 'plastik_biru'))
prefab('warung1', 5, 4)(lambda b: warung(b, 12, 'plastik_oranye'))

def arch(b, x, y, z, w, h, mat):
    b.box((x, y, z+(h-w/2)/2), (w, .1, h-w/2), mat)
    n = 12; c = V((x, y-.05, z+h-w/2))
    for i in range(n):
        a0, a1 = math.pi*i/n, math.pi*(i+1)/n
        p0 = c + V((math.cos(a0)*w/2, 0, math.sin(a0)*w/2)); p1 = c + V((math.cos(a1)*w/2, 0, math.sin(a1)*w/2))
        b.face([c, p0, p1], mat); b.cyl(p0, p1, .09, 'cat_putih', 6, cap=False)
    for s in (-1,1): b.cyl((x+s*w/2,y-.05,z), (x+s*w/2,y-.05,z+h-w/2), .09, 'cat_putih', 6)

def masjid(b, big):
    w, d, h = (14, 13, 5.6) if big else (7.5, 8, 3.6)
    b.box((0,0,.3), (w+2.4, d+3, .6), 'keramik', .06)
    b.box((0,.6,.6+h/2), (w, d-1.2, h), 'cat_putih', .05)
    b.box((0,.6,.6+h+.2), (w+.5, d-.7, .4), 'cat_hijau', .08)
    n = 5 if big else 3
    for i in range(n):
        x = -w/2 + w/n*(i+.5)
        arch(b, x, -d/2+1.18, .6, w/n*.62, h*.72, 'kayu' if i == n//2 else 'kaca')
    for i in range(n+1):
        x = -w/2 + w/n*i
        b.cyl((x,-d/2-.4,.6), (x,-d/2-.4,h), .2, 'cat_putih', 16); b.box((x,-d/2-.4,h+.08), (.55,.55,.2), 'cat_krem', .04)
    b.box((0,-d/2+.3,h+.45), (w+.6, 2.2, .5), 'cat_putih', .08)
    for s in (-1,1):
        for k in range(3):
            old = b.xf; b.xf = old @ Matrix.Translation((s*w/2, -d/2+3.2+k*(d-4.6)/2.4, 0)) @ Matrix.Rotation(s*math.pi/2, 4, 'Z')
            arch(b, 0, -.05, 1.2, 1.3, h*.6, 'kaca'); b.xf = old
    r = w*.27 if big else w*.3; z = .6+h+.4
    b.cyl((0,.6,z), (0,.6,z+1.1), r*1.05, 'cat_krem', 32)
    b.dome((0,.6,z+1.1), r, 'kubah', 36, 14, 1.05)
    b.cyl((0,.6,z+1.1+r*1.0), (0,.6,z+1.1+r*1.05+1.2), .07, 'emas', 8); b.ball((0,.6,z+1.1+r*1.05+.5), .22, 'emas', 10, 6)
    if big:
        for sx in (-1,1):
            for sy in (-1,1): b.dome((sx*w*.38, .6+sy*d*.3, z), 1.2, 'kubah', 18, 8)
    for sx in ((-1,1) if big else (1,)):
        x = sx*(w/2+1.2); mh = 17 if big else 9
        b.cyl((x,-d/2+1,0), (x,-d/2+1,mh), .75 if big else .45, 'cat_putih', 16, .6 if big else .38)
        for zz in (mh*.6, mh*.98): b.cyl((x,-d/2+1,zz), (x,-d/2+1,zz+.25), 1.15 if big else .75, 'cat_hijau', 16)
        for k in range(8):
            a = k*.785; b.cyl((x+math.cos(a)*.6,-d/2+1+math.sin(a)*.6,mh+.2), (x+math.cos(a)*.6,-d/2+1+math.sin(a)*.6,mh+1.6), .08, 'cat_putih', 6)
        b.dome((x,-d/2+1,mh+1.6), .85 if big else .55, 'kubah', 20, 9)
        b.cyl((x,-d/2+1,mh+2.3), (x,-d/2+1,mh+3.2), .05, 'emas', 6)
    b.shadow(w+3, d+3)
prefab('masjid', 19, 16)(lambda b: masjid(b, True))
prefab('musala', 11, 11)(lambda b: masjid(b, False))

def block(b, w, d, floors, wall, roofm, corridor=True, fh=3.2, hip=True):
    H = fh*floors
    b.box((0,.0,.25), (w+1, d+1, .5), 'beton', .05)
    b.box((0,.9,.5+H/2), (w, d-1.8, H), wall, .03)
    bays = max(3, int(w/3.4)); bw = w/bays
    for f in range(floors):
        z = .5 + f*fh
        for i in range(bays):
            x = -w/2 + bw*(i+.5)
            if i % 3 == 1 and f == 0: b.door(x, -d/2+1.8, .5, 1.1, 2.3)
            else: b.window(x, -d/2+1.8, z+1.7, bw*.68, 1.4, frame='cat_putih', grill=False)
            b.window(x, d/2+.0, z+1.7, bw*.6, 1.3, face=1, frame='cat_putih', grill=False)
        if corridor:
            b.box((0, -d/2+.9, z+fh-.1), (w+.2, 1.9, .2), 'cat_putih', .03)
            for i in range(bays+1): b.box((-w/2+bw*i, -d/2+.15, z+fh/2), (.24,.24,fh), 'cat_krem', .04)
            if f > 0:
                b.box((0, -d/2+.1, z+.95), (w, .08, .08), 'logam_gelap')
                for k in range(int(w/.35)): b.box((-w/2+k*.35, -d/2+.1, z+.5), (.04,.04,.9), 'logam_gelap')
        for s in (-1,1): b.side_window(s*w/2, .9, z+1.7, 1.6, 1.3, s)
    if hip: b.roof(-w/2, w/2, -d/2, d/2, .5+H, min(3.2, d*.3), roofm, .7, True)
    else:
        b.box((0,0,.5+H+.3), (w+.3, d+.3, .6), 'cat_putih', .08)
        for i in range(3): b.box((-w*.3+i*w*.3, 1, .5+H+1), (2.2,1.6,.9), 'logam', .1)
    b.shadow(w+1, d+1)

def flag(b, x, y):
    b.cyl((x,y,0), (x,y,8), .06, 'logam', 8); b.ball((x,y,8.05), .1, 'emas', 8, 5)
    for z, m in ((7.6, 'plastik_merah'), (7.15, 'plastik_putih')):
        for i in range(6):
            x0, x1 = x+i*.25, x+(i+1)*.25; y0, y1 = y+math.sin(i*1.1)*.1, y+math.sin((i+1)*1.1)*.1
            b.face([(x0,y0,z-.22), (x1,y1,z-.22), (x1,y1,z+.23), (x0,y0,z+.23)], m)

prefab('sekolah', 24, 18)(lambda b: (block(b, 22, 8, 2, 'cat_putih', 'genteng'), flag(b, 0, -7.5), b.fence(-12, 12, -9, 1.4, 4),
    b.face([(-11,-9,.02),(11,-9,.02),(11,-4.5,.02),(-11,-4.5,.02)], 'paving')))
prefab('rs', 24, 15)(lambda b: (block(b, 20, 10, 3, 'cat_putih', 'genteng_biru', False, 3.4, False),
    b.box((0,-7.2,3.4), (8, 5, .35), 'cat_putih', .1), [b.cyl((x,-9.3,0), (x,-9.3,3.3), .22, 'logam', 14) for x in (-3.6,3.6)],
    b.box((0,-4.2,9), (.6,.12,1.9), 'plastik_merah', .03), b.box((0,-4.22,9), (1.9,.12,.6), 'plastik_merah', .03),
    b.box((0,-9.75,3.45), (5,.1,.7), 'plastik_merah', .03)))
prefab('toserba', 27, 18)(lambda b: (block(b, 24, 13, 3, 'cat_oranye', 'seng', False, 3.6, False),
    b.box((0,-4.9,2.2), (18,.12,3.2), 'kaca'), [b.box((-9+i*2.25,-4.98,2.2), (.1,.1,3.2), 'logam') for i in range(9)],
    b.box((0,-5.8,4.1), (22,2,.3), 'plastik_merah', .08), b.sign(39, (0,-4.85,9), 9, 1.2)))
prefab('universitas', 34, 18)(lambda b: (block(b, 30, 11, 3, 'cat_krem', 'genteng_tua'), flag(b, -6, -9),
    b.box((0,-6.4,4.6), (8,2,.6), 'cat_putih', .1), [b.cyl((x,-7.1,0), (x,-7.1,4.4), .35, 'cat_putih', 18) for x in (-3.4,-1.2,1.2,3.4)]))
prefab('hotel', 22, 14)(lambda b: (block(b, 18, 11, 5, 'cat_abu', 'genteng_tua'), b.box((0,-6,3.6), (6,3,.3), 'kayu', .08)))

def joglo(b):
    b.box((0,0,.45), (20, 13, .9), 'bata', .06)
    for i in range(7):
        for y in (-5.6, 5.6): b.box((-9+i*3, y, 2.6), (.3,.3,3.4), 'kayu', .05)
    b.box((0,.5,2.5), (15, 8, 3.2), 'cat_krem', .04)
    for x in (-5,-2,2,5): b.window(x, -3.5, 2.5, 1.5, 1.8)
    b.door(0, -3.5, .9, 1.7, 2.5)
    b.roof(-9.2, 9.2, -5.8, 5.8, 4.3, 1.9, 'genteng_tua', 1.3, True)
    b.box((0,0,6.1), (7, 3.6, 1.2), 'kayu', .05)
    b.roof(-3.6, 3.6, -1.9, 1.9, 6.7, 3.0, 'genteng_tua', .8, True)
    b.shadow(20, 13)
prefab('museum', 23, 16)(joglo)

def spbu(b):
    b.face([(-11,-9,.04), (11,-9,.04), (11,8,.04), (-11,8,.04)], 'beton_gelap')
    for x in (-6, 0, 6):
        b.cyl((x,-2,0), (x,-2,5), .25, 'plastik_putih', 16)
        b.box((x,-2,.12), (1.4,3.8,.24), 'beton', .06)
        for y in (-3.3,-.7):
            b.box((x,y,1.05), (.85,.55,1.65), 'plastik_merah', .08); b.box((x,y-.285,1.45), (.6,.03,.35), 'kaca')
            b.box((x,y,1.95), (.92,.62,.18), 'plastik_putih', .05)
            for s in (-1,1):
                prev = V((x+s*.43, y, 1.5))
                for k in range(1,9):
                    t = k/8; q = V((x+s*(.43+.35*math.sin(t*3.14)), y, 1.5-1.0*math.sin(t*3.14)+.1*t)); b.cyl(prev, q, .025, 'karet', 6, cap=False); prev = q
    b.box((0,-2,5.45), (19, 9, .9), 'plastik_putih', .12)
    for y in (-6.52, 2.52):
        b.box((0,y,5.45), (19,.06,.34), 'plastik_merah'); b.sign(9, (0, y-.05 if y < 0 else y+.05, 5.45), 4.6, .66)
    for x in (-6,0,6): b.box((x,-2,4.98), (1.2,1.2,.04), 'plastik_kuning')
    b.box((0,6,1.9), (10, 3.6, 3.8), 'cat_putih', .06); b.box((0,4.18,1.6), (7,.06,2.6), 'kaca')
    for i in range(6): b.box((-3.5+i*1.4,4.14,1.6), (.07,.08,2.6), 'logam')
    b.box((0,6,3.95), (10.4,4,.3), 'plastik_merah', .06)
    b.box((9.8,-8,3.2), (1.6,.5,6.4), 'plastik_merah', .14)
    for z, m in ((5.3,'plastik_putih'), (4.2,'plastik_hijau'), (3.3,'plastik_biru'), (2.4,'plastik_kuning')):
        b.box((9.8,-8.28,z), (1.3,.05,.6), m, .02)
    b.shadow(19, 9, 0, -2); b.shadow(10, 4, 0, 6)
prefab('spbu', 23, 18)(spbu)

def train_car(b, x, y, col):
    b.box((x,y,2.55), (16, 2.9, 2.9), 'plastik_putih', .45)
    b.box((x,y,4.08), (15, 2.3, .3), 'logam', .12)
    for s in (-1,1):
        b.box((x, y+s*1.455, 1.75), (15.8,.03,.35), col); b.box((x, y+s*1.455, 3.62), (15.8,.03,.14), col)
        for i in range(9): b.box((x-6.8+i*1.7, y+s*1.46, 2.85), (1.15,.03,.9), 'kaca', 0)
    for bx in (-5.4, 5.4):
        b.box((x+bx, y, .95), (3, 2.2, .4), 'logam_gelap', .08)
        for wx in (-.9,.9):
            for s in (-1,1): b.cyl((x+bx+wx, y+s*.62, .62), (x+bx+wx, y+s*.82, .62), .46, 'logam_gelap', 16)

def stasiun(b, sig=None):
    b.box((0,-1,.4), (40, 4, .8), 'beton', .08)
    b.box((0,-2.9,.82), (40, .25, .05), 'marka_kuning')
    for i in range(9):
        x = -18+i*4.5
        b.box((x,-.5,2.6), (.22,.22,3.6), 'logam_gelap', .03)
        for s in (-1,1): b.cyl((x,-.5,3.6), (x,-.5+s*1.3,4.4), .06, 'logam_gelap', 6)
    b.face([(-19,-3,4.25),(19,-3,4.25),(19,-.5,4.75),(-19,-.5,4.75)], 'seng')
    b.face([(-19,-.5,4.75),(19,-.5,4.75),(19,2,4.25),(-19,2,4.25)], 'seng')
    old = b.xf; b.xf = old @ Matrix.Translation((0,5.2,0)); block(b, 18, 6, 1, 'cat_krem', 'genteng', False, 3.8); b.xf = old
    if sig is not None: b.sign(sig, (0, -2.95, 4.0), 7, .75)
    b.box((0,-5.2,.08), (44, 3, .16), 'kerikil')
    for s in (-.72,.72): b.box((0,-5.2+s,.32), (44,.08,.14), 'logam')
    for i in range(62): b.box((-21.6+i*.71, -5.2, .2), (.24, 2.4, .1), 'kayu')
    train_car(b, -4, -5.2, 'plastik_oranye')
    b.shadow(40, 9, 0, -1)
prefab('stasiun', 45, 18)(stasiun)
prefab('stasiun_pwk', 45, 18)(lambda b: stasiun(b, 18))
prefab('stasiun_cbg', 45, 18)(lambda b: stasiun(b, 19))

def pasar(b):
    b.face([(-15,-9,.03),(15,-9,.03),(15,9,.03),(-15,9,.03)], 'beton_gelap')
    for y0, rm in ((-1.5, 'seng'), (4, 'seng_merah')):
        for i in range(8):
            for y in (y0, y0+4): b.box((-14+i*4, y, 1.6), (.16,.16,3.2), 'kayu')
        b.roof(-14, 14, y0, y0+4, 3.2, 1.0, rm, .5, False, 'kayu', .08)
    fruits = ['plastik_merah','plastik_kuning','plastik_hijau','plastik_oranye']
    for i in range(12):
        x = -13+i*2.35
        for y in (-3.0, 2.6):
            b.box((x,y,.85), (1.7,1.0,.1), 'kayu', .02)
            for dx in (-.7,.7): b.box((x+dx,y,.4), (.1,.8,.8), 'kayu')
            fm = random.choice(fruits)
            for k in range(14):
                b.ball((x-.6+(k % 5)*.3+random.uniform(-.04,.04), y-.28+(k//5)*.27, 1.0), .12, fm, 7, 4)
    for i in range(6):
        x = -12+i*4.8; um = random.choice(['plastik_merah','plastik_biru','plastik_hijau','plastik_kuning'])
        b.cyl((x,-6.5,0), (x,-6.5,2.5), .04, 'logam', 6)
        for k in range(10):
            a0, a1 = k*.6283, (k+1)*.6283
            b.face([(x+math.cos(a0)*1.5,-6.5+math.sin(a0)*1.5,2.15), (x+math.cos(a1)*1.5,-6.5+math.sin(a1)*1.5,2.15), (x,-6.5,2.7)], um if k % 2 else 'plastik_putih')
        b.box((x,-6.5,.5), (1.4,.9,1.0), 'kayu', .03)
        for k in range(8): b.ball((x-.45+(k%4)*.3, -6.7+(k//4)*.35, 1.1), .13, random.choice(fruits), 7, 4)
    b.sign(10, (0,-2.05,3.1), 8, .8)
    b.shadow(29, 10, 0, 2.5)
prefab('pasar', 31, 20)(pasar)

def terminal(b):
    b.face([(-15,-9,.03),(15,-9,.03),(15,9,.03),(-15,9,.03)], 'beton_gelap')
    for i in range(6):
        for y in (2,6): b.cyl((-12.5+i*5,y,0), (-12.5+i*5,y,4), .15, 'logam', 10)
    b.roof(-13,13,1,7,4,1.2,'seng_merah',.8,True)
    for k, col in ((-8,'plastik_hijau'), (6,'plastik_biru')):
        b.box((k,-4,1.75), (9,2.5,2.5), 'plastik_putih', .45); b.box((k,-4,1.0), (9.04,2.54,.5), col, .1)
        for s in (-1,1): b.box((k,-4+s*1.26,2.2), (7.8,.02,.85), 'kaca')
        b.box((k-4.5,-4,2.1), (.04,2.1,1.1), 'kaca')
        for wx in (-3,3):
            for s in (-1,1): b.cyl((k+wx,-4+s*1.0,.52), (k+wx,-4+s*1.32,.52), .52, 'karet', 18)
    b.shadow(28, 14)
prefab('terminal', 31, 19)(terminal)

def toll(b):
    b.face([(-13,-7,.04),(13,-7,.04),(13,7,.04),(-13,7,.04)], 'aspal')
    for i in range(5):
        x = -10+i*5
        b.box((x,0,.15), (1.3,6,.3), 'beton', .08)
        b.box((x,0,1.5), (1.1,2.2,2.4), 'plastik_biru', .12); b.box((x,0,1.95), (1.13,2.23,.9), 'kaca')
        b.cyl((x,2.4,0), (x,2.4,5.4), .18, 'logam', 12)
        b.box((x+.65,-2.2,1.05), (.2,.2,1.5), 'logam_gelap')
        for k in range(6): b.box((x+1.0+k*.45,-2.2,1.65), (.45,.08,.12), 'plastik_merah' if k%2 else 'plastik_putih')
    b.box((0,0,6), (25,8,1.2), 'plastik_putih', .2)
    b.box((0,-4.03,5.6), (25,.06,.3), 'plastik_biru')
    b.sign(7, (0,-4.08,6.2), 11, .85)
    b.shadow(25, 8)
prefab('tol_cikampek', 27, 16)(toll)
prefab('tol_jatiluhur', 27, 16)(lambda b: (toll(b), b.sign(8, (0,-4.14,6.2), 11, .85)))

def flyover(b):
    for x in range(-42, 42, 6):
        zz = lambda xx: 7.0 if abs(xx) <= 18 else 7.0 - (abs(xx)-18)*.27
        z0, z1 = zz(x), zz(x+6)
        ang = math.atan2(z1-z0, 6)
        old = b.xf; b.xf = old @ Matrix.Translation((x+3, 0, (z0+z1)/2)) @ Matrix.Rotation(-ang, 4, 'Y')
        L = 6/math.cos(ang)+.05
        b.box((0,0,0), (L, 9, .8), 'beton', 0, 0, True)
        b.face([(-L/2,-4,.42),(L/2,-4,.42),(L/2,4,.42),(-L/2,4,.42)], 'aspal')
        for s in (-1,1):
            b.box((0,s*4.35,.95), (L,.35,1.1), 'beton', .06); b.box((0,s*4.35,1.75), (L,.08,.08), 'logam')
            for k in (-2,0,2): b.box((k,s*4.35,1.62), (.08,.08,.3), 'logam')
        b.xf = old
    for x in (-26,-14,14,26):
        h = 6.6 if abs(x) <= 18 else 6.6-(abs(x)-18)*.27
        b.cyl((x,0,0), (x,0,h-.7), .85, 'beton', 24); b.box((x,0,h-.45), (2.4,8,.7), 'beton', .15)
        b.cyl((x,0,0), (x,0,1.2), .9, 'marka_kuning', 24, cap=False)
    b.sign(4, (0,-4.56,6.95), 8, .75)
    b.shadow(84, 9)
prefab('flyover', 84, 10)(flyover)

def gapura(b, sig):
    for s in (-1,1):
        x = s*10
        for i,(w,h,m) in enumerate([(2.8,1.0,'bata'), (2.2,3.4,'bata'), (2.6,.4,'cat_krem'), (1.8,2.0,'bata'), (2.3,.4,'cat_krem')]):
            z = sum(v for v in [1.0,3.4,.4,2.0,.4][:i])
            b.box((x,0,z+h/2), (w,w*.8,h), m, .08)
        b.roof(x-.9, x+.9, -.8, .8, 7.2, 1.6, 'genteng_tua', .5, True)
        b.cyl((x,0,8.8), (x,0,9.7), .12, 'emas', 10, .02)
    b.box((0,0,6.5), (19, .7, .5), 'kayu', .08); b.box((0,0,8.1), (19,.7,.3), 'kayu', .08)
    b.sign(sig, (0,-.38,7.3), 14, 1.3); b.sign(sig, (0,.38,7.3), 14, 1.3, 1)
prefab('gapura_finish', 23, 4)(lambda b: gapura(b, 6))
prefab('gapura_selamat', 23, 4)(lambda b: gapura(b, 3))

def roadsign(b, i):
    for x in (-1.6,1.6): b.cyl((x,.1,0), (x,.1,3.2), .08, 'logam', 8)
    b.sign(i, (0,0,3.1), 4.2, .9)
for i in [0,1,2,4,5]: prefab(f'papan{i}', 5, 1)(lambda b, i=i: roadsign(b, i))
# papan nama POI dari katalog OSM
for i in range(20, 40): prefab(f'papan{i}', 4, 1)(lambda b, i=i: ([b.cyl((x,.1,0), (x,.1,2.0), .05, 'logam', 6) for x in (-1.1,1.1)], b.sign(i, (0,0,2.0), 3.2, .55)))

# ---------------- vegetasi
def tree(b, H, R, mat, n):
    base = V((0,0,0)); top = V((random.uniform(-.3,.3), random.uniform(-.3,.3), H*.55))
    mid = base.lerp(top,.5) + V((random.uniform(-.25,.25), random.uniform(-.25,.25), 0))
    b.cyl(base, mid, H*.045, 'kulit', 10, H*.035, False); b.cyl(mid, top, H*.035, 'kulit', 10, H*.022)
    if not b.lite:
        for k in range(5):
            a = k*1.256+random.random()*.4
            b.cyl((math.cos(a)*H*.02, math.sin(a)*H*.02, H*.07), (math.cos(a)*H*.085, math.sin(a)*H*.085, 0), H*.018, 'kulit', 5, H*.006, False)
    cen = V((top.x, top.y, H*.72))
    for k in range(6 if b.lite else 9):
        a = k*1.05+random.random(); e = cen + V((math.cos(a)*R*.65, math.sin(a)*R*.65, random.uniform(-.5,1.0)))
        st = top - V((0,0,random.random()*H*.12)); m2 = st.lerp(e, .55) + V((0,0,random.uniform(.1,.5)))
        b.cyl(st, m2, H*.016, 'kulit', 6, H*.009, False); b.cyl(m2, e, H*.009, 'kulit', 6, .02, False)
    total = n if b.lite else int(n*1.6)
    sz = R*.66 if b.lite else R*.56
    for i in range(total):
        while True:
            d = V((random.uniform(-1,1), random.uniform(-1,1), random.uniform(-1,1)))
            if .25 < d.length < 1: break
        p = cen + V((d.x*R, d.y*R, d.z*H*.27))
        b.card(p, sz, sz, random.random()*6.28, mat, random.uniform(-1.2,1.2), cen)
    b.face([(-R,-R,.035),(R,-R,.035),(R,R,.035),(-R,R,.035)], 'bayang', [(0,0),(1,0),(1,1),(0,1)])
prefab('pohon0', 7, 7)(lambda b: tree(b, 9, 3.6, 'daun', 130))
prefab('pohon1', 6, 6)(lambda b: tree(b, 7, 2.8, 'semak', 110))
prefab('pohon2', 8, 8)(lambda b: tree(b, 12, 4.2, 'daun', 150))

def palm(b, H, bend):
    prev = V((0,0,0))
    for i in range(1,9):
        t = i/8; p = V((bend*t*t, bend*.3*t*t, H*t))
        b.cyl(prev, p, .24-.1*(i-1)/8, 'kulit_kelapa', 12, .24-.1*i/8, i == 8); prev = p
    for k in range(13):
        a = k*2.4 + random.random()*.3; lift = .75 - (k % 4)*.27
        blade(b, prev, a, random.uniform(3.6,4.6), 1.5, random.uniform(.55,.85), lift, 'pelepah', 6, .18)
    for k in range(6):
        a = k*1.05; b.ball(prev+V((math.cos(a)*.3, math.sin(a)*.3, -.3)), .19, 'plastik_hijau', 6, 4)
    b.face([(-2,-2,.035),(2,-2,.035),(2,2,.035),(-2,2,.035)], 'bayang', [(0,0),(1,0),(1,1),(0,1)])
prefab('kelapa0', 5, 5)(lambda b: palm(b, 9.5, 1.4))
prefab('kelapa1', 5, 5)(lambda b: palm(b, 12, -2.0))

def banana(b):
    for s in range(3):
        o = V((random.uniform(-.8,.8), random.uniform(-.8,.8), 0)); h = random.uniform(1.8,2.8)
        b.cyl(o, o+V((0,0,h)), .13, 'plastik_hijau', 9, .07)
        for k in range(6):
            blade(b, o+V((0,0,h-.2)), k*1.1+random.random(), random.uniform(1.6,2.3), .75, random.uniform(.3,.7), random.uniform(.6,1.1), 'pisang', 6, .15)
prefab('pisang', 3.5, 3.5)(banana)
prefab('semak', 2.5, 2.5)(lambda b: [b.card((random.uniform(-.8,.8), random.uniform(-.8,.8), random.uniform(.35,.8)), 1.3, 1.1, random.random()*6.28, 'semak', random.uniform(-.6,.6), (0,0,0)) for i in range(16)])
prefab('ilalang', 4, 4)(lambda b: [b.card((random.uniform(-2,2), random.uniform(-2,2), .35), 1.6, .75, random.random()*6.28, 'ilalang') for i in range(14)])

def sawah(b):
    b.face([(-10,-10,.03),(10,-10,.03),(10,10,.03),(-10,10,.03)], 'lumpur')
    for i in range(8):
        for j in range(13):
            x, y = -8.6+i*2.45, -9+j*1.5
            b.card((x+random.uniform(-.2,.2), y, .36), 2.6, .74, random.uniform(-.12,.12), 'padi', random.uniform(-.5,.5))
    for s in (-1,1):
        b.box((0,s*10,.12), (20.4,.5,.24), 'tanah', .1); b.box((s*10,0,.12), (.5,20,.24), 'tanah', .1)
prefab('sawah', 20.4, 20.4)(sawah)

# ---------------- perabot jalan & kendaraan
def pole(b):
    b.cyl((0,0,0), (0,0,9.5), .19, 'beton', 12, .12)
    for z in (9.3, 8.6):
        b.box((0,0,z), (1.5,.1,.1), 'logam_gelap')
        for x in (-.65,-.25,.25,.65):
            b.cyl((x,0,z+.05), (x,0,z+.18), .045, 'plastik_putih', 6)
            prev = V((x,0,z+.18))
            for k in range(1,9):   # kabel kendur ke tiang berikutnya (+Y 32 m)
                t = k/8; q = V((x, 32*t, z+.18 - 2.6*t*(1-t)))
                b.cyl(prev, q, .014, 'karet', 3, cap=False); prev = q
    b.cyl((.0,.25,7.2), (0,.25,8.0), .28, 'logam', 12)
prefab('tiang', 1, 1)(pole)
def lamp(b):
    b.cyl((0,0,0), (0,0,8), .14, 'logam', 12, .09)
    prev = V((0,0,8))
    for k in range(1,7):
        a = k/6*1.45; q = V((0, -2.2*(1-math.cos(a)), 8+.9*math.sin(a))); b.cyl(prev, q, .07, 'logam', 8, cap=False); prev = q
    b.box((prev.x, prev.y-.25, prev.z), (.35,.75,.18), 'logam_gelap', .08); b.box((prev.x, prev.y-.3, prev.z-.1), (.24,.5,.03), 'plastik_putih')
prefab('lampu', 1, 1)(lamp)

# bodi mengikuti siluet foto samping; foto depan/belakang/samping ditempel sebagai livery
def uvp(rect, size, px, py):
    return ((rect[0] + min(max(px/size[0], .002), .998)*(rect[2]-rect[0]))/2048,
            1 - (rect[1] + min(max(py/size[1], .002), .998)*(rect[3]-rect[1]))/2048)

def loft(b, prof, size, ground, sc, sill, width, rectA, rectB, mat, roof_px, front=None, rear=None, paint=None):
    X = lambda px: (size[0]/2 - px)*sc
    Zz = lambda py: (ground - py)*sc
    pts = [prof[0]]
    for (a, c), (d, e) in zip(prof, prof[1:]):
        n = max(1, int(math.hypot(d-a, e-c)/90))
        pts += [(a+(d-a)*i/n, c+(e-c)*i/n) for i in range(1, n+1)]
    hw = width/2; top_z = Zz(min(p[1] for p in pts)); zs = Zz(sill)
    def ch(py): return min(.13, max(.02, (Zz(py)-zs)*.18))
    def cap_uv(rect, y, z, sgn):
        u = (y/width + .5) if sgn > 0 else (.5 - y/width)
        return ((rect[0]+1 + u*(rect[2]-rect[0]-2))/2048, 1-(rect[1]+1 + (top_z-z)/(top_z-zs)*(rect[3]-rect[1]-2))/2048)
    def roof_uv(i, j): return uvp(rectA, size, roof_px[0] + i*60, roof_px[1] + j*12)
    for (p0, q0), (p1, q1) in zip(pts, pts[1:]):
        c0, c1 = ch(q0), ch(q1); z0, z1 = Zz(q0), Zz(q1); x0, x1 = X(p0), X(p1)
        for sd, rect in ((1, rectA), (-1, rectB)):   # +Y = foto asli, -Y = tulisan dibalik
            y = sd*hw; yi = sd*(hw - .10)
            b.face([(x0,y,zs), (x1,y,zs), (x1,y,z1-c1), (x0,y,z0-c0)], mat,
                   [uvp(rect,size,p0,sill), uvp(rect,size,p1,sill), uvp(rect,size,p1,q1+c1/sc+9), uvp(rect,size,p0,q0+c0/sc+9)])
            b.face([(x0,y,z0-c0), (x1,y,z1-c1), (x1,yi,z1), (x0,yi,z0)], mat,
                   [uvp(rect,size,p0,q0+c0/sc+9), uvp(rect,size,p1,q1+c1/sc+9), uvp(rect,size,p1,q1+22), uvp(rect,size,p0,q0+22)],
                   [V((0,sd,0)), V((0,sd,0)), V((0,sd*.4,1)), V((0,sd*.4,1))])
            if abs(q1-q0) > .8*abs(p1-p0) and size[1] > 1100 and p0 < size[0]*.3:   # pilar depan angkot: cat polos
                pts_, uv_, m_, n_ = b.f[-1]; b.f[-1] = (pts_, [roof_uv(0,0), roof_uv(1,0), roof_uv(1,1), roof_uv(0,1)], m_, n_)
        yi = hw - .10
        quad = [(x0,-yi,z0), (x0,yi,z0), (x1,yi,z1), (x1,-yi,z1)]
        steep = abs(q1-q0) > .8*abs(p1-p0)
        if steep and front and p0 < size[0]*.25: b.face(quad, mat, [cap_uv(front, v[1], v[2], 1) for v in quad])
        elif steep and rear and p0 > size[0]*.75: b.face(quad, mat, [cap_uv(rear, v[1], v[2], -1) for v in quad])
        else: b.face(quad, mat, [roof_uv(0,0), roof_uv(0,1), roof_uv(1,1), roof_uv(1,0)])
    for (px, py), sgn, rect in ((pts[0], 1, front), (pts[-1], -1, rear)):
        x = X(px); c = ch(py); z = Zz(py)
        q = [(x,-hw,zs), (x,hw,zs), (x,hw,z-c), (x,hw-.10,z), (x,-hw+.10,z), (x,-hw,z-c)]
        if rect: b.face(q, mat, [cap_uv(rect, v[1], v[2], sgn) for v in q], [V((sgn,0,0))]*6)
        else: b.face(q, paint or mat, None if paint else [roof_uv(0,0), roof_uv(1,0), roof_uv(1,1), roof_uv(.7,1), roof_uv(.3,1), roof_uv(0,1)], [V((sgn,0,0))]*6)
    b.face([(X(pts[0][0]),-hw,zs), (X(pts[-1][0]),-hw,zs), (X(pts[-1][0]),hw,zs), (X(pts[0][0]),hw,zs)], 'gelap')

def wheel(b, x, y, r, wid, k, mat='kendaraan'):
    sd = 1 if y > 0 else -1
    b.cyl((x, y-sd*wid, r), (x, y, r), r*.97, 'karet', 18, cap=False)
    n = 28; cu, cv = (k*200+100)/2048, 1-1948/2048; ru = 98/2048
    for i in range(n):
        a0, a1 = i/n*6.28319, (i+1)/n*6.28319
        pts = [(x, y+sd*.012, r), (x+math.cos(a0)*r, y, r+math.sin(a0)*r), (x+math.cos(a1)*r, y, r+math.sin(a1)*r)]
        u = [(cu, cv)] + [(cu - sd*math.cos(a)*ru, cv + math.sin(a)*ru) for a in (a0, a1)]
        b.face(pts, mat, u, [V((0,sd,0))]*3)
    b.cyl((x, -y*.0+y-sd*wid, r), (x, y-sd*(wid+.02), r), r*.5, 'gelap', 12)

def fender(b, x, y, r, z0):
    """bibir spatbor lengkung di atas roda"""
    n = 10
    for i in range(n):
        a0, a1 = math.pi*i/n, math.pi*(i+1)/n
        b.cyl((x+math.cos(a0)*r, y, z0+math.sin(a0)*r), (x+math.cos(a1)*r, y, z0+math.sin(a1)*r), .035, 'karet', 6, cap=False)

def angkot(b, mat):
    size = (2249, 1157); ground = 1157; sc = .00185; W = 1.66
    A, Bm = (0,0,1024,527), (1024,0,2048,527); front = (0,1306,512,1846)
    prof = [(4,790),(40,615),(130,480),(200,362),(300,205),(400,132),(565,88),(800,68),(1400,60),(1950,62),(2060,75),(2120,130),(2175,310),(2215,520),(2238,720),(2245,900)]
    loft(b, prof, size, ground, sc, 940, W, A, Bm, mat, (1100,100), front=front)
    X = lambda px: (size[0]/2-px)*sc; Zz = lambda py: (ground-py)*sc
    for px in (504, 1702):
        for sd in (-1,1): wheel(b, X(px), sd*(W/2+.02), 175*sc, .2, 0, mat); fender(b, X(px), sd*(W/2+.015), 200*sc, Zz(990))
    for sd in (-1,1):
        b.cyl((X(190), sd*W/2, Zz(380)), (X(160), sd*(W/2+.17), Zz(350)), .016, 'karet', 6)
        b.box((X(155), sd*(W/2+.19), Zz(330)), (.07,.07,.24), 'karet', .03)
        b.box((X(2244), sd*.66, Zz(620)), (.04,.14,.3), 'plastik_merah', .015)
    b.box((X(2247), 0, Zz(360)), (.02, 1.1, .46), 'kaca')
    b.box((X(2249), 0, Zz(840)), (.14, W*.98, .2), 'logam_gelap', .06)
    b.box((X(20), 0, Zz(850)), (.1, W*.98, .2), 'plastik_biru' if mat == 'kendaraan' else 'plastik_hijau', .05)
    b.box((X(785), 0, Zz(30)), (.16, .5, .13), 'plastik_putih', .04)
    b.shadow(4.0, 1.4)
prefab('angkot', 4.8, 2)(lambda b: angkot(b, 'kendaraan'))
prefab('angkot2', 4.8, 2)(lambda b: angkot(b, 'kendaraan_hijau'))

def truk(b):
    size = (2424, 1028); ground = 1028; sc = .0029; mat = 'kendaraan'
    A, Bm = (0,528,1024,962), (1024,528,2048,962)
    X = lambda px: (size[0]/2-px)*sc; Zz = lambda py: (ground-py)*sc
    loft(b, [(52,850),(58,620),(105,430),(165,290),(230,262),(520,265),(585,285),(600,380)], size, ground, sc, 860, 2.0, A, Bm, mat, (300,275), front=(600,1848,800,2048))
    loft(b, [(628,6),(2392,6)], size, ground, sc, 745, 2.3, A, Bm, mat, (1100,40), front=None, rear=(512,1306,1072,1846))
    b.box((X(1350), 0, Zz(790)), (1750*sc, 1.1, 100*sc), 'logam_gelap', .04)
    b.box((X(1150), 0, Zz(800)), (500*sc, 1.9, 110*sc), 'logam_gelap', .06)
    b.box((X(58), 0, Zz(875)), (.18, 2.02, .24), 'logam_gelap', .06)
    for sd in (-1,1):
        pass
        b.cyl((X(110), sd*1.0, Zz(430)), (X(30), sd*1.2, Zz(400)), .02, 'logam_gelap', 6)
        b.box((X(28), sd*1.22, Zz(380)), (.08,.1,.42), 'karet', .03)
        for px, ww in ((417,.3), (1759,.55)):
            wheel(b, X(px), sd*1.1, 144*sc, ww, 1); fender(b, X(px), sd*1.08, 175*sc, Zz(884))
    b.shadow(6.8, 2.1)
prefab('truk', 7.2, 2.5)(truk)

def bus(b):
    size = (2526, 841); ground = 828; sc = .0045; mat = 'kendaraan'; W = 2.5
    A, Bm = (0,964,1024,1305), (1024,964,2048,1305)
    X = lambda px: (size[0]/2-px)*sc; Zz = lambda py: (ground-py)*sc
    prof = [(30,730),(30,520),(45,385),(78,295),(120,220),(170,135),(245,70),(400,48),(2430,48),(2495,100),(2512,400),(2518,735)]
    loft(b, prof, size, ground, sc, 748, W, A, Bm, mat, (1500,75), front=(1072,1306,1584,1846), rear=(1584,1306,2048,1846))
    for sd in (-1,1):
        for px in (572, 1869):
            wheel(b, X(px), sd*(W/2+.02), 104*sc, .35, 2); fender(b, X(px), sd*(W/2+.01), 122*sc, Zz(708))
        b.cyl((X(70), sd*1.15, Zz(215)), (X(-40), sd*1.42, Zz(235)), .03, 'plastik_putih', 8)
        b.box((X(-45), sd*1.44, Zz(330)), (.12,.14,.55), 'karet', .05)
    b.box((X(1250), 0, Zz(25)), (1100*sc, 1.6, .22), 'plastik_putih', .1)
    b.shadow(11.5, 2.4)
prefab('bus', 12, 3)(bus)

def torus(b, c, R, r, mat, seg=18, sub=6):
    c = V(c)
    def pt(i, j):
        a = i/seg*6.28319; t = j/sub*6.28319
        d = V((math.cos(a), 0, math.sin(a)))
        n = d*math.cos(t) + V((0,1,0))*math.sin(t)
        return c + d*R + n*r, n
    for i in range(seg):
        for j in range(sub):
            q = [pt(i,j), pt(i+1,j), pt(i+1,j+1), pt(i,j+1)]
            b.face([x[0] for x in q], mat, nor=[x[1] for x in q])
def egg(b, c, rx, ry, rz, mat, seg=10, rings=6):
    c = V(c)
    def pt(i, j):
        t = -math.pi/2 + j/rings*math.pi; a = i/seg*6.28319
        d = V((math.cos(t)*math.cos(a), math.cos(t)*math.sin(a), math.sin(t)))
        return c + V((d.x*rx, d.y*ry, d.z*rz)), V((d.x/rx, d.y/ry, d.z/rz)).normalized()
    for j in range(rings):
        for i in range(seg):
            q = [pt(i,j), pt(i+1,j), pt(i+1,j+1), pt(i,j+1)]
            if j == 0: q = [q[0], q[2], q[3]]
            elif j == rings-1: q = q[:3]
            b.face([x[0] for x in q], mat, nor=[x[1] for x in q])
def motor(b):
    for x in (-.65,.68):
        torus(b, (x,0,.31), .25, .065, 'karet'); torus(b, (x,0,.31), .19, .018, 'logam', 16, 4)
        b.cyl((x,-.06,.31), (x,.06,.31), .07, 'logam_gelap', 10)
        for k in range(6):
            a = k*1.047; b.cyl((x,0,.31), (x+math.cos(a)*.19,0,.31+math.sin(a)*.19), .013, 'logam', 5, cap=False)
    egg(b, (-.28,0,.63), .5, .17, .17, 'plastik_merah'); egg(b, (.2,0,.72), .24, .15, .15, 'plastik_merah')
    egg(b, (-.34,0,.8), .42, .13, .07, 'karet'); egg(b, (.47,0,.9), .13, .17, .2, 'plastik_merah')
    egg(b, (.58,0,.94), .05, .09, .07, 'kaca'); egg(b, (.68,0,.6), .25, .09, .07, 'plastik_merah')
    egg(b, (-.72,0,.67), .2, .1, .07, 'plastik_merah'); b.box((-.91,0,.6), (.03,.16,.1), 'gelap')
    b.box((0,0,.4), (.42,.22,.24), 'logam_gelap', .06); egg(b, (.04,0,.3), .16, .15, .11, 'logam')
    for sd in (-.09,.09): b.cyl((.68,sd,.31), (.45,sd,1.0), .032, 'logam', 8)
    b.cyl((.42,-.34,1.08), (.42,.34,1.08), .022, 'logam_gelap', 8)
    for sd in (-1,1):
        b.cyl((.42,sd*.34,1.08), (.42,sd*.24,1.08), .032, 'karet', 8)
        b.cyl((.42,sd*.22,1.08), (.4,sd*.34,1.3), .008, 'logam_gelap', 5); egg(b, (.4,sd*.36,1.31), .03, .07, .045, 'logam_gelap', 6, 4)
    b.cyl((-.05,.17,.3), (-.45,.19,.32), .03, 'logam', 8); b.cyl((-.45,.19,.32), (-.95,.19,.45), .065, 'logam', 12, .05)
    b.shadow(1.7, .5)
prefab('motor', 2, 1)(motor)

def baliho(b, i):
    for x in (-1.7, 1.7):
        b.cyl((x,0,0), (x,0,3.4), .13, 'logam', 12); b.box((x,0,.12), (.5,.5,.24), 'beton', .05)
    b.box((0,0,5.4), (4.45,.14,4.45), 'logam_gelap', .03)
    for face in (-1,1): b.rect(0, face*.085, 3.3, -2.1, 2.1, 7.5, 'fasad', BALIHO[i], face)
    for x in (-1.4, 0, 1.4):
        for face in (-1,1):
            b.cyl((x,0,7.65), (x,face*.55,7.8), .025, 'logam_gelap', 6); b.box((x,face*.6,7.78), (.3,.16,.09), 'plastik_putih', .03)
    b.shadow(3.6, .5)
for i in range(4): prefab(f'baliho{i}', 4.6, 1)(lambda b, i=i: baliho(b, i))

# ---------------- LOD jauh (dipakai > 24 m dari jalan)
def house_far(b, w, d, wall, roofm, hip):
    b.box((0,.6,1.95), (w, d-1.2, 3.1), wall)
    b.roof(-w/2, w/2, -d/2+.6, d/2, 3.5, 1.7, roofm, .65, hip, wall, .12, False)
    y = -d/2+1.17
    for x, ww, hh, z, m in ((-w*.3,1.0,2.2,1.5,'kayu'), (-w*.05,1.0,1.2,1.8,'jendela'), (w*.27,1.5,1.2,1.8,'jendela')):
        if m == 'jendela': b.rect(x, y, z-hh/2, -ww/2, ww/2, z+hh/2, m, JENDELA[int(w*2+(x > 0)) % 4])
        else: b.face([(x-ww/2,y,z-hh/2), (x+ww/2,y,z-hh/2), (x+ww/2,y,z+hh/2), (x-ww/2,y,z+hh/2)], m)
for i,(w,d,wm,rm,hip) in enumerate([(7,8,'cat_krem','genteng',False), (8,9,'cat_putih','genteng_tua',True), (6.5,8,'cat_hijau','genteng',True),
        (7.5,8.5,'cat_biru','seng',False), (7,7.5,'cat_pink','genteng_tua',False), (9,9,'cat_kuning','genteng',True), (6,7,'bata','seng_merah',False)]):
    prefab(f'rumah{i}_jauh', w+1, d+1)(lambda b, a=(w,d,wm,rm,hip): house_far(b, *a))
prefab('pohon0_jauh', 7, 7)(lambda b: tree(b, 9, 3.6, 'daun', 44))
prefab('pohon2_jauh', 8, 8)(lambda b: tree(b, 12, 4.2, 'daun', 52))
def palm_far(b, H, bend):
    top = V((bend, bend*.3, H)); mid = V((bend*.25, bend*.07, H*.5))
    b.cyl((0,0,0), mid, .22, 'kulit_kelapa', 6, .18, False); b.cyl(mid, top, .18, 'kulit_kelapa', 6, .13, False)
    for k in range(10):
        blade(b, top, k*2.4, random.uniform(3.8,4.6), 1.8, random.uniform(.55,.85), .75-(k%4)*.27, 'pelepah', 3, .18)
prefab('kelapa0_jauh', 5, 5)(lambda b: palm_far(b, 9.5, 1.4))
prefab('kelapa1_jauh', 5, 5)(lambda b: palm_far(b, 12, -2.0))

# ================================================================ ekspor
bpy.ops.wm.read_factory_settings(use_empty=True)
mats = {}
def bmat(n):
    if n not in mats: mats[n] = bpy.data.materials.new(n)
    return mats[n]
tris = {}
for name, b in P.items():
    me = bpy.data.meshes.new(name); verts = []; faces = []; uvs = []; nors = []; mi = []; slots = []
    for pts, uv, mat, nor in b.f:
        if mat not in slots: slots.append(mat)
        base = len(verts); verts += [tuple(p) for p in pts]; faces.append(range(base, base+len(pts)))
        uvs += [tuple(u) for u in uv]; nors += [tuple(n) for n in nor]; mi.append(slots.index(mat))
    me.from_pydata(verts, [], [list(f) for f in faces])
    for m in slots: me.materials.append(bmat(m))
    me.polygons.foreach_set('material_index', mi)
    me.polygons.foreach_set('use_smooth', [True]*len(faces))
    layer = me.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv', [c for u in uvs for c in u])
    me.normals_split_custom_set(nors)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    tris[name] = sum(len(p[0])-2 for p in b.f)
out = f'{W}/prefabs.glb'
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_materials='EXPORT', export_normals=True,
                          export_texcoords=True, export_attributes=False, export_animations=False)
os.replace(out, out + '.bytes')
json.dump({k: [FOOT[k][0], FOOT[k][1], tris[k]] for k in P}, open(f'{HERE}/prefab_info.json','w'))
print('prefab:', len(P), 'tri total:', sum(tris.values()), 'byte:', os.path.getsize(out+'.bytes'))
for k in ['rumah0','ruko1','masjid','pasar','spbu','stasiun','pohon2','kelapa0','sawah','tiang','flyover']: print(k, tris[k], end='; ')
