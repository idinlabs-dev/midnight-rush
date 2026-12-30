"""v0.7: tambah truk, bus, angkot parkir dan baliho di sepanjang rute. Aman dijalankan berulang.
Pakai: python3 tambah_objek.py   (setelah buat_aset.py dan buat_rute.py)"""
import os, math, json, random, bisect
HERE = os.path.dirname(os.path.abspath(__file__))
W = f'{HERE}/../project/Assets/Resources/ArenaCikampek/World'
INFO = json.load(open(f'{HERE}/prefab_info.json'))
lines = open(f'{W}/route.txt').read().split('\n')
_, START, FINISH, VIS0, VIS1, LEN = lines[0].split(); START, FINISH, VIS0, VIS1, LEN = map(float, (START, FINISH, VIS0, VIS1, LEN))
zones = [tuple(map(float, l.split()[1:])) for l in lines if l.startswith('Z')]
ctrl = [tuple(map(float, l.split()[1:])) for l in lines if l.startswith('P')]
def cr(p0,p1,p2,p3,t):
    return tuple(.5*(2*p1[k]+(-p0[k]+p2[k])*t+(2*p0[k]-5*p1[k]+4*p2[k]-p3[k])*t*t+(-p0[k]+3*p1[k]-3*p2[k]+p3[k])*t**3) for k in (0,1))
n = len(ctrl); raw = [cr(ctrl[(i-1)%n], ctrl[i], ctrl[(i+1)%n], ctrl[(i+2)%n], j/48) for i in range(n) for j in range(48)]
pts = [raw[0]]; acc = 0
for i in range(1, len(raw)):
    acc += math.dist(raw[i-1], raw[i])
    if acc >= 2: pts.append(raw[i]); acc = 0
C = [0]
for a, b in zip(pts, pts[1:]): C.append(C[-1] + math.dist(a, b))
def at(s):
    i = max(2, min(len(pts)-4, bisect.bisect_right(C, s)-1))
    t = (s-C[i])/max(C[i+1]-C[i], 1e-3); a, b = pts[i], pts[i+1]
    p = (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
    u, v = pts[i-2], pts[i+3]; d = math.dist(u, v)
    return p, ((v[0]-u[0])/d, (v[1]-u[1])/d)

NEW = ('truk', 'bus', 'baliho0', 'baliho1', 'baliho2', 'baliho3')
MARK = '#v07'
old = [l for l in open(f'{W}/layout.txt').read().split('\n') if len(l.split()) >= 6]
old = [l for l in old if l.split()[0] not in NEW and not l.endswith(MARK)]
SOFT = ('pohon', 'kelapa', 'semak', 'ilalang', 'pisang', 'sawah', 'flyover', 'gapura')
def box(name, x, z, yaw, k, shrink=1.0):
    w, d = INFO[name][0]*k*shrink, INFO[name][1]*k*shrink
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    ax, ay = (c, -s), (s, c)
    return [(x+ax[0]*i*w/2+ay[0]*j*d/2, z+ax[1]*i*w/2+ay[1]*j*d/2) for i, j in ((-1,-1),(1,-1),(1,1),(-1,1))]
def overlap(a, b):
    for poly in (a, b):
        for i in range(4):
            nx, ny = poly[(i+1)%4][1]-poly[i][1], poly[i][0]-poly[(i+1)%4][0]
            pa = [p[0]*nx+p[1]*ny for p in a]; pb = [p[0]*nx+p[1]*ny for p in b]
            if max(pa) < min(pb) or max(pb) < min(pa): return False
    return True
solid, trunks, clear = [], [], []
for l in old:
    f = l.split(); name = f[0]; x, z, yaw, k = float(f[1]), float(f[3]), float(f[4]), float(f[5])
    if name.startswith(('pohon', 'kelapa')): trunks.append((x, z))
    if not name.startswith(SOFT): solid.append((x, z, box(name, x, z, yaw, k, .9)))
    if name.startswith(('gapura', 'flyover')): clear.append((x, z))
def road_dist(q):
    return min(math.dist(q, p) for p in pts if abs(p[0]-q[0]) < 30 and abs(p[1]-q[1]) < 30) if any(abs(p[0]-q[0]) < 30 and abs(p[1]-q[1]) < 30 for p in pts) else 99
rnd = random.Random(2026); added = []; count = {}
def place(name, s, side, lat, face_road=False, minroad=7.05):
    base_y = 0.0
    if not face_road and is_town(s):   # di kota parkir di atas trotoar, tidak menggantung di selokan
        lat, base_y = max(lat, 8.9), 0.12
    p, t = at(s); r = (t[1], -t[0])        # kanan jalan
    x, z = p[0]+r[0]*lat*side, p[1]+r[1]*lat*side
    if face_road:   # papan menghadap arah datang, sedikit miring ke jalan
        yaw = math.degrees(math.atan2(-r[1], r[0])) + side*8
    else:           # parkir searah lajur (lalu lintas kiri)
        d = 1 if side < 0 else -1
        yaw = math.degrees(math.atan2(-t[1]*d, t[0]*d))
    b = box(name, x, z, yaw, 1.0, .92)
    if any(road_dist(q) < minroad for q in b + [(x, z)]): return False
    if any(abs(x-ox) < 60 and abs(z-oz) < 60 and overlap(b, ob) for ox, oz, ob in solid): return False
    if any(math.dist((x, z), q) < 2.6 for q in trunks): return False
    if any(math.dist((x, z), q) < 25 for q in clear): return False
    solid.append((x, z, b)); count[name] = count.get(name, 0)+1
    added.append(f'{name} {x:.2f} {base_y:.2f} {z:.2f} {yaw % 360:.1f} 1.00 {MARK}')
    return True
def is_town(s): return any(a <= s < b and town for a, b, town in zones)
for name, step, first, lat, face in (('baliho', 190, 70, 13.0, True), ('truk', 170, 38, 8.35, False), ('bus', 410, 120, 8.5, False),
                                     ('angkot', 150, 24, 8.05, False), ('motor', 170, 16, 7.7, False)):
    s = START + first; i = 0
    while s < FINISH + 120:
        nm = f'baliho{i % 4}' if name == 'baliho' else ('angkot2' if name == 'angkot' and i % 3 == 0 else name)
        side = -1 if (i % 3 != 1) else 1
        for k in range(14):
            if name in ('truk', 'bus') and is_town(s+k*9): continue
            if place(nm, s+k*9, side, lat, face) or place(nm, s+k*9, -side, lat, face): break
        s += step*rnd.uniform(.85, 1.15); i += 1
# ---------- isi lahan kosong supaya tidak ada hamparan hijau polos ----------
grid = {}
for l in old + added:
    f = l.split(); x, z = float(f[1]), float(f[3])
    r = max(INFO[f[0]][0], INFO[f[0]][1])*float(f[5])*.5
    if f[0] in ('flyover',): r = 45
    grid.setdefault((int(x//24), int(z//24)), []).append((x, z, r))
def free(x, z, r):
    i, j = int(x//24), int(z//24)
    return all(math.hypot(x-a, z-b) > r+c*.8 for di in range(-2, 3) for dj in range(-2, 3) for a, b, c in grid.get((i+di, j+dj), []))
def scatter(names, step, lats, rad, scale):
    s = START - 60
    while s < FINISH + 140:
        for side in (-1, 1):
            for lo, hi in lats:
                name = rnd.choice(names); p, t = at(s + rnd.uniform(-step/2, step/2)); r = (t[1], -t[0]); lat = rnd.uniform(lo, hi)
                x, z = p[0]+r[0]*lat*side, p[1]+r[1]*lat*side; k = rnd.uniform(*scale)
                if road_dist((x, z)) < min(lat, 11.5)-.5 or not free(x, z, rad*k): continue
                added.append(f'{name} {x:.2f} 0.00 {z:.2f} {rnd.uniform(0, 360):.1f} {k:.2f} {MARK}')
                grid.setdefault((int(x//24), int(z//24)), []).append((x, z, rad*k))
        s += step
scatter(['ilalang'], 9, [(12.5, 18), (20, 34), (38, 60)], 1.4, (.8, 1.35))
scatter(['semak', 'semak', 'semak', 'pisang'], 22, [(13, 26), (30, 55)], 1.2, (.8, 1.4))
scatter(['pohon0_jauh', 'pohon2_jauh', 'kelapa1_jauh', 'kelapa0_jauh'], 27, [(34, 60), (62, 95), (100, 150)], 2.6, (.75, 1.25))
print('total tambahan termasuk vegetasi:', len(added))
open(f'{W}/layout.txt', 'w').write('\n'.join(old+added)+'\n')
print('ditambahkan:', len(added), count)
