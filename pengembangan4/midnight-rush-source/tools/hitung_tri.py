"""Perkiraan segitiga aktif (streaming sektor 80 m) untuk tiap tingkat kualitas."""
import json, math, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); W = f'{HERE}/../project/Assets/Resources/ArenaCikampek/World'
def hitung(tools, layout):
    info = json.load(open(f'{tools}/prefab_info.json')); sec = collections.Counter()
    for l in open(layout):
        f = l.split()
        if len(f) >= 6: sec[(int(float(f[1])//80), int(float(f[3])//80))] += info[f[0]][2]
    return sec
src = open(f'{HERE}/render_preview.py').read()
exec("import math\n" + src[src.index("lines = open"):src.index("def material")])
def puncak(sec, r):
    best = []
    for s in range(int(START), int(FINISH), 20):
        p, d = at(s); c = (p[0]+d[0]*100, p[1]+d[1]*100)
        best.append(sum(v for k, v in sec.items() if (k[0]*80+40-c[0])**2 + (k[1]*80+40-c[1])**2 < r*r))
    return max(best), sum(best)//len(best)
if len(sys.argv) > 1:
    print('sebelum (maks, rata):', [puncak(hitung(sys.argv[1], sys.argv[1]+'/../project/Assets/Resources/ArenaCikampek/World/layout.txt'), r) for r in (240, 310, 380)])
print('sesudah (maks, rata):', [puncak(hitung(HERE, f'{W}/layout.txt'), r) for r in (220, 270, 340)])
