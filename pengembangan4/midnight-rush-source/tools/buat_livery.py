# -*- coding: utf-8 -*-
# v0.7 "livery": atlas foto kendaraan / fasad / baliho + tekstur PBR untuk semua material
# yang dulu warna polos. Dijalankan dari buat_tekstur.py (memakai M, m, TEX, HERE).
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
SRC = f'{HERE}/sumber-livery'
rng = np.random.default_rng(11)
def src(n): return Image.open(f'{SRC}/{n}.jpg').convert('RGB')

def put(atlas, im, rect):
    x0, y0, x1, y1 = rect
    atlas.paste(im.resize((x1-x0, y1-y0), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1, 40, 2)), (x0, y0))

# ---------- kendaraan ----------
def side_b(im, boxes):
    """sisi seberang dipetakan tercermin: balik dulu kotak tulisan supaya tetap terbaca"""
    out = im.copy()
    for b in boxes: out.paste(im.crop(b).transpose(Image.FLIP_LEFT_RIGHT), b[:2])
    return out
def bleed_bg(im, steps=60):
    """warna tepi bodi disebar ke latar putih supaya tepi mesh tidak bergaris putih"""
    m = Image.fromarray((np.array(im).min(axis=2) < 247).astype(np.uint8)*255)
    probe = m.copy().point(lambda v: 0 if v else 128)
    w, h = probe.size
    for xy in [(x, 0) for x in range(0, w, 40)] + [(x, h-1) for x in range(0, w, 40)] + [(0, y) for y in range(0, h, 40)] + [(w-1, y) for y in range(0, h, 40)]:
        if probe.getpixel(xy) == 128: ImageDraw.floodfill(probe, xy, 64)
    bg = np.array(probe) == 64
    bg = np.array(Image.fromarray((bg*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))) > 0   # buang pinggiran pucat
    a = np.array(im).copy(); todo = bg.copy()
    for i in range(steps):
        if not todo.any(): break
        for ax, d in ((0, 2), (0, -2), (1, 2), (1, -2)):
            src_ok = ~np.roll(todo, d, ax); take = todo & src_ok
            a[take] = np.roll(a, d, ax)[take]; todo = todo & ~take
    return Image.fromarray(a)
ang = bleed_bg(src('angkot_side').crop((236, 205, 2485, 1362)))
trk = bleed_bg(src('truck_side').crop((150, 260, 2574, 1288)))
bus = bleed_bg(src('bus_side').crop((94, 352, 2620, 1193)))
bk = src('belakang'); bfr = src('bus_fr')
V = Image.new('RGB', (2048, 2048), (200, 200, 200))
put(V, ang, (0, 0, 1024, 527))
put(V, side_b(ang, [(1398, 540, 2096, 598), (412, 575, 556, 672), (1402, 720, 1508, 836), (750, 0, 830, 66)]), (1024, 0, 2048, 527))
put(V, trk, (0, 528, 1024, 962))
put(V, side_b(trk, [(1302, 272, 2290, 442)]), (1024, 528, 2048, 962))
put(V, bus, (0, 964, 1024, 1305))
put(V, side_b(bus, [(630, 355, 1238, 478), (318, 270, 446, 500), (456, 502, 668, 537), (2352, 462, 2450, 500)]), (1024, 964, 2048, 1305))
put(V, bk.crop((80, 20, 1355, 1366)), (0, 1306, 512, 1846))
put(V, bk.crop((1450, 0, 2870, 1345)), (512, 1306, 1072, 1846))
put(V, bfr.crop((97, 268, 1079, 1484)), (1072, 1306, 1584, 1846))
put(V, bfr.crop((1262, 187, 2247, 1476)), (1584, 1306, 2048, 1846))
for i, (im, cx, cy, r) in enumerate([(ang, 504, 990, 172), (trk, 417, 881, 142), (bus, 572, 706, 104)]):
    put(V, im.crop((cx-r, cy-r, cx+r, cy+r)), (i*200, 1848, i*200+200, 2048))
put(V, src('truk_depan'), (600, 1848, 800, 2048))
V.save(f'{TEX}/kendaraan.jpg', quality=86, optimize=True)
# varian angkot hijau (trayek lain): geser hue hanya pada cat biru
hsv = np.array(V.convert('HSV')); h, sat = hsv[..., 0], hsv[..., 1]
region = np.zeros(h.shape, bool); region[0:527] = True; region[1306:1846, 0:512] = True
blue = region & (h > 130) & (h < 180) & (sat > 90)
hsv[..., 0] = np.where(blue, (h.astype(int) - 65) % 256, h)
Image.fromarray(hsv, 'HSV').convert('RGB').save(f'{TEX}/kendaraan_hijau.jpg', quality=86, optimize=True)

# ---------- fasad, etalase, jendela, baliho ----------
F = Image.new('RGB', (2048, 2048), (90, 90, 90))
ruko = src('ruko')
for i, (a, b) in enumerate([(4, 927), (931, 1832), (1838, 2716)]):
    put(F, ruko.crop((a, 40, b, 1508)), (i*682, 0, (i+1)*682, 1024))
put(F, src('warung'), (0, 1024, 682, 1706))
jen = src('jendela'); half = jen.width // 2
for i, (dx, dy) in enumerate([(682, 1024), (1022, 1024), (682, 1364), (1022, 1364)]):
    c = (i % 2 * half, i // 2 * half)
    put(F, jen.crop((c[0]+14, c[1]+14, c[0]+half-14, c[1]+half-14)), (dx, dy, dx+340, dy+340))
ikl = src('iklan'); half = ikl.width // 2
for i, (dx, dy) in enumerate([(1362, 1024), (1704, 1024), (1362, 1366), (1704, 1366)]):
    c = (i % 2 * half, i // 2 * half)
    put(F, ikl.crop((c[0], c[1], c[0]+half, c[1]+half)), (dx, dy, dx+342, dy+342))
F.save(f'{TEX}/fasad.jpg', quality=86, optimize=True)

# ---------- tekstur prosedural yang menyambung (tileable) ----------
def noise(n, sigma, seed=None):
    f = np.fft.fft2(rng.standard_normal((n, n)))
    fx = np.fft.fftfreq(n); k = np.exp(-2*(np.pi*sigma)**2*(fx[None, :]**2 + fx[:, None]**2))
    a = np.real(np.fft.ifft2(f*k)); return (a - a.mean()) / (a.std() + 1e-9)
def img(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def emit(name, albedo, height, rough, ao=None, strength=2.0):
    """albedo (n,n,3) 0..255, height 0..1 -> peta normal OpenGL + ARM"""
    img(albedo).save(f'{TEX}/{name}_d.jpg', quality=84, optimize=True)
    n = height.shape[0]
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    N = np.stack([-gx, gy, np.ones_like(gx)], 2); N /= np.linalg.norm(N, axis=2, keepdims=True)
    img(N*127.5 + 127.5).resize((512, 512), Image.LANCZOS).save(f'{TEX}/{name}_n.jpg', quality=88, optimize=True)
    ao = np.ones((n, n)) if ao is None else ao
    img(np.stack([ao*255, np.clip(rough, 0, 1)*255, np.zeros((n, n))], 2)).resize((256, 256), Image.LANCZOS).save(f'{TEX}/{name}_a.jpg', quality=85)
def grey(v): return np.repeat(v[..., None], 3, 2)
S = 512
# cat semprot (plastik/bodi): kulit jeruk halus, debu, goresan
dirt = noise(S, 22); fine = noise(S, 1.1); peel = noise(S, 3)
alb = 242 + 5*fine - 16*np.clip(dirt - .6, 0, 3) - 6*np.clip(noise(S, 6) - 1.2, 0, 3)
emit('cat_mobil', grey(alb), .5 + .03*peel, .85 + .1*np.clip(dirt, 0, 2), strength=1.5)
# logam disikat
br = np.tile(noise(S, .6)[:, :1], (1, S)); br = br + .4*noise(S, .8)
emit('logam', grey(225 + 14*br - 18*np.clip(noise(S, 30), 0, 3)), .5 + .05*br, .85 + .12*br, strength=1.2)
# karet ban dengan kembangan
y, x = np.mgrid[0:S, 0:S]
groove = ((((x + np.abs((y % 128) - 64)) % 64) < 11) | ((x % 256) < 14)).astype(float)
gb = np.array(img(groove*255).filter(ImageFilter.GaussianBlur(1.6))) / 255.0
emit('karet', grey(225 - 110*gb + 14*noise(S, 1)), 1 - gb, .9 + .05*noise(S, 2), 1 - .4*gb, strength=4)
# mozaik kubah (ubin belah ketupat + nat)
u = (x + y) / 32.0; v = (x - y) / 32.0
grout = (((u % 1) < .07) | ((v % 1) < .07)).astype(float)
ids = (np.floor(u).astype(int) * 7 + np.floor(v).astype(int) * 13) % 16
tone = rng.uniform(.9, 1.06, 16)[ids]
emit('kubah', grey(np.where(grout > 0, 140.0, 232*tone + 5*noise(S, 1))), 1 - grout, np.where(grout > 0, 1.0, .7), 1 - .3*grout, strength=3)
# emas tempa
ham = noise(S, 7)
emit('emas', grey(232 + 10*ham + 5*noise(S, 1)), .5 + .12*ham, .85 + .2*noise(S, 12), strength=2.5)
# kaca gedung: pantulan awan lembut + pemisah panel
cl = noise(S, 34) + .5*noise(S, 12)
emit('kaca', np.stack([168 + 30*cl, 188 + 32*cl, 205 + 34*cl], 2), .5 + .02*noise(S, 40), .8 + 0*cl, strength=1)
# permukaan gelap berbutir
emit('gelap', grey(215 + 22*noise(S, 1.2) + 10*noise(S, 9)), .5 + .1*noise(S, 1.5), .95 + 0*cl, strength=1.5)
# cat marka aus: retak + terkelupas, dari butiran aspal
asp = np.array(Image.open(f'{CACHE}/aspal_d.jpg').convert('L').resize((S, S), Image.LANCZOS), float)
wear = np.clip((noise(S, 5) + .8*noise(S, 1.4) - 1.7) * .8, 0, 1)
crack = (np.abs(noise(S, 11)) < .03).astype(float)
w = np.clip(wear + .6*crack, 0, 1)
emit('marka', grey((238 + 9*noise(S, .8) - 12*np.clip(noise(S, 25), 0, 3))*(1-w) + asp*.9*w), .5 + .12*noise(S, 1.3) - .2*w, .65 + .35*w, strength=2)

# ---------- badan jalan utuh: lebar 11 m (U 0..1) x panjang 22 m (V) ----------
def jalan():
    W_, H_ = 1024, 2048
    def fill(path, mode='RGB'):
        t = Image.open(path).convert(mode).resize((512, 512), Image.LANCZOS)   # 512 px = 5.5 m
        c = Image.new(mode, (W_, H_))
        for yy in range(0, H_, 512):
            for xx in range(0, W_, 512): c.paste(t, (xx, yy))
        return np.array(c, float)
    d = fill(f'{CACHE}/aspal_d.jpg')
    def big(sig):
        a = np.array(Image.fromarray(((noise(512, sig)*40)+128).clip(0, 255).astype(np.uint8)).resize((H_, H_), Image.BICUBIC), float)
        return (a[:, :W_] - 128) / 40
    mod = 1.0 + .07*big(14) + .04*big(4)
    xm = np.linspace(0, 11, W_)[None, :].repeat(H_, 0)
    track = sum(np.exp(-((xm - c)/.34)**2) for c in (.9, 2.1, 3.4, 4.6, 6.4, 7.6, 8.9, 10.1))   # bekas ban per lajur
    drip = sum(np.exp(-((xm - c)/.22)**2) for c in (1.5, 4.0, 7.0, 9.5)) * np.clip(big(3) + .3, 0, 1.6)
    mod *= 1 - .13*track - .17*drip
    rough = .92 - .2*track - .25*drip
    patch = Image.new('L', (W_, H_), 0); pd = ImageDraw.Draw(patch)
    for px0, py0, pw, ph in [(130, 300, 190, 260), (640, 1180, 250, 150), (380, 1650, 120, 190)]:
        pd.rectangle([px0, py0, px0+pw, py0+ph], fill=255)
    pm = np.array(patch.filter(ImageFilter.GaussianBlur(1.5)), float)/255
    edge = np.array(patch.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1)), float)/255
    mod *= 1 - .22*pm - .5*np.clip(edge*2, 0, 1)
    cr = Image.new('L', (W_, H_), 0); cd = ImageDraw.Draw(cr)
    for i in range(34):
        px_, py_ = rng.uniform(0, W_), rng.uniform(100, H_-500); ang_ = rng.uniform(1.1, 2.0) if i % 4 else rng.uniform(-.2, .2)
        pts = [(px_, py_)]
        for k in range(int(rng.uniform(8, 28))):
            ang_ += rng.uniform(-.55, .55); px_ += np.cos(ang_)*15; py_ += np.sin(ang_)*15; pts.append((px_, py_))
        cd.line(pts, fill=int(rng.uniform(140, 255)), width=int(rng.integers(1, 3)))
    cm = np.array(cr.filter(ImageFilter.GaussianBlur(.6)), float)/255
    mod *= 1 - .6*cm
    img(d * mod[..., None]).save(f'{TEX}/jalan_d.jpg', quality=80, optimize=True)
    n = fill(f'{CACHE}/aspal_n.jpg')
    n[..., 0] += 55*(np.roll(cm, 1, 1) - np.roll(cm, -1, 1))
    img(n).save(f'{TEX}/jalan_n.jpg', quality=82, optimize=True)
    arm = fill(f'{CACHE}/aspal_a.jpg'); arm[..., 1] = np.clip(rough - .15*pm, 0, 1)*255
    img(arm).resize((512, 1024), Image.LANCZOS).save(f'{TEX}/jalan_a.jpg', quality=80, optimize=True)
jalan()

# ---------- daftarkan material ----------
m('jalan', 'jalan', (1.08, 1.08, 1.1), 0.92, tile=6)
m('marka', 'marka', (.93, .93, .9), 0.65, tile=1.2); m('marka_kuning', 'marka', (.97, .73, .1), 0.65, tile=1.2)
m('kaca', 'kaca', (.13, .18, .23), 0.07, 0.3, tile=3)
m('logam', 'logam', (.68, .7, .72), 0.36, 0.9, tile=1.5); m('logam_gelap', 'logam', (.19, .2, .22), 0.5, 0.7, tile=1.5)
m('emas', 'emas', (.98, .78, .32), 0.28, 1.0, tile=1.0); m('kubah', 'kubah', (.13, .6, .46), 0.3, 0.55, tile=1.6)
for nm in [k for k in M if k.startswith('plastik_')]:
    m(nm, 'cat_mobil', M[nm]['col'], M[nm]['rough'], tile=1.6)
m('karet', 'karet', (.075, .075, .08), 0.9, tile=0.9); m('gelap', 'gelap', (.09, .085, .08), 0.9, tile=1.5)
m('kendaraan', None, (1, 1, 1), 0.24, 0.12, d='kendaraan'); m('kendaraan_hijau', None, (1, 1, 1), 0.24, 0.12, d='kendaraan_hijau')
m('fasad', None, (1, 1, 1), 0.7, d='fasad'); m('jendela', None, (1, 1, 1), 0.16, 0.1, d='fasad')
