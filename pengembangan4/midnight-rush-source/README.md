# Midnight Rush — Source (tanpa assets) + Arena Cikampek → Purwakarta (OSM)

## Update v0.7.0 — Arena Cikampek → Purwakarta: tekstur HD + livery foto

- **Livery foto** ditempel ke objek: angkot (biru & hijau), truk box "Sinar Pantura", bus
  "Warga Baru", fasad ruko, etalase warung, jendela rumah, baliho. Gambar sumber dibuat dengan AI
  (`tools/sumber-livery/`). Merek baliho/armada fiktif, tetapi logo pabrikan di muka angkot/truk ikut
  terbawa gambar; hapus bila akan dirilis komersial.
- **Tekstur PBR** diffuse 2K untuk permukaan luas; material warna polos sekarang bertekstur
  (cat, logam, karet ban, kubah mozaik, kaca, marka aus). Badan jalan satu tekstur utuh.
- **Geometri** lebih halus (silinder, bola, bevel, pohon, motor); kendaraan mengikuti siluet foto.
- **Objek baru**: truk, bus, baliho, angkot parkir, vegetasi pengisi lahan kosong.
- **Shader**: tonemap ACES, bayangan matahari (proyeksi ke tanah, kualitas Sedang/Tinggi), daun
  bergoyang, variasi warna tanah, kabut hangat (`MRCkPbr`, `MRCkSunShadow`).
- Versi 0.7.0 / versionCode 28.

**Beban**: segitiga sektor aktif maksimum (perkiraan `tools/hitung_tri.py`, tanpa bayangan)
±425 rb (Rendah), ±526 rb (Sedang), ±669 rb (Tinggi); sebelumnya ±283/400/488 rb. Jarak pandang
sedikit dipendekkan. **Belum diuji di HP**; kalau berat, pakai kualitas Rendah.

**Sudah dicek**: render Blender, objek vs badan jalan (`cek_jalan.py`), kompilasi C#
`MRCikampekWorld` terhadap DLL UnityEngine 2021.3 + stub, shader dengan glslang + stub URP.
**Belum dicek**: build Unity 6, tampilan shader asli di perangkat, FPS, memori.

**Pasang**: timpa `project/` ke project utama (folder `Models` dll. tetap punyamu), jalankan
`ShaderKeeper`, lalu `BuildSetup`. Model mobil pemain tidak ada di source ini dan tidak diubah.

**Bangun ulang aset** (Python 3.11): `unduh_tekstur.py cache` → `buat_tekstur.py cache` →
`buat_aset.py` → `buat_rute.py` (otomatis memanggil `tambah_objek.py`) → `cek_jalan.py`.

---


> **Update v0.6.0:** arena Cikampek → Purwakarta sudah jadi dan realistis (lihat bagian 6–7).
> Catatan di bawah tentang "stub" dan "objek ringan low-poly" sudah tidak berlaku.

Source ini untuk dikembangkan sendiri: **kode lengkap, assets besar game utama dikosongkan**,
plus data OpenStreetMap koridor Cikampek → Purwakarta dan aset arena barunya.

- Versi basis: **v0.5.0 realistis** (bundleVersion 0.5.0, versionCode 26),
  Unity 6 (6000.7.1f1) + URP, Android arm64 IL2CPP, landscape, UI Bahasa Indonesia.
- Isi zip: `project/` (kode + setting), `data-osm/` (data OSM mentah + bersih),
  README ini. Model yang ikut hanya prefab arena baru
  (`World/prefabs.glb.bytes`, lihat bagian 6). **Tidak ada** model mobil/dunia,
  tekstur besar, keystore, atau password.
- Folder assets yang dikosongkan (ada file penanda `KOSONG-ASSETS-TIDAK-DIIKUTKAN.txt`):
  `Assets/Resources/Models` (39 MB), `MRWorld` (18 MB), `Tex`, `Textures`, `UI`.
  Isi aslinya ada di project utama; salin balik folder itu kalau mau build utuh.
  Yang tetap ikut: `Assets/Resources/MRShaders` + `ShaderKeep` (shader, kecil),
  `Assets/Resources/OSM/cikampek-purwakarta.json` (data OSM), dan
  `Assets/Resources/ArenaCikampek/` (prefab, tata letak, tekstur).

---

## 1. Struktur game utuh

Satu scene saja (`Assets/Scenes/Main.unity`, hampir kosong). **Semua dibangun
lewat kode saat runtime** oleh `Bootstrap` di `Game.cs` — menu, HUD, trek,
mobil, kamera. Tidak ada prefab scene yang perlu diedit di Editor.

### Layar (enum `Screen` di Game.cs)
`Splash → Menu → Arena / Mobil / Garasi / Pengaturan → Balap → Hasil`
- **Menu utama**: profil pemain, saldo koin, tombol Mulai Balap / Pilih Arena /
  Pilih Mobil / Garasi / Pengaturan, preview mobil 3D showroom.
- **Pilih Arena**: 4 arena (semua terbuka, tanpa level/terkunci), thumbnail + subtitle.
- **Pilih Mobil**: preview showroom besar, kartu mobil horizontal, stat
  Kecepatan/Akselerasi/Handling/Nitro, tombol GUNAKAN MOBIL. Semua mobil terbuka.
- **Garasi**: ganti cat metalik (8 warna) + livery (4: Polos, Rushworks Slash,
  Volta Blocks, Neon GP Checker), preview langsung berubah.
- **Pengaturan**: kualitas grafik Rendah/Sedang/Tinggi, kredit/atribusi.
- **Balap**: countdown 3-2-1-GO, HUD (posisi, lap, speedometer, minimap,
  drift score, tombol GAS/REM/kiri/kanan/NITRO bulat, pause, ganti kamera,
  AUTOPLAY cheat), hasil/podium + koin, Balap Lagi / Kembali ke Menu.

### Mode & gameplay
- Balap 2 lap lawan 3 AI (spline pure-pursuit, stat mengikuti mobilnya).
  Mode Drift/Kejaran Polisi/Duel ada di konsep awal, belum jadi mode terpisah.
- Fisika arcade custom (`CarPhysics`), bukan WheelCollider: gas/rem/mundur,
  setir, drift, nitro (api biru + speed lines), asap ban, percikan tabrakan,
  skid mark, audio prosedural.
- **AUTOPLAY** (cheat pengembangan): mobil jalan sendiri pakai fisika asli,
  sentuh kontrol = ambil alih manual sementara.
- Kamera 2 mode tersimpan: **Medium chase** + **Kokpit POV** (dashboard,
  setir berputar, tangan jaket balap IK), tombol ganti kamera di HUD.

### Arena (5, definisi di `Arenas/ArenaDefs.cs`)
| Arena | Ciri |
|---|---|
| Kota Malam (KotaSenja) | aspal basah neon, trek kota lama (`Track.cs`), ±1,3 km |
| Jalan Tol | tol lebar 3 lajur, guardrail, ±3,3 km |
| Pegunungan | berkelok, pinus, elevasi, ±2,6 km |
| Ngarai Gurun | ngarai batu merah, debu, ±2,8 km |
| **Cikampek–Purwakarta** | rute OSM asli, aset Blender + PBR, sekali jalan 5,7 km, lihat bagian 6–7 |

Setiap arena: spline tertutup Catmull-Rom, grid start, minimap, AI 2 lap,
**banner WEB DEVELOPER wajib di start** (`StartBanner.cs`), pilihan tersimpan.

### Mobil
9 mobil sport bentuk asli (GLB CC BY, di folder Models yang dikosongkan di
source ini): Ferrari F40, BMW M4, Mercedes SLR, McLaren F1 LM, Lamborghini
Huracán EVO + Veneno, Skyline R34, Lancer Evo IX, Silvia S13. Dipakai pemain
**dan** lawan (grid bervariasi). Cat/livery per mobil, pilihan tersimpan.
Model dimuat `Resources.Load<GameObject>("Models/" + modelKey)` di `Car.cs`;
tanpa folder Models, mobil jatuh ke bodi prosedural cadangan.

### Save (`Core.cs`, JSON di persistentDataPath)
`midnight-rush-save.json`: koin, level, cat, livery, kualitas, best lap,
jumlah balap/menang, mode kamera, arena terpilih, mobil terpilih.
Tulis atomik (file .tmp lalu pindah), nilai di-clamp saat load (`Normalize`).

---

## 2. Struktur kode per folder + file

```
project/
  Assets/
    Scenes/Main.unity          satu-satunya scene (bootstrap)
    Scripts/                   semua logika game (runtime)
      Arenas/  Camera/  Graphics/  MRWorld/
    Editor/                    alat build/test (tidak masuk APK)
    Settings/                  aset URP (Mobile_RPAsset, renderer, volume)
    Shaders/                   shader neon lama
    Resources/
      MRShaders/               shader analitik sendiri (ikut di source ini)
      ShaderKeep/              material penjaga varian shader
      OSM/                     data arena Cikampek-Purwakarta (BARU)
      ArenaCikampek/           World/ (prefab, tata letak, rute) + Tex/
      Models/ MRWorld/ Tex/ Textures/ UI/   <- DIKOSONGKAN di source ini
    link.xml                   cegah managed stripping membuang tipe runtime
  ProjectSettings/             setting proyek (versi, ikon, input, URP)
  Packages/                    manifest + lock (URP, glTFast, dll)
data-osm/                      data OSM mentah + bersih + query Overpass
```

### Scripts/ (inti)
| File | Fungsi |
|---|---|
| `Game.cs` (1525) | **Otak game**: `Bootstrap` bangun semua layar/HUD/balap, `Show(Screen)`, `StartRace()`, AI lawan, countdown, hasil, `HoldButton` tombol tahan |
| `Core.cs` (269) | `SaveData`+`GameSave` (save JSON), `Palette` (cat/livery/kualitas), `Res` (material/tekstur runtime), `QualityApplier`, `AudioGen` |
| `Car.cs` (423) | `CarInput`, `CarPhysics` (fisika arcade murni), `CarRig` (muat GLB, roda berputar, BALIK ARAH MOBIL per model), `SkidTrail` |
| `Track.cs` (598) | `Spline`, `MeshBuilder`, `TrackBuilder` — trek + kota prosedural arena pertama |
| `CarMaterials.cs` | material PBR mobil: cat clearcoat+flake, kaca, ban, krom, lampu |
| `CarFx.cs` | partikel: asap ban, semprotan air, percikan, api nitro |
| `CarReflectionProbe.cs` | probe refleksi mengikuti mobil pemain |
| `PbrLibrary.cs` | 25 permukaan PBR prosedural runtime (albedo+normal+mask) + audit flat=0 |
| `GraphicsSetup.cs` | setup URP Android: HDR/MSAA/render scale aman GLES3, tier kualitas, speed FX |
| `ShadowTiers.cs` | bayangan per tier + `CarContactShadow` (bayangan kontak anti-melayang) |
| `ShowroomStage.cs` | panggung showroom/garasi 3D (mobil asli berputar) |
| `HudLayoutFix.cs` | tata letak HUD: tombol bulat, safe area notch |
| `UiKit.cs` | komponen UI kaca gelap + neon, sprite prosedural |
| `ChunkedMeshBuilder.cs` | mesh dipecah per chunk biar frustum culling jalan |
| `DiagLog.cs` | log diagnosis `[MR_DIAG]/[MR_SHADER]/[MR_CENSUS]` buat logcat |
| `QcBot.cs` | bot QC Linux (arg `-qcBot`), tidak dipakai di HP |
| `MRRaceCamera.cs` | kamera balap sekarang (kejar jarak tetap + kokpit) |

### Scripts/Arenas/
| File | Fungsi |
|---|---|
| `ArenaDefs.cs` | `ArenaId`, `ArenaDef`, `LightProfile`, daftar 4 arena + control points, `ArenaSave` |
| `ArenaBuilder.cs` | bangun arena dari ArenaDef: spline, jalan, marka, bahu, guardrail, grid |
| `ArenaProps.cs` | mesh prosedural: pinus, kaktus, batu, tiang lampu, gantry, gedung |
| `StartBanner.cs` | banner WEB DEVELOPER wajib di start semua arena |
| `ArenaCikampekPurwakarta.cs` | arena ke-5: rute + definisi |

### Scripts/Camera/
`CameraRig.cs` (pengatur mode+transisi), `ChaseCamMode.cs` (medium chase),
`CockpitCamMode.cs` + `CockpitBuilder.cs` (dashboard/setir), `CockpitGauges.cs`
(gauge), `CockpitTextures.cs` (tekstur dashboard prosedural), `DriverArms.cs`
(tangan IK jaket balap), `LimbMeshBuilder.cs` (mesh lengan), `CameraSwitchButton.cs`.

### Scripts/Graphics/
`DayLookFix.cs` (preset cahaya per arena, nama lama dipertahankan),
`DayHudTheme.cs` (tema HUD), `CityLife.cs` (dunia bergerak pinggir trek:
kendaraan/pohon/lampu, 1 material vertex-color, chunk 100 m),
`NeonDecor.cs` (dekor neon dari spline, lampu mobil, overlay hujan).

### Scripts/MRWorld/ (v0.5.0 realistis)
`MRWorld.cs`: dunia balap dari model GLB Blender + tekstur foto (folder
`Resources/MRWorld` dikosongkan di source ini), `MRGlb.cs`: pemuat GLB minimal
dari TextAsset tanpa importer.

### Editor/ (tidak masuk APK)
`BuildSetup.cs` (build APK batchmode, versi, signing dari env/file luar proyek),
`ShaderKeeper.cs` (**wajib jalan sebelum build**: daftarkan varian shader runtime
ke Always Included, kalau tidak shader hilang di HP), `FlowTest.cs` (test alur
menu→balap), `IconSetup.cs` (ikon+splash), `QcBuild.cs` (build Linux QC),
`MRWorldImport.cs` (setting import tekstur MRWorld).

### Shader
`Resources/MRShaders/`: `MRCar` (cat+refleksi analitik), `MRRoad` (aspal basah
genangan+neon), `MRSky`, `MRBuilding`, `MRCityWindow`, `MRGlow`, `MRLife`
(CityLife), `MRPano`, `MRPbr`, `MRRain`, `MRSurface`, `MRCommon.cginc`.
`Assets/Shaders/`: `NeonFx`, `NeonPuddleReflection` (lama).

---

## 3. Alur data / siapa manggil siapa

```
Main.unity -> Bootstrap.Awake (Game.cs)
  GameSave.Load() ................ baca save JSON (Core.cs)
  GraphicsSetup.Apply() .......... setting render aman Android GLES3
  DayLookFix / DayHudTheme ....... preset cahaya + tema HUD
  Show(Splash -> Menu) ........... ShowroomStage tampilkan mobil terpilih
  Pemain pilih Arena/Mobil/Garasi -> GameSave.Data berubah -> GameSave.Store()
  StartRace()
    ArenaDefs.Current ............ definisi arena terpilih
    ArenaBuilder / TrackBuilder .. bangun spline+jalan+props (atau MRWorld GLB)
    StartBanner .................. banner start
    CarRig.Create (pemain+3 AI) .. muat GLB Models/<key>, CarMaterials, CarFx
    MRRaceCamera / CameraRig ..... kamera medium/kokpit
    CityLife / NeonDecor ......... dunia pinggir trek
  Tiap frame balap:
    HoldButton -> CarInput -> CarPhysics.Step -> posisi mobil
    AI: pure-pursuit spline yang sama, stat dari mobilnya
    HUD: posisi/lap/speed/minimap/drift dari spline progress
  Finish -> ShowResults(): koin + bonus -> GameSave.Store()
```

Aturan render Android yang sudah terbukti (jangan dilanggar):
GLES3 saja, HDR mati, render scale 1, MSAA mati, post-processing mati di
Android — kalau dinyalakan, layar bertumpuk/ghosting dan dunia kosong di HP.
Shader runtime wajib terdaftar lewat `ShaderKeeper` sebelum build.

---

## 4. Cara patch

Patch = zip berisi folder `project/`; terapkan dengan menimpa file yang sama
di project utama, lalu build. Satu pengecualian tetap:
`UniversalRenderPipelineGlobalSettings.asset` versi stripping-mati
(`m_StripUnusedVariants: 0`) **jangan diterapkan** — build jadi berjam-jam.
Naikkan `bundleVersion` + `AndroidBundleVersionCode` tiap rilis, keystore
tetap yang sama biar APK bisa menimpa tanpa uninstall (save aman).

## 5. Cara build

Di VM ini semua perintah Unity lewat `~/workspace/karawang-game/unity-run.sh`
(/dev/shm kecil). Urutan: `ShaderKeeper.Run()` sekali → `BuildSetup` build APK
arm64 IL2CPP → verifikasi ukuran + sertifikat identik → upload Drive.
Signing: keystore permanen di luar proyek (`../signing/`), password dari env
`MR_KEYSTORE_PASS` atau file luar proyek — tidak ada di source ini.
Tanpa folder assets (Models/MRWorld/Tex/UI), APK tetap bisa dibuild tapi
mobil/dunia jatuh ke cadangan prosedural; salin balik assets untuk hasil utuh.

---

## 6. Arena Cikampek → Purwakarta (v0.6.0, sudah terpasang)

Arena ke-5, **balapan sekali jalan (point-to-point)** dari Cikampek ke Purwakarta.
Data jalan dan tempat: **© OpenStreetMap contributors (ODbL)**, atribusi tampil di Pengaturan/Kredit.

- **Rute**: jalan arteri asli 19,1 km (Ahmad Yani → Juanda → Cikopo Raya → Cibungur →
  Veteran → Sudirman → RE. Martadinata), diskala 0,3 → balapan 5,7 km. Tikungan dihaluskan
  (radius minimum ±57 m), elevasi datar.
- **Aset**: low-poly lama (6 chunk GLB vertex color) **sudah dibuang**, diganti 81 prefab
  buatan Blender dengan tekstur foto PBR CC0 (Poly Haven, ambientCG), daun/pelepah
  dari foto daun, langit HDRI + siluet pegunungan.
- **Tata letak**: 5.683 instance. 98 dari 267 objek katalog OSM dipasang di posisi relatifnya;
  169 sisanya berjarak > 420 m (skala game) dari rute, di luar jarak pandang.
  Daftarnya di `data-osm/laporan-penempatan.json`. Bentuk bangunan adalah template per
  kategori, bukan replika bangunan asli. Warung, rumah, sawah, pohon pengisi = karangan.
- **Performa**: dunia di-stream per sektor 80 m. Segitiga sektor aktif maksimum ±280 rb
  (Rendah), ±400 rb (Sedang), ±470 rb (Tinggi). **FPS belum diukur di HP.**

### File
| File | Fungsi |
|---|---|
| `Scripts/Arenas/ArenaCikampekPurwakarta.cs` | pemuat rute + definisi arena |
| `Scripts/MRWorld/MRCikampekWorld.cs` | dunia: streaming sektor, jalan, selokan, trotoar, langit |
| `Resources/MRShaders/MRCkPbr.shader`, `MRCkShadow.shader` | PBR (albedo+normal+ARM) + bayangan kontak |
| `Resources/ArenaCikampek/World/` | `prefabs.glb.bytes`, `layout.txt`, `route.txt`, `mats.json` |
| `Resources/ArenaCikampek/Tex/` | tekstur |
| `Editor/MRCikampekImport.cs` | import otomatis (sRGB/linear, ASTC 6x6) |

Ikut diubah: `Game.cs` (kartu arena ke-5, finis point-to-point, label sisa km, minimap,
kredit), `ArenaDefs.cs`, `Core.cs` (clamp arena 0..4; **perbaikan bug** clamp `carIndex`
0..5 → 0..8 sehingga 3 mobil terakhir bisa tersimpan), `DayLookFix.cs`, `QcBot.cs`,
`FlowTest.cs`, versi 0.6.0 / versionCode 27.

### Membangun ulang aset
```
pip install bpy==4.2.0 numpy==1.26.4 pillow requests   # Python 3.11
cd tools
python3 unduh_tekstur.py cache
python3 buat_tekstur.py cache
python3 buat_aset.py
python3 buat_rute.py
python3 cek_jalan.py                      # tidak boleh ada objek masuk badan jalan
python3 render_preview.py out 150,1330    # pratinjau (Blender Cycles)
```

## 7. Cara pasang + yang masih harus dites

1. Timpa folder `project/` ke project utama (folder `Models`, `MRWorld`, `Tex`, `Textures`,
   `UI` asli tetap dipakai; `UI/arena_cikampek.png` hanya menambah satu file).
2. Hapus `Assets/Resources/ArenaCikampek/objek-chunk*.glb` (+ `.meta`), `katalog-penempatan.json`
   dan `README-PEMETAAN-OBJEK.md` di project utama kalau masih ada (tidak dipakai lagi).
3. Jalankan `ShaderKeeper`, lalu `BuildSetup` seperti bagian 5.

**Sudah dicek** (tanpa Unity): kompilasi C# runtime terhadap DLL UnityEngine 2021.3 + stub
UI/URP (tidak ada error baru dibanding source asli), shader dengan glslang, kelengkapan
prefab/material/tekstur, objek vs badan jalan.

**Belum dicek**: build Unity 6, script Editor, jalan di HP Android, FPS, memori, rasa
kemudi/AI di rute ini. Pencahayaan di game tidak memakai bayangan ray-traced, jadi akan
lebih sederhana daripada render Blender.

Lanjutan yang disarankan: elevasi asli (DEM), bayangan matahari realtime, LOD bertingkat,
lalu lintas bergerak, mode Drift/Kejaran Polisi/Duel.
