"""Susun tekstur game dari foto CC0: resize, atlas daun/pelepah/pisang/padi,
papan nama POI (dari katalog OSM) dan definisi material. Pakai: python3 buat_tekstur.py <cache>"""
import sys, os, json, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = sys.argv[1]
RES = f'{HERE}/../project/Assets/Resources/ArenaCikampek'
TEX = f'{RES}/Tex'; W = f'{RES}/World'
os.makedirs(TEX, exist_ok=True); os.makedirs(W, exist_ok=True)
random.seed(7)

def save(im, name, q=82):
    im.convert('RGB').save(f'{TEX}/{name}.jpg', quality=q, optimize=True)

# v0.7: resolusi tinggi (diffuse 2K untuk permukaan luas, 1K lainnya; normal setengahnya)
big = {'aspal', 'tanah', 'rumput', 'genteng', 'genteng2', 'bata', 'paving', 'beton'}
for n in ['aspal','tanah','rumput','beton','paving','plaster','bata','genteng','genteng2','seng','kulit','kelapa','kayu','rolling','kerikil','keramik']:
    s = 2048 if n in big else 1024
    d = Image.open(f'{CACHE}/{n}_d.jpg').convert('RGB')
    r = min(1.0, s / max(d.size))
    size = lambda k: (max(4, int(d.width * r * k)) // 4 * 4, max(4, int(d.height * r * k)) // 4 * 4)
    d = d.resize(size(1), Image.LANCZOS)
    if n in ('seng', 'rolling'): d = ImageEnhance.Brightness(d).enhance(1.35)
    if n == 'plaster': d = ImageEnhance.Brightness(d).enhance(1.25)
    d = d.filter(ImageFilter.UnsharpMask(1.2, 45, 2))
    save(d, n + '_d', 80)
    save(Image.open(f'{CACHE}/{n}_n.jpg').convert('RGB').resize(size(.5), Image.LANCZOS), n + '_n', 86)
    save(Image.open(f'{CACHE}/{n}_a.jpg').convert('RGB').resize(size(.25), Image.LANCZOS), n + '_a', 80)

# ---------- daun dari foto ----------
def leaves(setname):
    base = f'{CACHE}/{setname}/{setname}_1K-JPG'
    col = Image.open(base + '_Color.jpg').convert('RGB')
    op = Image.open(base + '_Opacity.jpg').convert('L')
    rgba = col.copy(); rgba.putalpha(op)
    # pisah tiap daun lewat komponen alpha
    small = op.resize((128, 128)).point(lambda v: 255 if v > 60 else 0)
    px = small.load(); seen = set(); out = []
    for y in range(128):
        for x in range(128):
            if px[x, y] and (x, y) not in seen:
                st = [(x, y)]; seen.add((x, y)); xs = []; ys = []
                while st:
                    a, b = st.pop(); xs.append(a); ys.append(b)
                    for c, e in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                        if 0 <= c < 128 and 0 <= e < 128 and px[c, e] and (c, e) not in seen:
                            seen.add((c, e)); st.append((c, e))
                if len(xs) > 40:
                    k = rgba.width / 128
                    out.append(rgba.crop((int(min(xs)*k), int(min(ys)*k), int((max(xs)+1)*k), int((max(ys)+1)*k))))
    return out

broad = leaves('LeafSet024'); bush = leaves('LeafSet009')

def paste(dst, leaf, cx, cy, h, ang, bright):
    w = max(2, int(leaf.width * h / leaf.height))
    l = leaf.resize((w, int(h)), Image.LANCZOS)
    r, g, b, a = l.split()
    rgb = ImageEnhance.Brightness(Image.merge('RGB', (r, g, b))).enhance(bright)
    rgb.putalpha(a)
    rgb = rgb.rotate(ang, expand=True, resample=Image.BICUBIC)
    dst.alpha_composite(rgb, (int(cx - rgb.width/2), int(cy - rgb.height/2)))

def bleed(im):
    """warna tepi disebar ke area transparan supaya mipmap tidak bergaris gelap"""
    a = im.getchannel('A')
    solid = Image.composite(im.convert('RGB'), Image.new('RGB', im.size, (0,0,0)), a.point(lambda v: 255 if v > 128 else 0))
    mean = [0,0,0,0]
    for r,g,b,al in im.resize((64,64)).getdata():
        if al > 128: mean[0]+=r; mean[1]+=g; mean[2]+=b; mean[3]+=1
    bg = Image.new('RGB', im.size, tuple(int(mean[i]/max(1,mean[3])) for i in range(3)))
    bg.paste(solid, (0,0), a.point(lambda v: 255 if v > 128 else 0))
    bg.putalpha(a)
    return bg

# gerumbul daun bundar
def cluster(src, n, name, hmin, hmax):
    S = 1024; im = Image.new('RGBA', (S, S), (0,0,0,0))
    for i in range(n):
        r = math.sqrt(random.random()) * S*0.40; t = random.random()*6.283
        paste(im, random.choice(src), S/2 + r*math.cos(t), S/2 + r*math.sin(t), random.uniform(hmin,hmax),
              math.degrees(-t) - 90 + random.uniform(-50,50), 0.75 + 0.55*i/n)
    bleed(im).save(f'{TEX}/{name}.png', optimize=True)
cluster(broad, 260, 'daun', 100, 165)
cluster(bush, 290, 'semak', 76, 125)

# pelepah kelapa: anak daun dari foto daun yang dipanjangkan (tulang sepanjang sumbu U)
def frond():
    im = Image.new('RGBA', (1024, 384), (0,0,0,0))
    leaf = broad[1]
    for i in range(46):
        x = 20 + i*21.5
        ln = 185 * math.sin(math.pi*min(.93, max(.12, i/47)))**.6
        for s in (1, -1):
            l = leaf.resize((17, int(ln)), Image.LANCZOS)
            r,g,b,a = l.split()
            rgb = ImageEnhance.Brightness(Image.merge('RGB',(r,g,b))).enhance(random.uniform(.55,.85)); rgb.putalpha(a)
            rot = rgb.rotate(-38*s + (0 if s > 0 else 180), expand=True, resample=Image.BICUBIC)
            cx = x + math.sin(math.radians(38))*ln/2; cy = 192 - s*math.cos(math.radians(38))*ln/2
            im.alpha_composite(rot, (int(cx-rot.width/2), int(max(0, cy-rot.height/2))))
    d = ImageDraw.Draw(im); d.line([(0,192),(1010,192)], fill=(120,135,60,255), width=9)
    bleed(im).save(f'{TEX}/pelepah.png', optimize=True)
frond()

def banana():
    im = Image.new('RGBA', (512, 256), (0,0,0,0)); d = ImageDraw.Draw(im)
    top = [(x, 128 - 112*math.sin(math.pi*(x/512))**.65) for x in range(0, 513, 8)]
    bot = [(x, 128 + 112*math.sin(math.pi*(x/512))**.65) for x in range(512, -1, -8)]
    d.polygon(top+bot, fill=(86,138,48,255))
    for x in range(-60, 512, 9):
        for s in (-1, 1):
            d.line([(x,128),(x+70,128+s*125)], fill=random.choice([(104,158,58,0),(70,118,40,0),(118,170,66,0)])[:3]+(0,), width=2) if False else None
    mask = im.getchannel('A')
    veins = Image.new('RGB', im.size, (82,132,46)); v = ImageDraw.Draw(veins)
    for x in range(-90, 520, 7):
        for s in (-1, 1):
            v.line([(x,128),(x+80,128+s*135)], fill=random.choice([(104,158,58),(66,112,38),(120,172,66),(92,144,50)]), width=3)
    v.line([(0,128),(512,128)], fill=(176,190,100), width=9)
    veins = veins.filter(ImageFilter.GaussianBlur(.7))
    for i in range(9):  # sobekan khas daun pisang
        x = random.randint(90,450); s = random.choice((-1,1))
        ImageDraw.Draw(mask).polygon([(x,128+s*14),(x+44,128+s*135),(x+55,128+s*135)], fill=0)
    veins.putalpha(mask); bleed(veins).save(f'{TEX}/pisang.png', optimize=True)
banana()

def tufts(name, cols, n, tip):
    im = Image.new('RGBA', (512,256), (0,0,0,0)); d = ImageDraw.Draw(im)
    for i in range(n):
        x = random.uniform(30,482); h = random.uniform(120,245); bend = random.uniform(-70,70)
        c = random.choice(cols); pts = [(x + bend*(t/8)**2, 256 - h*math.sin(t/8*1.45)) for t in range(9)]
        d.line(pts, fill=c+(255,), width=random.randint(3,6))
        if tip and random.random() < .3:
            ex, ey = pts[-1]
            for k in range(6): d.ellipse([ex+k*3-3, ey+k*5, ex+k*3+4, ey+k*5+9], fill=(196,170,80,255))
    bleed(im).save(f'{TEX}/{name}.png', optimize=True)
tufts('padi', [(104,148,44),(132,166,52),(82,126,36),(158,170,62)], 420, True)
tufts('ilalang', [(92,124,48),(118,140,60),(70,104,38),(150,150,84)], 260, False)

# bayangan kontak (kalikan)
sh = Image.new('L', (128,128), 255)
ImageDraw.Draw(sh).rectangle([20,20,108,108], fill=115)
save(sh.filter(ImageFilter.GaussianBlur(10)), 'bayang', 90)

# langit panorama
sky = Image.open(f'{CACHE}/langit.jpg').convert('RGB').resize((2048,1024), Image.LANCZOS)
def ridge(base_deg, amp_deg, color, seed, rough):
    """siluet pegunungan (periodik 360 derajat) digambar di atas horizon panorama"""
    rnd = random.Random(seed)
    waves = [(k, rnd.random()*6.28, rnd.uniform(.5,1.0)/k**.9) for k in (2,3,5,9,17,31)]
    norm = sum(w for _,_,w in waves)
    d = ImageDraw.Draw(sky); pts = []
    for x in range(0, 2049, 2):
        h = sum(w*math.sin(k*x/2048*6.28318+p) for k,p,w in waves)/norm
        deg = base_deg + amp_deg*h + rnd.uniform(-rough, rough)
        pts.append((x, 512 - deg*1024/180))
    d.polygon(pts + [(2048, 530), (0, 530)], fill=color)
ridge(5.2, 3.6, (128,152,176), 3, .03)
ridge(3.0, 2.2, (88,116,118), 9, .08)
ridge(1.3, 1.0, (58,86,54), 15, .28)
ImageDraw.Draw(sky).rectangle([0, 516, 2048, 1024], fill=(84,96,62))
sky.filter(ImageFilter.GaussianBlur(.6)).save(f'{TEX}/langit.jpg', quality=88)

# ---------- papan nama (atlas 2 kolom x 20 baris) ----------
def font(sz):
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']:
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default(sz)
GREEN=(12,98,60); BLUE=(20,62,140); RED=(172,30,34); YEL=(232,178,24); DARK=(30,34,40); WHITE=(250,250,246)
kat = json.load(open(f'{HERE}/../data-osm/katalog-penempatan.json'))['objek']
names = []
for o in kat:
    n = o['name']
    if o['kind'] in ('school','hospital','station','department_store','university','museum','hotel','supermarket','marketplace','fuel') and len(n) > 9 and n not in names:
        names.append(n)
fixed = [('PURWAKARTA ↓  6', GREEN), ('PURWAKARTA ↓  4', GREEN), ('PURWAKARTA ↓  2', GREEN), ('SELAMAT DATANG DI PURWAKARTA', GREEN),
         ('CIKAMPEK', GREEN), ('START CIKAMPEK', BLUE), ('FINISH PURWAKARTA', RED), ('GERBANG TOL CIKAMPEK', BLUE), ('GERBANG TOL JATILUHUR', BLUE),
         ('SPBU 24 JAM', RED), ('PASAR CIKAMPEK', YEL), ('WARUNG NASI SUNDA', RED), ('SATE MARANGGI PURWAKARTA', DARK), ('BENGKEL JAYA MOTOR', BLUE),
         ('TOKO SUMBER REZEKI', YEL), ('PANGKAS RAMBUT', DARK), ('BAKSO & MIE AYAM', RED), ('FOTOCOPY & ATK', BLUE), ('STASIUN PURWAKARTA', DARK), ('STASIUN CIBUNGUR', DARK)]
signs = fixed + [(n, {'school':BLUE,'hospital':GREEN}.get(next(o['kind'] for o in kat if o['name']==n), DARK)) for n in names]
signs = signs[:40]
while len(signs) < 40: signs.append(('CIKOPO - PURWAKARTA', GREEN))
atlas = Image.new('RGB', (1024, 1280), DARK); d = ImageDraw.Draw(atlas)
for i,(t,c) in enumerate(signs):
    x = (i%2)*512; y = (i//2)*64
    d.rectangle([x,y,x+511,y+63], fill=c); d.rectangle([x+5,y+5,x+506,y+58], outline=WHITE, width=3)
    sz = 34
    while d.textlength(t, font=font(sz)) > 480: sz -= 1
    d.text((x+256,y+32), t, font=font(sz), fill=DARK if c == YEL else WHITE, anchor='mm')
atlas.save(f'{TEX}/papan.jpg', quality=90)
json.dump([t for t,_ in signs], open(f'{W}/papan.json','w'), ensure_ascii=False)

# ---------- material ----------  (nama: albedo, normal, arm, warna sRGB, rough, metal, ubin meter, cut)
M = {}
def m(name, tex=None, col=(1,1,1), rough=1.0, metal=0.0, tile=2.0, cut=False, d=None):
    M[name] = dict(name=name, d=d or (tex+'_d' if tex else ''), n=tex+'_n' if tex else '', a=tex+'_a' if tex else '',
                   col=list(col), rough=rough, metal=metal, tile=tile, cut=cut)
m('aspal','aspal',(1.05,1.05,1.08),0.9,tile=6)
m('marka',None,(.93,.93,.9),0.6); m('marka_kuning',None,(.95,.72,.1),0.6)
m('tanah','tanah',(.84,.88,.80),1,tile=4)
m('kerikil','kerikil',(.8,.76,.7),1,tile=2.5)
m('rumput','rumput',(.70,.98,.52),1,tile=5)
m('lumpur','rumput',(.40,.52,.34),0.18,tile=5)
m('beton','beton',(1.5,1.48,1.42),0.95,tile=3); m('beton_gelap','beton',(.9,.9,.9),0.9,tile=3)
m('paving','paving',(1.05,1.0,.96),0.95,tile=2.5)
for nm,c in [('cat_putih',(1,.98,.94)),('cat_krem',(1,.9,.7)),('cat_hijau',(.66,.86,.66)),('cat_biru',(.62,.78,.93)),
             ('cat_pink',(.98,.74,.70)),('cat_kuning',(1,.83,.42)),('cat_oranye',(.96,.58,.34)),('cat_abu',(.74,.74,.76))]:
    m(nm,'plaster',c,0.9,tile=3)
m('bata','bata',tile=2)
m('genteng','genteng',(1,.95,.92),0.85,tile=2.2); m('genteng_tua','genteng2',(.95,.9,.88),0.9,tile=2.4)
m('genteng_biru','genteng2',(.35,.55,.85),0.6,tile=2.4)
m('seng','seng',(1.1,1.12,1.15),0.55,0.6,tile=2); m('seng_merah','seng',(.95,.35,.28),0.6,0.3,tile=2)
m('rolling','rolling',(.95,.97,1),0.55,0.4,tile=2)
m('kayu','kayu',(.82,.6,.42),0.8,tile=1.5); m('kulit','kulit',(1,.95,.9),1,tile=1.6); m('kulit_kelapa','kelapa',tile=1.4)
m('keramik','keramik',(1.1,1.1,1.1),0.4,tile=2.4)
m('kaca',None,(.09,.13,.17),0.06,0.25); m('logam',None,(.62,.64,.66),0.35,0.9); m('logam_gelap',None,(.14,.15,.17),0.45,0.7)
m('emas',None,(.95,.75,.3),0.25,1.0); m('kubah',None,(.12,.55,.42),0.22,0.55)
for nm,c,r in [('plastik_merah',(.78,.07,.08),.35),('plastik_putih',(.92,.92,.92),.35),('plastik_biru',(.08,.28,.7),.4),
               ('plastik_oranye',(.95,.45,.05),.45),('plastik_hijau',(.08,.45,.25),.4),('plastik_kuning',(.95,.76,.08),.4),('karet',(.05,.05,.055),.85),('gelap',(.07,.065,.06),.9)]:
    m(nm,None,c,r)
m('papan',None,(1,1,1),0.6,d='papan')
for nm in ('daun','semak','pelepah','pisang','padi','ilalang'):
    m(nm,None,(1,1,1),0.9,cut=True,d=nm)
exec(open(f'{HERE}/buat_livery.py', encoding='utf-8').read())
json.dump({'items': list(M.values())}, open(f'{W}/mats.json','w'), indent=0)
print('tekstur ok:', len(os.listdir(TEX)), 'file,', len(M), 'material,', len(signs), 'papan')

# ---------- v0.7: kecilkan ukuran berkas (dimensi tetap) ----------
import io, glob
for p in glob.glob(f'{TEX}/*.jpg'):
    if os.path.getsize(p) > 250_000:
        b = io.BytesIO(); Image.open(p).save(b, 'JPEG', quality=72, optimize=True, progressive=False)
        if b.tell() < os.path.getsize(p): open(p, 'wb').write(b.getvalue())
for n in ('daun', 'semak', 'pelepah'):
    p = f'{TEX}/{n}.png'
    Image.open(p).convert('RGBA').quantize(192, method=Image.Quantize.FASTOCTREE).save(p, optimize=True)
