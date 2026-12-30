"""Unduh foto tekstur PBR + langit HDRI (lisensi CC0: polyhaven.com, ambientcg.com).
Pakai: python3 unduh_tekstur.py [folder_cache]"""
import sys, io, os, zipfile, requests
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), 'cache')
os.makedirs(OUT, exist_ok=True)
S = requests.Session()
TEX = {'aspal': 'asphalt_02', 'tanah': 'red_dirt_mud_01', 'rumput': 'leafy_grass', 'beton': 'concrete_floor_worn_001',
       'paving': 'rectangular_paving', 'plaster': 'painted_plaster_wall', 'bata': 'red_brick_03', 'genteng': 'clay_roof_tiles_02',
       'genteng2': 'roof_09', 'seng': 'corrugated_iron_02', 'kulit': 'bark_brown_02', 'kelapa': 'palm_tree_bark',
       'kayu': 'rough_wood', 'rolling': 'painted_metal_shutter', 'kerikil': 'gravel_floor_02', 'keramik': 'floor_tiles_06'}
def get(item):
    name, pid = item
    files = S.get(f'https://api.polyhaven.com/files/{pid}').json()
    for src, suf in (('Diffuse', 'd'), ('nor_gl', 'n'), ('arm', 'a')):
        res = '2k' if name in ('aspal','tanah','rumput','beton','paving','bata','genteng','genteng2') else '1k'
        open(f'{OUT}/{name}_{suf}.jpg', 'wb').write(S.get(files[src][res]['jpg']['url']).content)
with ThreadPoolExecutor(6) as ex:
    list(ex.map(get, TEX.items()))
sky = S.get('https://api.polyhaven.com/files/kloofendal_48d_partly_cloudy_puresky').json()
open(f'{OUT}/langit.jpg', 'wb').write(S.get(sky['tonemapped']['url']).content)
for a in ('LeafSet009', 'LeafSet024'):
    z = S.get(f'https://ambientcg.com/get?file={a}_1K-JPG.zip').content
    zipfile.ZipFile(io.BytesIO(z)).extractall(f'{OUT}/{a}')
print('selesai ->', OUT)
