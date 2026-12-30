"""Rute Cikampek -> Purwakarta (jalan arteri asli OSM) + tata letak dunia.
Hasil: World/route.txt, World/layout.txt. Pakai: python3 buat_rute.py   (tanpa dependensi)"""
import json, math, random, os, heapq, collections
HERE = os.path.dirname(os.path.abspath(__file__))
W = f'{HERE}/../project/Assets/Resources/ArenaCikampek/World'
DATA = f'{HERE}/../data-osm'
R = 6371000.0; LAT0, LON0 = -6.413, 107.447
SCALE = 0.30
random.seed(20)

def meters(lat, lon):  # x = timur, z = utara (meter asli)
    return ((lon-LON0)*math.pi/180*R*math.cos(LAT0*math.pi/180), (lat-LAT0)*math.pi/180*R)

# ---------- 1. rute: Dijkstra di jalan trunk/primary/secondary ----------
osm = json.load(open(f'{DATA}/rute-arteri-overpass.json'))
G = collections.defaultdict(list)
for w in osm['elements']:
    cs = [(round(g['lat'], 7), round(g['lon'], 7)) for g in w['geometry']]
    for a, b in zip(cs, cs[1:]):
        l = math.dist(meters(*a), meters(*b)); G[a].append((b, l)); G[b].append((a, l))
near = lambda p: min(G, key=lambda k: math.dist(meters(*k), meters(*p)))
A, Bn = near((-6.4165, 107.4560)), near((-6.5535, 107.4435))
D = {A: 0}; prev = {}; q = [(0, A)]
while q:
    du, u = heapq.heappop(q)
    if du > D[u]: continue
    for v, l in G[u]:
        if du+l < D.get(v, 1e18): D[v] = du+l; prev[v] = u; heapq.heappush(q, (du+l, v))
path = [Bn]
while path[-1] != A: path.append(prev[path[-1]])
path.reverse()
real = [meters(*p) for p in path]

def cum(P):
    L = [0.0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + math.dist(a, b))
    return L
def resample(P, step):
    L = cum(P); n = max(2, int(round(L[-1]/step))); out = []; j = 0
    for i in range(n+1):
        d = L[-1]*i/n
        while j < len(P)-2 and L[j+1] < d: j += 1
        t = (d-L[j]) / max(1e-9, L[j+1]-L[j])
        out.append((P[j][0]+(P[j+1][0]-P[j][0])*t, P[j][1]+(P[j+1][1]-P[j][1])*t))
    return out

real_L = cum(real)
route = resample([(x*SCALE, z*SCALE) for x, z in real], 6)
# ---------- 2. haluskan (tikungan jadi 3,3x lebih tajam akibat skala) ----------
def radius(a, b, c):
    ab, bc, ca = math.dist(a,b), math.dist(b,c), math.dist(c,a)
    area = abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
    return 1e9 if area < 1e-6 else ab*bc*ca/(4*area)
def smooth(P, sig, mask=None):
    k = int(sig*3); wts = [math.exp(-i*i/(2*sig*sig)) for i in range(-k, k+1)]; out = []
    for i in range(len(P)):
        if mask and not mask[i]: out.append(P[i]); continue
        h = min(k, i, len(P)-1-i)  # simetris di ujung
        sx = sz = sw = 0
        for j in range(-h, h+1):
            w = wts[j+k]; sx += P[i+j][0]*w; sz += P[i+j][1]*w; sw += w
        out.append((sx/sw, sz/sw))
    return out
route = smooth(route, 4)
MINR = 55
for it in range(200):
    bad = [False]*len(route)
    for i in range(3, len(route)-3):
        if radius(route[i-3], route[i], route[i+3]) < MINR:
            for j in range(max(0, i-7), min(len(route), i+8)): bad[j] = True
    if not any(bad): break
    route = smooth(route, 2.5, bad)
minr = min(radius(route[i-3], route[i], route[i+3]) for i in range(3, len(route)-3))

def unit(a, b):
    d = math.dist(a, b); return ((b[0]-a[0])/d, (b[1]-a[1])/d)
add = lambda p, d, k: (p[0]+d[0]*k, p[1]+d[1]*k)
S, E = route[0], route[-1]
hs, he = unit(route[0], route[5]), unit(route[-6], route[-1])
S0 = add(S, hs, -110)
drive = resample([S0, S], 6)[:-1] + route + resample([E, add(E, he, 330)], 6)[1:]
ctrl = resample(drive, 16)
# penutup tersembunyi (spline game harus loop): memutar jauh di luar area terlihat
end = drive[-1]; xfar = max(p[0] for p in drive) + 700
back = [end, add(end, he, 200), (xfar, end[1]+he[1]*200 - 100), (xfar, S0[1] + 420), add(S0, hs, -330), add(S0, hs, -90), S0]
closure = resample(back, 24)
closure = smooth(closure, 3)
ctrl = ctrl + closure[1:-1]

# ---------- 3. replika persis class Spline di Track.cs ----------
def catmull(p0, p1, p2, p3, t):
    t2, t3 = t*t, t*t*t
    return tuple(.5*(2*p1[k] + (-p0[k]+p2[k])*t + (2*p0[k]-5*p1[k]+4*p2[k]-p3[k])*t2 + (-p0[k]+3*p1[k]-3*p2[k]+p3[k])*t3) for k in (0,1))
n = len(ctrl); raw = [catmull(ctrl[(i-1)%n], ctrl[i], ctrl[(i+1)%n], ctrl[(i+2)%n], j/48) for i in range(n) for j in range(48)]
pts = [raw[0]]; acc = 0
for i in range(1, len(raw)+1):
    acc += math.dist(raw[i-1], raw[i % len(raw)])
    if acc >= 2: pts.append(raw[i % len(raw)]); acc = 0
C = cum(pts); LEN = C[-1] + math.dist(pts[-1], pts[0])
def at(s):
    s %= LEN
    lo, hi = 0, len(pts)-1
    while lo < hi:
        m = (lo+hi+1)//2
        if C[m] <= s: lo = m
        else: hi = m-1
    i, j = lo, (lo+1) % len(pts); seg = (LEN if j == 0 else C[j]) - C[i]; t = (s-C[i])/max(seg, 1e-3)
    p = (pts[i][0]+(pts[j][0]-pts[i][0])*t, pts[i][1]+(pts[j][1]-pts[i][1])*t)
    d = unit(pts[i-2], pts[(i+3) % len(pts)])
    return p, d
def closest_s(p, lo=0, hi=None):
    best = min(range(len(pts)), key=lambda i: (pts[i][0]-p[0])**2 + (pts[i][1]-p[1])**2 if C[i] < LEN*.8 else 1e18)
    return C[best]
sS, sE = closest_s(S), closest_s(E)
START = sS + 40; FINISH = sE
VIS0, VIS1 = -90.0, FINISH + 300

# ---------- 4. penempatan ----------
info = json.load(open(f'{HERE}/prefab_info.json'))
grid = collections.defaultdict(list)
s = VIS0
while s <= VIS1:
    p, _ = at(s); grid[(int(p[0]//20), int(p[1]//20))].append(p); s += 2.5
placed = []; rects = collections.defaultdict(list); out = []
def axes(yaw):  # sumbu lokal x (lebar) & z (dalam) prefab di dunia Unity
    a = math.radians(yaw); return (math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a))
def road_clear(x, z, hw, hd, yaw, margin):
    ax, az = axes(yaw); r = math.hypot(hw, hd) + margin
    for i in range(int((x-r)//20), int((x+r)//20)+1):
        for j in range(int((z-r)//20), int((z+r)//20)+1):
            for px, pz in grid.get((i, j), ()):
                dx, dz = px-x, pz-z
                u, v = abs(dx*ax[0]+dz*ax[1]), abs(dx*az[0]+dz*az[1])
                if math.hypot(max(0, u-hw), max(0, v-hd)) < margin: return False
    return True
def corners(x, z, hw, hd, yaw):
    ax, az = axes(yaw)
    return [(x+ax[0]*hw*a+az[0]*hd*b, z+ax[1]*hw*a+az[1]*hd*b) for a, b in ((1,1),(1,-1),(-1,-1),(-1,1))]
def overlap(c1, c2):
    for c in (c1, c2):
        for i in range(2):
            nx, nz = c[i+1][1]-c[i][1], c[i][0]-c[i+1][0]
            a = [p[0]*nx+p[1]*nz for p in c1]; b = [p[0]*nx+p[1]*nz for p in c2]
            if max(a) <= min(b) or max(b) <= min(a): return False
    return True
def put(name, x, z, yaw, scale=1.0, margin=9.8, check=True, register=True, y=0.0):
    w, d, _ = info[name]; hw, hd = w*scale/2, d*scale/2
    c = corners(x, z, hw, hd, yaw); cells = {(int(px//40), int(pz//40)) for px, pz in c} | {(int(x//40), int(z//40))}
    if check:
        if not road_clear(x, z, hw, hd, yaw, margin): return False
        for cell in cells:
            for o in rects.get(cell, ()):
                if overlap(c, o): return False
    if register:
        for cell in cells: rects[cell].append(c)
    out.append((name, x, y, z, yaw % 360, scale)); return True
def side_point(s, side, lat):   # side +1 = kanan arah jalan
    p, d = at(s); r = (d[1], -d[0])
    return (p[0]+r[0]*side*lat, p[1]+r[1]*side*lat), d, r
def facing(r, side):            # yaw supaya muka depan (-Z) menghadap jalan
    tx, tz = -r[0]*side, -r[1]*side
    return math.degrees(math.atan2(-tx, -tz))
def along(d): return math.degrees(math.atan2(d[0], d[1]))
def roadside(name, s, side, front, scale=1.0, tries=((0,0),), margin=9.8):
    w, d, _ = info[name]
    for ds, dl in tries:
        p, t, r = side_point(s+ds, side, front + d*scale/2 + dl)
        if put(name, p[0], p[1], facing(r, side), scale, margin): return True
    return False

# landmark yang memang melintang di atas jalan
def across(name, s, check_width=True):
    p, d = at(s); put(name, p[0], p[1], along(d), 1.0, check=False)
FLY = START + 190
across('flyover', FLY)
across('gapura_finish', FINISH)
across('gapura_selamat', FINISH - 1150)
for name, s in (('papan4', START+80), ('papan0', START + (FINISH-START)*.25), ('papan1', START + (FINISH-START)*.55), ('papan2', FINISH - 620), ('papan5', START-55)):
    roadside(name, s, -1, 8.6, margin=7.6, tries=tuple((k*8, 0) for k in range(10)))

# POI dari katalog OSM
kat = json.load(open(f'{DATA}/katalog-penempatan.json'))['objek']
papan = json.load(open(f'{W}/papan.json'))
def real_nearest(q):
    best = (1e18, 0, 0)
    for i in range(len(real)-1):
        a, b = real[i], real[i+1]; vx, vz = b[0]-a[0], b[1]-a[1]; L2 = vx*vx+vz*vz
        if L2 < 1e-6: continue
        t = max(0, min(1, ((q[0]-a[0])*vx+(q[1]-a[1])*vz)/L2))
        d = math.hypot(q[0]-a[0]-vx*t, q[1]-a[1]-vz*t)
        if d < best[0]: best = (d, i, t)
    d, i, t = best; a, b = real[i], real[i+1]; u = unit(a, b)
    px, pz = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t
    ox, oz = q[0]-px, q[1]-pz
    return d, real_L[i]+t*math.sqrt((b[0]-a[0])**2+(b[1]-a[1])**2), ox*u[1]-oz*u[0], ox*u[0]+oz*u[1]
KIND = {'school':'sekolah', 'fuel':'spbu', 'hospital':'rs', 'station':'stasiun', 'marketplace':'pasar', 'supermarket':'toserba',
        'department_store':'toserba', 'museum':'museum', 'bus_station':'terminal', 'university':'universitas', 'hotel':'hotel', 'locality':'warung0'}
ORDER = ['tollgate','marketplace','station','fuel','hospital','bus_station','university','department_store','supermarket','museum','hotel','school','place_of_worship','city','town','locality','village']
stats = collections.Counter(); placed_poi = []; skipped = []; poi_s = []
for o in sorted(kat, key=lambda o: (ORDER.index(o['kind']) if o['kind'] in ORDER else 99, o['name'])):
    q = meters(o['lat'], o['lon']); d, sreal, lat, tang = real_nearest(q)
    if o['kind'] == 'flyover': placed_poi.append((o['name'], 'flyover', round(FLY-START), 0)); continue
    if d*SCALE > 420: skipped.append(o['name']); continue
    frac = sreal/real_L[-1]; s = sS + frac*(sE-sS)
    if frac < .001 or frac > .999: s += max(-90, min(250, tang*SCALE))
    side = 1 if lat >= 0 else -1; dist = d*SCALE
    name = KIND.get(o['kind'])
    if o['kind'] == 'place_of_worship':
        n = o['name'].lower(); name = 'musala' if ('mus' in n and 'masjid' not in n) or n == 'masjid' else 'masjid'
    if o['kind'] == 'tollgate': name = 'tol_jatiluhur' if 'Jatiluhur' in o['name'] else 'tol_cikampek'
    if o['kind'] == 'village': name = 'rumah%d' % random.randrange(6)
    if o['kind'] in ('town', 'city'): name = 'ruko%d' % random.randrange(3)
    if name == 'stasiun':
        if 'Purwakarta' in o['name']: name = 'stasiun_pwk'
        elif 'Cibungur' in o['name']: name = 'stasiun_cbg'
    front = max(10.8, dist)
    spiral = [(ds, dl) for dl in (0, 8, 18, 30, 45, 65) for ds in (0, 12, -12, 25, -25, 40, -40, 60, -60)]
    if roadside(name, s, side, front, tries=spiral):
        stats[o['kind']] += 1; placed_poi.append((o['name'], o['kind'], round(s-START), round(front))); poi_s.append(s)
        if o['name'] in papan[20:] and front < 70:
            roadside('papan%d' % papan.index(o['name'], 20), s, side, 8.4, margin=7.5, tries=tuple((k*6, 0) for k in (0,1,-1,2,-2,3)))
        if o['kind'] == 'village':   # klaster desa
            for k in range(3):
                roadside('rumah%d' % random.randrange(7), s + random.choice((-1,1))*random.uniform(12,30), side, front + random.uniform(0,22))
    else: skipped.append(o['name'])

# zona kota / desa
def is_town(s):
    if s < START + 750 or s > FINISH - 1150: return True
    return sum(1 for p in poi_s if abs(p-s) < 110) >= 5
zones = []; s = VIS0
while s < VIS1:
    z = 1 if is_town(s) else 0
    if zones and zones[-1][2] == z: zones[-1][1] = s+40
    else: zones.append([s, s+40, z])
    s += 40

# perabot jalan: tiang listrik (kabel 32 m) dan lampu
s = VIS0 + 5
while s < VIS1 - 34:
    p, d, r = side_point(s, -1, 8.6)
    s2 = s + 30
    while s2 < s + 40 and math.dist(p, side_point(s2, -1, 8.6)[0]) < 32: s2 += .5
    q = side_point(s2, -1, 8.6)[0]
    if abs(s-FLY) > 40 and road_clear(p[0], p[1], .3, .3, 0, 7.6):
        put('tiang', p[0], p[1], along(unit(p, q)), check=False, register=False)
    s = s2
s = VIS0 + 20
while s < VIS1:
    if is_town(s) and abs(s-FLY) > 30:
        p, d, r = side_point(s, 1, 8.5)
        if road_clear(p[0], p[1], .3, .3, 0, 7.6):   # lengan lampu (-Z) mengarah ke jalan
            put('lampu', p[0], p[1], facing(r, 1), check=False, register=False)
    s += 36

# bangunan depan jalan + barisan kedua
for side in (-1, 1):
    s = VIS0
    while s < VIS1:
        if is_town(s):
            name = random.choices(['ruko0','ruko1','ruko2','warung0','warung1','rumah0','rumah1','rumah3','rumah4','rumah6'], [3,3,4,2,2,2,2,2,2,1])[0]
            if roadside(name, s, side, 10.8 + random.uniform(0, 1.2)): s += info[name][0] + random.uniform(.6, 3)
            else: s += 5
        else:
            roll = random.random()
            if roll < .34:
                name = random.choice(['rumah0','rumah1','rumah2','rumah3','rumah4','rumah5','rumah6','warung0','warung1'])
                if roadside(name, s, side, 11 + random.uniform(0, 5)): s += info[name][0] + random.uniform(2, 9)
                else: s += 6
            elif roll < .60:   # hamparan sawah
                for k in range(3):
                    if roadside('sawah', s, side, 13 + k*20.8): pass
                s += 21
            else:
                for _ in range(3):
                    roadside(random.choice(['pisang','semak','ilalang','kelapa0','pohon1']), s+random.uniform(0,14), side, 9.8+random.uniform(0,9))
                s += 14
# tanaman dan latar belakang berlapis
def scatter(names, step, lo, hi, cond=lambda s: True, margin=9.0):
    for side in (-1, 1):
        s = VIS0
        while s < VIS1:
            if cond(s):
                n = random.choice(names); lat = random.uniform(lo, hi)
                if lat > 22 and n + '_jauh' in info: n += '_jauh'
                roadside(n, s+random.uniform(-step/3, step/3), side, lat, random.uniform(.85, 1.2), margin=margin)
            s += step
scatter(['pohon0','pohon1','semak','pot' if False else 'semak'], 13, 9.6, 11.5, margin=9.0)
scatter(['ilalang','semak','ilalang'], 7, 9.0, 12, lambda s: not is_town(s), 9.0)
scatter(['rumah0','rumah1','rumah2','rumah4','rumah5','rumah6'], 12, 25, 36, is_town)
scatter(['rumah1','rumah2','rumah3','rumah5'], 16, 42, 62, is_town)
scatter(['pohon0','pohon2','kelapa0','kelapa1','pisang'], 9, 24, 52)
scatter(['pohon0','pohon2','kelapa1','pohon2'], 11, 55, 95)
scatter(['pohon2','kelapa1','pohon0'], 17, 100, 150)
rural = lambda s: not is_town(s)
scatter(['pohon0','kelapa0','pisang','pohon1','pisang','semak'], 8, 10.5, 19, rural, 9.0)
scatter(['pohon0_jauh','pohon2_jauh','kelapa1_jauh'], 9, 30, 70, rural)
# kendaraan parkir
s = 30
while s < VIS1 - 60:
    if is_town(s) and abs(s-START) > 130 and abs(s-FINISH) > 90:
        n = random.choice(['angkot','angkot2','motor','motor','motor'])
        side = random.choice((-1, 1)); p, d, r = side_point(s, side, 9.55 if n != 'motor' else 9.3)
        # sumbu panjang kendaraan = X lokal -> sejajar jalan
        put(n, p[0], p[1], along(d) - 90, margin=8.2)
    s += random.uniform(17, 34)

with open(f'{W}/route.txt', 'w') as f:
    f.write(f'R {START:.2f} {FINISH:.2f} {VIS0:.1f} {VIS1:.1f} {LEN:.2f}\n')
    for a, b, z in zones: f.write(f'Z {a:.1f} {b:.1f} {z}\n')
    for x, z in ctrl: f.write(f'P {x:.3f} {z:.3f}\n')
with open(f'{W}/layout.txt', 'w') as f:
    for n, x, y, z, yaw, sc in out: f.write(f'{n} {x:.2f} {y:.2f} {z:.2f} {yaw:.1f} {sc:.2f}\n')
json.dump({'panjang_rute_asli_m': round(real_L[-1]), 'skala': SCALE, 'panjang_balap_m': round(FINISH-START), 'radius_min_m': round(minr),
           'instance': len(out), 'poi_katalog': len(kat), 'poi_terpasang': len(placed_poi), 'poi_tidak_dipasang': len(skipped),
           'poi': [dict(nama=a, jenis=b, meter_dari_start=c, jarak_dari_tengah_jalan=d) for a, b, c, d in placed_poi]},
          open(f'{DATA}/laporan-penempatan.json', 'w'), ensure_ascii=False, indent=0)
tri = sum(info[o[0]][2] for o in out)
print(f'rute asli {real_L[-1]:.0f} m, balap {FINISH-START:.0f} m, loop {LEN:.0f}, radius min {minr:.0f}, ctrl {len(ctrl)}')
print(f'instance {len(out)}, tri {tri}, poi terpasang {len(placed_poi)}/{len(kat)} {dict(stats)}')
# cek: penutup tidak mendekati jalan terlihat
gap = min(math.dist(at(s)[0], at(t)[0]) for s in range(int(VIS1)+250, int(LEN)-400, 20) for t in range(0, int(FINISH), 20))
# cek: rute tidak memotong dirinya sendiri
self_gap = min(math.dist(at(a)[0], at(b)[0]) for a in range(0, int(VIS1), 8) for b in range(a+160, int(VIS1), 8))
print(f'jarak minimum penutup-rute {gap:.0f} m, jarak minimum antar bagian rute {self_gap:.0f} m')

# v0.7: truk, bus, angkot parkir, baliho
import subprocess, sys
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tambah_objek.py')], check=True)
