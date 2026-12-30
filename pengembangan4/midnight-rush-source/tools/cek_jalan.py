"""Uji: tidak ada vertex objek (tinggi 0,15..4 m) yang masuk badan jalan. Pakai: python3 cek_jalan.py  (butuh numpy)"""
import json, struct, math, os, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); W = f'{HERE}/../project/Assets/Resources/ArenaCikampek/World'
d = open(f'{W}/prefabs.glb.bytes','rb').read(); jl = struct.unpack_from('<i', d, 12)[0]; g = json.loads(d[20:20+jl]); base = 28+jl
mesh = {}
for n in g['nodes']:
    vs = []
    for p in g['meshes'][n['mesh']]['primitives']:
        if g['materials'][p['material']]['name'] == 'bayang': continue
        a = g['accessors'][p['attributes']['POSITION']]; v = g['bufferViews'][a['bufferView']]
        vs.append(np.frombuffer(d, '<f4', a['count']*3, base+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3))
    mesh[n['name']] = np.concatenate(vs) * [1,1,-1]
src = open(f'{HERE}/render_preview.py').read()
a = src.index("lines = open"); b = src.index("def material")
exec("import math, json\n" + src[a:b])
road = np.array([at(s)[0] for s in np.arange(-80, FINISH+150, 1.0)])
cells = collections.defaultdict(list)
for p in road: cells[(int(p[0]//16), int(p[1]//16))].append(p)
worst = {}; count = 0
for l in open(f'{W}/layout.txt'):
    f = l.split(); name = f[0]; x, z, yaw, k = float(f[1]), float(f[3]), math.radians(float(f[4])), float(f[5])
    v = mesh[name]*k; v = v[(v[:,1] > .15) & (v[:,1] < 4.0)]
    if not len(v): continue
    wx = x + v[:,0]*math.cos(yaw) + v[:,2]*math.sin(yaw); wz = z - v[:,0]*math.sin(yaw) + v[:,2]*math.cos(yaw)
    near = [p for i in range(int((wx.min()-7)//16), int((wx.max()+7)//16)+1) for j in range(int((wz.min()-7)//16), int((wz.max()+7)//16)+1) for p in cells.get((i,j), [])]
    if not near: continue
    nr = np.array(near)
    dist = np.sqrt(((wx[:,None]-nr[None,:,0])**2 + (wz[:,None]-nr[None,:,1])**2).min(axis=1)).min()
    if dist < 6.5: worst[name] = min(dist, worst.get(name, 99)); count += 1
print('instance masuk koridor mobil (<6,5 m dari tengah):', count, {k: round(float(v),1) for k,v in worst.items()})
