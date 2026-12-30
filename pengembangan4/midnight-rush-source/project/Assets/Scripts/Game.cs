using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using MidnightRush.CameraSystem;
using MidnightRush.Arenas;
using MidnightRush.Graphics;

namespace MidnightRush
{
    // Tombol tahan (multi-touch): gas/rem/belok/nitro bersamaan.
    public class HoldButton : MonoBehaviour, IPointerDownHandler, IPointerUpHandler, IPointerExitHandler
    {
        public bool Held;
        Image img;
        Color normal, pressed;
        void Awake() { img = GetComponent<Image>(); }
        public void SetColors(Color n, Color p) { normal = n; pressed = p; if (img) img.color = n; }
        public void OnPointerDown(PointerEventData e) { Held = true; if (img) img.color = pressed; transform.localScale = Vector3.one * 0.94f; }
        public void OnPointerUp(PointerEventData e) { Held = false; if (img) img.color = normal; transform.localScale = Vector3.one; }
        public void OnPointerExit(PointerEventData e) { Held = false; if (img) img.color = normal; transform.localScale = Vector3.one; }
        // jeda / pindah layar saat tombol masih ditekan: jangan tersangkut 'tertahan'
        void OnDisable() { Held = false; if (img) img.color = normal; transform.localScale = Vector3.one; }
    }

    public class Bootstrap : MonoBehaviour
    {
        enum Screen { Splash, Menu, Arena, Mobil, Garasi, Pengaturan, Balap, Hasil }
        Screen screen = Screen.Splash;

        Camera cam;
        Canvas canvas;
        Font font;
        readonly Dictionary<Screen, GameObject> panels = new Dictionary<Screen, GameObject>();
        Text coinText, profileText;
        Image splashBar;

        // showroom (v0.2.0: ShowroomStage Lovable)
        GameObject showroom;
        ShowroomStage stage;
        CarRig showCar;
        float showAngle = 35f;
        CarReflectionProbe carProbe;
        float lastBrake, nitroSmooth;

        // race
        Spline spline;
        GameObject trackRoot;
        int builtArena = -1; float startOffset; float roadLimit = 5.95f; float roadHalf = 7f; float aiMaxSpeed = 52f;
        Text menuArenaText, mobilArenaText, carNameText, carSubText, carClassText, autoplayText;
        readonly Image[] statFills = new Image[4];
        readonly Text[] statTexts = new Text[4];
        readonly Outline[] carOutlines = new Outline[9];
        bool autoplay; float autoplayManualUntil = -1f;
        public static readonly string[] CarNames = { "VELOCE ROSSO", "BAVARIA GT", "STUTTGART S", "ALBION AERO", "TORO WEDGE", "ALSACE ROYALE", "STREET TUNER", "RALLY", "DRIFT" };
        public static readonly string[] CarSubs = { "Hyper Italia • elang kuning", "GT Jerman • puncak gunung", "Fastback Jerman • bintang lima", "Aero Inggris • swoosh miring", "Baji Italia • heksagon tanduk", "Hyper mewah • oval AR", "Tuner JDM • nomor 77", "Rally • nomor 21 • grip tanah", "Drift RWD • lingkaran asap" };
        // stat per kelas: maxSpeed m/s, akselerasi
        public static readonly float[,] CarStats = { {94,19},{85,16},{88,17.5f},{92,19},{96,18},{105,20},{75,15},{67,16.5f},{74,14.5f} };
        public static readonly float[,] CarScale = { {1.0f,0.94f,1.08f},{1.02f,0.98f,1.05f},{1.04f,1.0f,1.04f},{1.0f,0.92f,1.02f},{1.05f,0.9f,1.0f},{1.08f,0.96f,1.1f},{1.1f,0.97f,0.98f},{1.0f,1.1f,0.94f},{1.04f,0.95f,0.96f} };
        public static readonly string[] CarModelKeys = { "veloce_rosso","bavaria_gt","stuttgart_s","albion_aero","toro_wedge","alsace_royale","street_tuner","rally","drift" };
        public static readonly int[] CarPaintDef = { 1, 6, 0, 5, 7, 2, 4, 2, 5 }; readonly System.Collections.Generic.List<Image> arenaStrips = new System.Collections.Generic.List<Image>();
        public static readonly string[] ArenaNames = { "Kota Neon", "Jalan Tol", "Pegunungan", "Ngarai Gurun", "Cikampek-Purwakarta" };
        bool pointToPoint; float finishS;   // arena Cikampek-Purwakarta: sekali jalan
        CarRig playerRig; string playerModelKey;
        MRRaceCamera camRig;  // v0.4.2: kamera Kejar/Bumper, pemilik tunggal kamera balap
        CarPhysics player = new CarPhysics();
        readonly List<AICar> aiCars = new List<AICar>();
        SkidTrail skidL, skidR;
        enum RacePhase { Countdown, Racing, Finished }
        RacePhase phase;
        float countdownT, raceTime, lapTime, bestLapRace, finishTimer;
        int playerLap, playerIdx;
        float playerProgress, lastProgressS;
        float driftBanked;
        bool paused;
        Vector3 camPosSmooth;
        float camFov = 62f;
        float shake;

        // HUD refs
        Text hudPos, hudLap, hudSpeed, hudSpeedUnit, hudDrift, hudCount, hudMsg;
        RectTransform nitroBarBg;
        Image nitroFill;
        RectTransform minimapDots;
        Image[] mapDots;
        HoldButton btnLeft, btnRight, btnGas, btnBrake, btnNitro;
        GameObject pausePanel, hudRoot;

        // audio
        AudioSource engineSrc, fxSrc, driftSrc;
        AudioClip clipNitro, clipCrash, clipBeep, clipGo;

        // hasil
        Text hasilTitle, hasilBody;

        readonly List<Text> coinTexts = new List<Text>();
        Image nitroRing;
        Text hudPosTotal;

        // garasi/pengaturan label
        Text paintNameText, liveryNameText, qualityNameText, qualityDescText;
        readonly List<Image> paintSwatches = new List<Image>();

        class AICar
        {
            public CarRig Rig;
            public float S;          // jarak sepanjang spline
            public float Speed;
            public int CarIndex; public float Lane;       // offset lateral
            public float LaneTarget;
            public float Skill;      // 0.9..1.02
            public int Lap = 1;
            public float Progress;
            public bool Finished;
            public float FinishTime;
        }

        void Awake()
        {
            GameSave.Load();

            cam = Camera.main;
            if (cam == null)
            {
                var cg = new GameObject("Main Camera") { tag = "MainCamera" };
                cam = cg.AddComponent<Camera>();
                cg.AddComponent<AudioListener>();
            }
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.02f, 0.03f, 0.07f);
            cam.nearClipPlane = 0.15f;
            cam.farClipPlane = 900f;
            cam.fieldOfView = 62f;
            var camData = cam.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
            if (camData == null) camData = cam.gameObject.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
            camData.renderPostProcessing = true;
            // v0.2.0: HDR+bloom+ACES+grading dari GraphicsSetup (Lovable),
            // tier mengikuti pilihan kualitas tersimpan pemain.
            QualityApplier.Apply(GameSave.Data.quality);

            font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            BuildCanvas();
            BuildSplash(); BuildMenu(); BuildArena(); BuildMobil(); BuildGarasi(); BuildPengaturan(); BuildHud(); BuildHasil();
            BuildAudio();
            BuildShowroom();
            Show(Screen.Splash);
            Invoke(nameof(ToMenu), 2.4f);
        }

        // ================= UI helpers =================
        void BuildCanvas()
        {
            var go = new GameObject("Canvas");
            canvas = go.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = go.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1600, 900);
            scaler.matchWidthOrHeight = 0.5f;
            go.AddComponent<GraphicRaycaster>();
            if (FindObjectOfType<EventSystem>() == null)
            {
                var es = new GameObject("EventSystem");
                es.AddComponent<EventSystem>();
                es.AddComponent<StandaloneInputModule>();
            }
        }

        GameObject Panel(Screen s)
        {
            var go = new GameObject("Panel_" + s);
            go.transform.SetParent(canvas.transform, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one;
            rt.offsetMin = rt.offsetMax = Vector2.zero;
            // Semua layar memakai satu root fullscreen. CanvasGroup memastikan layar
            // nonaktif tidak ikut menerima raycast walaupun ada child Graphic aktif.
            go.AddComponent<CanvasGroup>();
            panels[s] = go;
            return go;
        }

        RectTransform Rect(Transform parent, string name, Vector2 anchorMin, Vector2 anchorMax,
            Vector2 offsetMin, Vector2 offsetMax)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin; rt.anchorMax = anchorMax;
            rt.offsetMin = offsetMin; rt.offsetMax = offsetMax;
            return rt;
        }

        Image Img(Transform parent, string name, Vector2 aMin, Vector2 aMax, Vector2 oMin, Vector2 oMax,
            Color color, Texture2D tex = null)
        {
            var rt = Rect(parent, name, aMin, aMax, oMin, oMax);
            var im = rt.gameObject.AddComponent<Image>();
            im.color = color;
            if (tex != null)
            {
                im.sprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                im.preserveAspect = false;
            }
            return im;
        }

        Text Txt(Transform parent, string text, int size, Color color, TextAnchor anchor,
            Vector2 aMin, Vector2 aMax, Vector2 oMin, Vector2 oMax, bool italic = true)
        {
            var rt = Rect(parent, "Txt", aMin, aMax, oMin, oMax);
            var t = rt.gameObject.AddComponent<Text>();
            t.font = font; t.text = text; t.fontSize = size; t.color = color;
            t.alignment = anchor;
            t.fontStyle = italic ? FontStyle.BoldAndItalic : FontStyle.Bold;
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            var sh = rt.gameObject.AddComponent<Shadow>();
            sh.effectColor = new Color(0, 0, 0, 0.75f);
            sh.effectDistance = new Vector2(2, -2);
            return t;
        }

        Button Btn(Transform parent, string label, Vector2 aMin, Vector2 aMax, Vector2 oMin, Vector2 oMax,
            System.Action onClick, bool primary = false, int fontSize = 40)
        {
            var rt = Rect(parent, "Btn_" + label, aMin, aMax, oMin, oMax);
            var im = rt.gameObject.AddComponent<Image>();
            UiKit.Style(im, UiKit.Round(14), primary ? UiKit.Cyan : new Color(0.02f, 0.07f, 0.15f, 0.72f));
            UiKit.Skew(im);
            if (!primary)
                UiKit.Skew(UiKit.Fill(rt, UiKit.RoundLine(14, 2.5f), new Color(0f, 0.85f, 1f, 0.75f), 0f, true));
            var btn = rt.gameObject.AddComponent<Button>();
            btn.targetGraphic = im;
            var colors = btn.colors;
            colors.highlightedColor = new Color(0.85f, 1f, 1f);
            colors.pressedColor = new Color(0.6f, 0.95f, 1f);
            colors.selectedColor = Color.white;
            btn.colors = colors;
            Txt(rt, label, fontSize, primary ? new Color(0.02f, 0.06f, 0.09f) : Color.white,
                TextAnchor.MiddleLeft, Vector2.zero, Vector2.one, new Vector2(34, 0), new Vector2(-10, 0));
            btn.onClick.AddListener(() => { PlayBeep(880f); onClick(); });
            return btn;
        }

        // pil koin kanan atas (semua layar ikut ter-update)
        void CoinPill(Transform parent)
        {
            var rt = Rect(parent, "Koin", Vector2.one, Vector2.one, Vector2.zero, Vector2.zero);
            UiKit.Pin(rt, Vector2.one, new Vector2(-170, -58), new Vector2(280, 70));
            var bg = rt.gameObject.AddComponent<Image>();
            UiKit.Style(bg, UiKit.Round(30), UiKit.Glass);
            var t = Txt(rt, "", 36, Palette.Gold, TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            coinTexts.Add(t);
        }

        // v0.2.0 (audit HUD): tombol kartu/swatch jangan memakai warna default
        // Button (biru royal saat ditekan, di luar palet).
        static void FixButtonColors(Button btn, bool primary = false)
        {
            var colors = btn.colors;
            colors.normalColor = Color.white;
            colors.highlightedColor = new Color(0.75f, 0.97f, 1f);
            colors.pressedColor = primary ? new Color(0.65f, 0.98f, 1f) : Palette.Cyan;
            colors.selectedColor = colors.highlightedColor;
            btn.colors = colors;
        }

        void Header(Transform parent, string title, System.Action back)
        {
            Img(parent, "HeaderBg", new Vector2(0, 1), new Vector2(1, 1), new Vector2(0, -116), Vector2.zero,
                new Color(0.01f, 0.03f, 0.07f, 0.72f));
            Img(parent, "HeaderGaris", new Vector2(0, 1), new Vector2(1, 1), new Vector2(0, -119), new Vector2(0, -116),
                new Color(0f, 0.85f, 1f, 0.55f));
            Btn(parent, "‹ KEMBALI", new Vector2(0, 1), new Vector2(0, 1),
                new Vector2(36, -94), new Vector2(286, -22), back, false, 32);
            Txt(parent, title, 56, Color.white, TextAnchor.MiddleLeft,
                new Vector2(0, 1), new Vector2(0.75f, 1), new Vector2(340, -108), new Vector2(0, -8));
            CoinPill(parent);
            RefreshCoins();
        }

        void RefreshCoins()
        {
            string s = "● " + GameSave.Data.coins.ToString("N0").Replace(",", ".");
            foreach (var ct in coinTexts) if (ct != null) ct.text = s;
            if (profileText != null)
                profileText.text = $"PEMBALAP 01\nLV {GameSave.Data.level}    {s} koin";
        }

        void Show(Screen s)
        {
            GraphicsSetup.SetSpeedFx(0f, 0f); nitroSmooth = 0f;
            screen = s;
            // Matikan semua layar lebih dulu, lalu aktifkan tepat satu layar.
            // SetActive(false) + CanvasGroup menutup render, input, dan raycast layar lama.
            foreach (var kv in panels)
            {
                bool active = kv.Key == s;
                var cg = kv.Value.GetComponent<CanvasGroup>();
                if (cg != null)
                {
                    cg.alpha = active ? 1f : 0f;
                    cg.interactable = active;
                    cg.blocksRaycasts = active;
                }
                kv.Value.SetActive(active);
            }
            if (panels.TryGetValue(s, out var activePanel))
                activePanel.transform.SetAsLastSibling();
            bool showroomVisible = s == Screen.Menu || s == Screen.Mobil || s == Screen.Garasi;
            if (showroom != null) showroom.SetActive(showroomVisible);
            // v0.2.1: framing showroom — garasi mobil kiri, menu/mobil mobil kanan
            if (stage != null) stage.SetFraming(garage: s == Screen.Garasi || s == Screen.Mobil);
            if (trackRoot != null) trackRoot.SetActive(s == Screen.Balap || s == Screen.Hasil);
            // fog/ambient showroom != trek: terapkan ulang tiap pindah layar
            if (showroomVisible && stage != null) stage.ApplyRoomSettings();
            if ((s == Screen.Balap || s == Screen.Hasil) && trackRoot != null) TrackBuilder.ApplyRaceSettings();
            if (carProbe != null) carProbe.gameObject.SetActive(false);
            RefreshCoins(); RefreshArenaLabels();
            ArenaSave.Selected = (ArenaId)Mathf.Clamp(GameSave.Data.arenaIndex, 0, 4);
            if (s == Screen.Balap || s == Screen.Hasil)
            {
                DayLookFix.EnterRace(trackRoot, spline, GameSave.Data.arenaIndex, roadHalf);
            }
            else DayLookFix.EnterShowroom();
        }

        void RefreshArenaLabels()
        {
            string n = ArenaNames[Mathf.Clamp(GameSave.Data.arenaIndex, 0, 4)];
            string laps = GameSave.Data.arenaIndex == 4 ? "Sprint 5,7 km" : "2 Lap";
            if (menuArenaText != null) menuArenaText.text = n + " • Balap Cepat • " + laps;
            if (mobilArenaText != null) mobilArenaText.text = "Arena: " + n + " • Mode: Balap Cepat • " + laps;
            for (int i = 0; i < arenaStrips.Count; i++)
                if (arenaStrips[i] != null) arenaStrips[i].color = i == GameSave.Data.arenaIndex
                    ? new Color(0f, 0.82f, 0.96f, 0.92f) : new Color(0.02f, 0.05f, 0.10f, 0.88f);
        }
        void SelectArena(int idx)
        {
            GameSave.Data.arenaIndex = Mathf.Clamp(idx, 0, 4); GameSave.Store();
            ArenaSave.Selected = (ArenaId)GameSave.Data.arenaIndex;
            RefreshArenaLabels(); PlayBeep(990f); Show(Screen.Mobil);
        }

        void ToMenu() { Show(Screen.Menu); }

        // ================= Layar =================
        void BuildSplash()
        {
            var p = Panel(Screen.Splash);
            Img(p.transform, "Bg", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                Color.white, Res.Ui("splash_bg"));
            Img(p.transform, "Gelap", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                new Color(0.01f, 0.02f, 0.05f, 0.45f));
            Txt(p.transform, "MIDNIGHT RUSH", 118, Color.white, TextAnchor.MiddleCenter,
                new Vector2(0.1f, 0.58f), new Vector2(0.9f, 0.58f), new Vector2(0, -70), new Vector2(0, 70));
            Txt(p.transform, "S T R E E T   R A C I N G", 42, Palette.Cyan, TextAnchor.MiddleCenter,
                new Vector2(0.1f, 0.50f), new Vector2(0.9f, 0.50f), new Vector2(0, -34), new Vector2(0, 34));
            Txt(p.transform, "Memuat arena…", 32, new Color(0.85f, 0.92f, 1f), TextAnchor.MiddleCenter,
                new Vector2(0.3f, 0.16f), new Vector2(0.7f, 0.16f), new Vector2(0, -26), new Vector2(0, 26), italic: false);
            var barBg = Img(p.transform, "BarBg", new Vector2(0.32f, 0.11f), new Vector2(0.68f, 0.11f),
                new Vector2(0, -9), new Vector2(0, 9), new Color(1, 1, 1, 0.18f));
            splashBar = Img(barBg.transform, "Bar", Vector2.zero, new Vector2(0, 1), Vector2.zero, Vector2.zero,
                Palette.Cyan);
        }

        void BuildMenu()
        {
            var p = Panel(Screen.Menu);
            var fade = Img(p.transform, "GelapKiri", Vector2.zero, new Vector2(0.55f, 1), Vector2.zero, Vector2.zero,
                new Color(0.004f, 0.015f, 0.045f, 0.92f));
            fade.sprite = UiKit.FadeRight;

            Txt(p.transform, "MIDNIGHT RUSH", 108, Color.white, TextAnchor.MiddleLeft,
                new Vector2(0.04f, 0.855f), new Vector2(0.6f, 0.855f), new Vector2(0, -64), new Vector2(0, 64));
            var garis = Img(p.transform, "GarisLogo", new Vector2(0.04f, 0.775f), new Vector2(0.11f, 0.775f),
                new Vector2(0, -5), new Vector2(0, 5), UiKit.Cyan);
            UiKit.Skew(garis, 1.2f);
            Txt(p.transform, "S T R E E T   R A C I N G", 36, UiKit.Cyan, TextAnchor.MiddleLeft,
                new Vector2(0.125f, 0.775f), new Vector2(0.55f, 0.775f), new Vector2(0, -28), new Vector2(0, 28));

            float y = 0.625f;
            Btn(p.transform, "MULAI BALAP", new Vector2(0.05f, y), new Vector2(0.34f, y),
                new Vector2(0, -56), new Vector2(0, 56), () => Show(Screen.Mobil), primary: true, fontSize: 52);
            y -= 0.135f;
            Btn(p.transform, "GARASI", new Vector2(0.045f, y), new Vector2(0.335f, y),
                new Vector2(0, -46), new Vector2(0, 46), () => Show(Screen.Garasi), false, 42);
            y -= 0.112f;
            Btn(p.transform, "PILIH ARENA", new Vector2(0.04f, y), new Vector2(0.33f, y),
                new Vector2(0, -46), new Vector2(0, 46), () => Show(Screen.Arena), false, 42);
            y -= 0.112f;
            Btn(p.transform, "PENGATURAN", new Vector2(0.035f, y), new Vector2(0.325f, y),
                new Vector2(0, -46), new Vector2(0, 46), () => Show(Screen.Pengaturan), false, 42);

            // profil pembalap
            var av = Rect(p.transform, "Avatar", Vector2.zero, Vector2.zero, Vector2.zero, Vector2.zero);
            UiKit.Pin(av, Vector2.zero, new Vector2(120, 100), new Vector2(120, 120));
            var avBg = av.gameObject.AddComponent<Image>();
            UiKit.Style(avBg, UiKit.Circle, UiKit.Glass);
            UiKit.Fill(av, UiKit.Ring, UiKit.Cyan, -6f);
            UiKit.Icon(av, UiKit.Circle, Color.white, 38, new Vector2(0, 16));
            UiKit.Icon(av, UiKit.Round(40), Color.white, 66, new Vector2(0, -28)).rectTransform.sizeDelta = new Vector2(66, 36);
            profileText = Txt(p.transform, "", 34, Color.white, TextAnchor.MiddleLeft,
                Vector2.zero, Vector2.zero, new Vector2(200, 62), new Vector2(760, 150));
            var lv = Img(p.transform, "LvBg", Vector2.zero, Vector2.zero, new Vector2(202, 48), new Vector2(520, 58),
                new Color(1, 1, 1, 0.16f));
            Img(lv.transform, "LvIsi", Vector2.zero, new Vector2(0.55f, 1), Vector2.zero, Vector2.zero, UiKit.Cyan);

            var arenaBg = Img(p.transform, "ArenaBg", new Vector2(1, 0), new Vector2(1, 0), new Vector2(-690, 40), new Vector2(-40, 108), UiKit.Glass);
            UiKit.Style(arenaBg, UiKit.Round(30), UiKit.Glass);
            menuArenaText = Txt(arenaBg.transform, "", 30, new Color(0.78f, 0.95f, 1f),
                TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, italic: false);
            CoinPill(p.transform);
        }

        void BuildArena()
        {
            var p = Panel(Screen.Arena);
            Img(p.transform, "Bg", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                new Color(0.02f, 0.035f, 0.07f, 1f));
            Header(p.transform, "PILIH ARENA", () => Show(Screen.Menu));
            string[] names = { "KOTA NEON", "JALAN TOL", "PEGUNUNGAN", "NGARAI GURUN", "CIKAMPEK – PURWAKARTA" };
            string[] subs = { "Malam hujan • neon", "Tol lebar • 3,4 km", "Sunset pesisir • 3,0 km", "Batu merah • 3,2 km", "Rute asli OSM • 5,7 km" };
            string[] imgs = { "arena_kota", "arena_tol", "arena_gunung", "arena_gurun", "arena_cikampek" };
            for (int i = 0; i < 5; i++)
            {
                int idx = i;
                float x0 = 0.035f + (i % 2) * 0.475f, y1 = 0.845f - (i / 2) * 0.27f;
                float width = i == 4 ? 0.93f : 0.455f;   // kartu ke-5 selebar layar
                var card = Img(p.transform, "Kartu" + i, new Vector2(x0, y1 - 0.25f), new Vector2(x0 + width, y1),
                    Vector2.zero, Vector2.zero, Color.white, Res.Ui(imgs[i]));
                var strip = Img(card.transform, "Strip", new Vector2(0, 0), new Vector2(1, 0.28f), Vector2.zero, Vector2.zero,
                    new Color(0.02f, 0.04f, 0.08f, 0.88f));
                arenaStrips.Add(strip);
                Txt(card.transform, names[i], 44, Color.white, TextAnchor.MiddleLeft,
                    new Vector2(0.04f, 0.02f), new Vector2(0.7f, 0.27f), Vector2.zero, Vector2.zero);
                Txt(card.transform, subs[i], 28, Palette.Cyan, TextAnchor.MiddleRight,
                    new Vector2(0.45f, 0.02f), new Vector2(0.96f, 0.27f), Vector2.zero, Vector2.zero, italic: false);
                var btn = card.gameObject.AddComponent<Button>();
                btn.targetGraphic = card;
                FixButtonColors(btn, primary: true);
                btn.onClick.AddListener(() => SelectArena(idx));
                Txt(card.transform, "▶ BALAP", 36, Palette.Cyan, TextAnchor.MiddleRight,
                    new Vector2(0.6f, 0.72f), new Vector2(0.96f, 0.97f), Vector2.zero, Vector2.zero);
            }
        }

        void BuildMobil()
        {
            var p = Panel(Screen.Mobil);
            // Fullscreen base: panel ini berdiri sendiri dan tidak memperlihatkan menu lama.
            Img(p.transform, "BgFull", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                new Color(0.012f, 0.022f, 0.045f, 0.34f));
            // Panel kanan transparan agar showroom 3D tetap terlihat di sisi kiri.
            SidePanel(p.transform, 0.27f);
            Img(p.transform, "GelapBawah", new Vector2(0, 0), new Vector2(1, 0.26f), Vector2.zero, Vector2.zero,
                new Color(0.01f, 0.02f, 0.05f, 0.62f));
            Header(p.transform, "PILIH MOBIL", () => Show(Screen.Menu));

            carNameText = Txt(p.transform, "STREET TUNER", 58, Color.white, TextAnchor.MiddleLeft,
                new Vector2(0.635f, 0.76f), new Vector2(0.98f, 0.76f), new Vector2(0, -40), new Vector2(0, 40));
            var badgeBg = Img(p.transform, "KelasBadge", new Vector2(0.64f, 0.688f), new Vector2(0.74f, 0.728f),
                Vector2.zero, Vector2.zero, Palette.Cyan);
            carClassText = Txt(badgeBg.transform, "KELAS S", 22, new Color(0.02f, 0.06f, 0.09f),
                TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            carSubText = Txt(p.transform, "Seimbang • RWD • Turbo", 24, new Color(0.80f, 0.92f, 1f), TextAnchor.MiddleLeft,
                new Vector2(0.752f, 0.708f), new Vector2(0.98f, 0.708f), new Vector2(0, -20), new Vector2(0, 20), italic: false);

            string[] statNames = { "KECEPATAN", "AKSELERASI", "HANDLING", "NITRO" };
            for (int i = 0; i < 4; i++)
            {
                float y = 0.625f - i * 0.068f;
                Txt(p.transform, statNames[i], 22, new Color(0.86f, 0.92f, 0.98f), TextAnchor.MiddleLeft,
                    new Vector2(0.64f, y + 0.026f), new Vector2(0.84f, y + 0.026f), new Vector2(0, -16), new Vector2(0, 16), italic: false);
                statTexts[i] = Txt(p.transform, "-", 24, Color.white, TextAnchor.MiddleRight,
                    new Vector2(0.84f, y + 0.026f), new Vector2(0.97f, y + 0.026f), new Vector2(0, -16), new Vector2(0, 16), italic: false);
                var bg = Img(p.transform, "StatBg" + i, new Vector2(0.64f, y - 0.008f), new Vector2(0.97f, y - 0.008f),
                    new Vector2(0, -8), new Vector2(0, 8), new Color(1, 1, 1, 0.14f));
                statFills[i] = Img(bg.transform, "StatFill" + i, Vector2.zero, new Vector2(0.75f, 1f),
                    Vector2.zero, Vector2.zero, Palette.Cyan);
            }
            Btn(p.transform, "GUNAKAN MOBIL  ▶", new Vector2(0.64f, 0.35f), new Vector2(0.955f, 0.35f),
                new Vector2(0, -40), new Vector2(0, 40), () => StartRace(), primary: true, fontSize: 42);
            mobilArenaText = Txt(p.transform, "Arena: Kota Senja • Mode: Balap Cepat • 2 Lap", 28,
                new Color(0.8f, 0.9f, 1f), TextAnchor.MiddleCenter,
                new Vector2(0.62f, 0.292f), new Vector2(0.98f, 0.292f), new Vector2(0, -20), new Vector2(0, 20), italic: false);
            mobilArenaText.fontSize = 24;

            // kartu 6 kelas: SEMUA TERBUKA sejak awal, bisa dipilih+dimainkan
            string[] cls = { "VELOCE\nROSSO", "BAVARIA\nGT", "STUTTGART\nS", "ALBION\nAERO", "TORO\nWEDGE", "ALSACE\nROYALE", "STREET\nTUNER", "RALLY", "DRIFT" };
            string[] cimg = { "car_hyper", "car_track", "car_muscle", "car_hyper", "car_drift", "car_track", "car_street", "car_rally", "car_drift" };
            for (int i = 0; i < 9; i++)
            {
                int idx = i;
                float x0 = 0.018f + i * 0.1085f;
                var card = Img(p.transform, "Kelas" + i, new Vector2(x0, 0.03f), new Vector2(x0 + 0.098f, 0.225f),
                    Vector2.zero, Vector2.zero, Color.white, Res.Ui(cimg[i]));
                var cardOl = card.gameObject.AddComponent<Outline>();
                cardOl.effectColor = new Color(0f, 0.90f, 1f, 0.0f);
                cardOl.effectDistance = new Vector2(3f, -3f);
                carOutlines[i] = cardOl;
                Img(card.transform, "Tepi", new Vector2(0, 0.965f), new Vector2(1, 1), Vector2.zero, Vector2.zero,
                    Palette.Cyan);
                Txt(card.transform, cls[i], 24, Color.white, TextAnchor.LowerCenter,
                    new Vector2(0, 0.03f), Vector2.one, Vector2.zero, Vector2.zero);
                var btn = card.gameObject.AddComponent<Button>();
                btn.targetGraphic = card; FixButtonColors(btn, primary: true);
                btn.onClick.AddListener(() => SelectCar(idx));
            }
            // v0.4.1: kalau ada model yang hidungnya terbalik, tekan sekali; tersimpan per model.
            Btn(p.transform, "BALIK ARAH MOBIL", new Vector2(0.03f, 0.29f), new Vector2(0.22f, 0.29f),
                new Vector2(0, -32), new Vector2(0, 32), () =>
                {
                    if (showCar != null) showCar.ToggleFlip();
                    // mobil balap dibuat ulang dengan arah baru
                    if (playerRig != null) { Destroy(playerRig.gameObject); playerRig = null; carProbe = null; }
                }, false, 26);
            RefreshCarLabels();
        }
        void SelectCar(int idx)
        {
            GameSave.Data.carIndex = Mathf.Clamp(idx, 0, 8); GameSave.Store();
            RefreshCarLabels(); PlayBeep(990f);
            int ci = GameSave.Data.carIndex;
            GameSave.Data.paintIndex = CarPaintDef[ci]; GameSave.Store();
            // ganti model showroom ke kelas terpilih (bukan cuma skala/cat)
            if (stage != null) { Destroy(stage.gameObject); stage = null; showroom = null; showCar = null; BuildShowroom(); stage.SetFraming(garage: screen == Screen.Mobil || screen == Screen.Garasi); }
            if (showCar != null) showCar.SetPaint(Palette.Paints[CarPaintDef[ci]].col);
            Debug.Log($"[MR_CAR] Mobil dipilih {CarNames[GameSave.Data.carIndex]}");
        }
        void RefreshCarLabels()
        {
            int i = Mathf.Clamp(GameSave.Data.carIndex, 0, 8);
            if (carNameText != null) carNameText.text = CarNames[i];
            if (carSubText != null) carSubText.text = CarSubs[i];
            float spd = CarStats[i, 0];
            float acc = CarStats[i, 1];
            string kelas = spd >= 95f ? "KELAS S" : spd >= 85f ? "KELAS A" : "KELAS B";
            if (carClassText != null) carClassText.text = kelas;
            float kmh = spd * 3.6f;
            float z100 = Mathf.Clamp(27.78f / Mathf.Max(10f, acc), 1.2f, 4.5f);
            float hnd = Mathf.Clamp(7.0f + (i == 7 ? 2.1f : i == 6 ? 1.6f : i == 4 ? 1.6f : 1.0f), 6.5f, 9.5f);
            float nit = Mathf.Clamp(7.2f + (spd - 65f) * 0.045f, 7.0f, 9.4f);
            float[] norm = { Mathf.Clamp01(kmh / 390f), Mathf.Clamp01(1f - (z100 - 1.1f) / 3.4f), hnd / 10f, nit / 10f };
            string[] fmt = {
                $"{Mathf.RoundToInt(kmh)} km/j",
                $"{z100:0.0} dtk".Replace(".", ","),
                $"{hnd:0.0}".Replace(".", ","),
                $"{nit:0.0}".Replace(".", ",")
            };
            for (int k = 0; k < 4; k++)
            {
                if (statFills[k] != null) statFills[k].rectTransform.anchorMax = new Vector2(Mathf.Max(0.08f, norm[k]), 1f);
                if (statTexts[k] != null) statTexts[k].text = fmt[k];
            }
            for (int c = 0; c < carOutlines.Length; c++)
                if (carOutlines[c] != null) carOutlines[c].effectColor = c == i ? Palette.Cyan : new Color(1, 1, 1, 0f);
        }

        void SidePanel(Transform parent, float bottom)
        {
            var bg = Img(parent, "PanelKanan", new Vector2(0.615f, bottom), new Vector2(0.985f, 0.87f), Vector2.zero, Vector2.zero, UiKit.Glass);
            UiKit.Style(bg, UiKit.Round(24), new Color(0.015f, 0.045f, 0.10f, 0.84f));
            UiKit.Fill(bg.transform, UiKit.RoundLine(24, 2f), new Color(0f, 0.8f, 1f, 0.55f), 0f, true);
        }

        void BuildGarasi()
        {
            var p = Panel(Screen.Garasi);
            Img(p.transform, "BgFull", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                new Color(0.012f, 0.022f, 0.045f, 0.34f));
            SidePanel(p.transform, 0.04f);
            Header(p.transform, "GARASI", () => Show(Screen.Menu));
            Txt(p.transform, "CAT METALIK", 38, Color.white, TextAnchor.MiddleLeft,
                new Vector2(0.64f, 0.765f), new Vector2(0.96f, 0.765f), new Vector2(0, -28), new Vector2(0, 28));
            paintNameText = Txt(p.transform, "", 30, Palette.Cyan, TextAnchor.MiddleLeft,
                new Vector2(0.64f, 0.715f), new Vector2(0.96f, 0.715f), new Vector2(0, -24), new Vector2(0, 24), italic: false);
            for (int i = 0; i < Palette.Paints.Length; i++)
            {
                int idx = i;
                float x0 = 0.64f + (i % 4) * 0.082f;
                float y1 = 0.675f - (i / 4) * 0.115f;
                var sw = Img(p.transform, "Cat" + i, new Vector2(x0, y1 - 0.095f), new Vector2(x0 + 0.072f, y1),
                    Vector2.zero, Vector2.zero, Palette.Paints[i].col);
                paintSwatches.Add(sw);
                var btn = sw.gameObject.AddComponent<Button>();
                btn.targetGraphic = sw;
                FixButtonColors(btn);
                btn.onClick.AddListener(() => SetPaint(idx));
            }
            Txt(p.transform, "LIVERY / STIKER", 38, Color.white, TextAnchor.MiddleLeft,
                new Vector2(0.64f, 0.415f), new Vector2(0.96f, 0.415f), new Vector2(0, -28), new Vector2(0, 28));
            liveryNameText = Txt(p.transform, "", 30, Palette.Magenta, TextAnchor.MiddleLeft,
                new Vector2(0.64f, 0.365f), new Vector2(0.96f, 0.365f), new Vector2(0, -24), new Vector2(0, 24), italic: false);
            for (int i = 0; i < 4; i++)
            {
                int idx = i;
                float x0 = 0.64f + i * 0.082f;
                var card = Img(p.transform, "Livery" + i, new Vector2(x0, 0.225f), new Vector2(x0 + 0.072f, 0.32f),
                    Vector2.zero, Vector2.zero,
                    i == 0 ? new Color(0.12f, 0.14f, 0.18f) : Color.white,
                    i == 0 ? null : Res.Tex($"livery{i - 1}_side"));
                if (i == 0)
                    Txt(card.transform, "POLOS", 24, Color.white, TextAnchor.MiddleCenter,
                        Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
                var btn = card.gameObject.AddComponent<Button>();
                btn.targetGraphic = card;
                FixButtonColors(btn);
                btn.onClick.AddListener(() => SetLivery(idx));
            }
            Btn(p.transform, "BALAP SEKARANG  ▶", new Vector2(0.64f, 0.115f), new Vector2(0.965f, 0.115f),
                new Vector2(0, -44), new Vector2(0, 44), () => StartRace(), primary: true, fontSize: 38);
            RefreshGarageLabels();
        }

        void SetPaint(int idx)
        {
            GameSave.Data.paintIndex = idx;
            GameSave.Store();
            if (showCar != null) showCar.SetPaint(Palette.Paints[idx].col);
            if (playerRig != null) playerRig.SetPaint(Palette.Paints[idx].col);
            RefreshGarageLabels();
            PlayBeep(990f);
        }

        void SetLivery(int idx)
        {
            GameSave.Data.liveryIndex = idx;
            GameSave.Store();
            if (showCar != null) showCar.SetLivery(idx);
            if (playerRig != null) playerRig.SetLivery(idx);
            RefreshGarageLabels();
            PlayBeep(990f);
        }

        void RefreshGarageLabels()
        {
            if (paintNameText != null)
                paintNameText.text = Palette.Paints[GameSave.Data.paintIndex].name;
            if (liveryNameText != null)
                liveryNameText.text = Palette.LiveryNames[GameSave.Data.liveryIndex];
            for (int i = 0; i < paintSwatches.Count; i++)
            {
                var c = Palette.Paints[i].col;
                paintSwatches[i].color = i == GameSave.Data.paintIndex
                    ? Color.Lerp(c, Color.white, 0.35f) : c;
            }
        }

        void BuildPengaturan()
        {
            var p = Panel(Screen.Pengaturan);
            Img(p.transform, "Bg", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                new Color(0.02f, 0.035f, 0.07f, 0.97f));
            Header(p.transform, "PENGATURAN", () => Show(Screen.Menu));
            Txt(p.transform, "KUALITAS GRAFIK", 44, Color.white, TextAnchor.MiddleCenter,
                new Vector2(0.25f, 0.72f), new Vector2(0.75f, 0.72f), new Vector2(0, -34), new Vector2(0, 34));
            qualityNameText = Txt(p.transform, "", 64, Palette.Cyan, TextAnchor.MiddleCenter,
                new Vector2(0.25f, 0.615f), new Vector2(0.75f, 0.615f), new Vector2(0, -46), new Vector2(0, 46));
            qualityDescText = Txt(p.transform, "", 30, new Color(0.85f, 0.92f, 1f), TextAnchor.MiddleCenter,
                new Vector2(0.15f, 0.50f), new Vector2(0.85f, 0.50f), new Vector2(0, -60), new Vector2(0, 60), italic: false);
            Btn(p.transform, "‹  TURUNKAN", new Vector2(0.24f, 0.34f), new Vector2(0.475f, 0.34f),
                new Vector2(0, -46), new Vector2(0, 46), () => SetQuality(GameSave.Data.quality - 1), false, 38);
            Btn(p.transform, "NAIKKAN  ›", new Vector2(0.525f, 0.34f), new Vector2(0.76f, 0.34f),
                new Vector2(0, -46), new Vector2(0, 46), () => SetQuality(GameSave.Data.quality + 1), true, 38);
            Txt(p.transform, "Progres (koin, cat, livery, kualitas, rekor) tersimpan otomatis di perangkat.",
                28, new Color(0.7f, 0.8f, 0.92f), TextAnchor.MiddleCenter,
                new Vector2(0.15f, 0.20f), new Vector2(0.85f, 0.20f), new Vector2(0, -30), new Vector2(0, 30), italic: false);
            var credit = Txt(p.transform, "Kredit model mobil (CC BY 4.0, diubah untuk Midnight Rush): Ferrari F40 by Black Snow; BMW M4 Competition by RES1N; Mercedes SLR McLaren by Car2022; McLaren F1 LM by No Limits; Lamborghini Huracán EVO by Galaxy Car Showroom; Lamborghini Veneno by Jonrss; Nissan Skyline R34 GT-R + Mazda RX-7 FD by Lexyc16; Mitsubishi Lancer Evo IX by Ilya; Nissan Silvia S13 by bagged_ls. Sumber Sketchfab. " + ArenaCikampekPurwakarta.Attribution + " Tekstur & langit: Poly Haven, ambientCG (CC0).",
                20, new Color(0.55f, 0.65f, 0.78f), TextAnchor.MiddleCenter,
                new Vector2(0.1f, 0.10f), new Vector2(0.9f, 0.10f), new Vector2(0, -44), new Vector2(0, 44), italic: false);
            credit.horizontalOverflow = HorizontalWrapMode.Wrap;   // atribusi OSM harus terlihat di layar
            RefreshQualityLabels();
        }

        void SetQuality(int q)
        {
            q = Mathf.Clamp(q, 0, 2);
            GameSave.Data.quality = q;
            GameSave.Store();
            QualityApplier.Apply(q);
            // v0.2.1: probe realtime hanya tier Tinggi (Low/Mid cubemap neon).
            // Bila naik ke Tinggi setelah probe dibuat dalam keadaan mati, buat ulang.
            if (carProbe != null && q == 2 && !carProbe.enabled && playerRig != null)
            {
                Destroy(carProbe.gameObject);
                carProbe = CarReflectionProbe.Create(playerRig.transform, ShowroomStage.CarLayer);
                carProbe.gameObject.SetActive(false);
            }
            if (carProbe != null) carProbe.IntervalFrames = 3;
            RefreshQualityLabels();
        }

        void RefreshQualityLabels()
        {
            if (qualityNameText == null) return;
            int q = GameSave.Data.quality;
            qualityNameText.text = Palette.QualityNames[q].ToUpper();
            qualityDescText.text = q == 2
                ? "Render 90% + FSR • HDR bloom + ACES • pantulan mobil real-time • motion blur nitro"
                : q == 1
                ? "Render 80% + FSR • HDR bloom + ACES • pantulan neon • partikel sedang"
                : "Render 70% + FSR • bloom hemat • tanpa bayangan • 30 fps • partikel hemat";
        }

        HoldButton HoldBtn(Transform parent, string label, int fontSize, Vector2 aMin, Vector2 aMax,
            Vector2 oMin, Vector2 oMax, Color normal, Color pressed, Color textColor)
        {
            var rt = Rect(parent, "Hold_" + label, aMin, aMax, oMin, oMax);
            var im = rt.gameObject.AddComponent<Image>();
            im.color = normal;
            var hb = rt.gameObject.AddComponent<HoldButton>();
            hb.SetColors(normal, pressed);
            Txt(rt, label, fontSize, textColor, TextAnchor.MiddleCenter,
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            return hb;
        }

        HoldButton GlassButton(Transform parent, string name, Sprite shape, Vector2 anchor, Vector2 center, Vector2 size,
            Color normal, Color pressed, Color line)
        {
            var rt = Rect(parent, "Hold_" + name, anchor, anchor, Vector2.zero, Vector2.zero);
            UiKit.Pin(rt, anchor, center, size);
            var im = rt.gameObject.AddComponent<Image>();
            UiKit.Style(im, shape, normal);
            im.raycastPadding = new Vector4(-18f, -18f, -18f, -18f);
            var hb = rt.gameObject.AddComponent<HoldButton>();
            hb.SetColors(normal, pressed);
            if (shape == UiKit.Circle) UiKit.Fill(rt, UiKit.Ring, line, -8f);
            else UiKit.Fill(rt, UiKit.RoundLine(28, 3.5f), line, 0f, true);
            return hb;
        }

        RectTransform GlassBox(Transform parent, string name, Vector2 anchor, Vector2 center, Vector2 size)
        {
            var rt = Rect(parent, name, anchor, anchor, Vector2.zero, Vector2.zero);
            UiKit.Pin(rt, anchor, center, size);
            var im = rt.gameObject.AddComponent<Image>();
            UiKit.Style(im, UiKit.Round(18), new Color(0.01f, 0.035f, 0.09f, 0.58f));
            im.raycastTarget = false;
            UiKit.Fill(rt, UiKit.RoundLine(18, 1.8f), new Color(0.55f, 0.82f, 1f, 0.40f), 0f, true);
            return rt;
        }

        void BuildHud()
        {
            var p = Panel(Screen.Balap);
            hudRoot = p;
            Vector2 tl = new Vector2(0, 1), tr = Vector2.one, bl = Vector2.zero, br = new Vector2(1, 0), bc = new Vector2(0.5f, 0);

            // posisi + lap kiri atas
            var pos = GlassBox(p.transform, "PosBg", tl, new Vector2(190, -92), new Vector2(300, 134));
            Txt(pos, "POSISI", 28, Color.white, TextAnchor.UpperLeft, Vector2.zero, Vector2.one, new Vector2(26, 0), new Vector2(0, -12));
            hudPos = Txt(pos, "1", 84, UiKit.Cyan, TextAnchor.LowerLeft, Vector2.zero, Vector2.one, new Vector2(28, 2), Vector2.zero);
            hudPosTotal = Txt(pos, "/4", 56, Color.white, TextAnchor.LowerLeft, Vector2.zero, Vector2.one, new Vector2(94, 10), Vector2.zero);
            var lapBox = GlassBox(p.transform, "LapBg", tl, new Vector2(455, -58), new Vector2(200, 66));
            hudLap = Txt(lapBox, "LAP 1/2", 34, Color.white, TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            // minimap
            minimapDots = GlassBox(p.transform, "MinimapBg", tl, new Vector2(190, -306), new Vector2(300, 264));
            mapDots = new Image[4];
            for (int i = 0; i < 4; i++)
            {
                var d = Img(minimapDots, "Dot" + i, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    i == 0 ? new Vector2(-17, -17) : new Vector2(-8, -8), i == 0 ? new Vector2(17, 17) : new Vector2(8, 8),
                    i == 0 ? UiKit.Cyan : Color.white);
                d.sprite = i == 0 ? UiKit.Arrow : UiKit.Circle;
                d.raycastTarget = false;
                mapDots[i] = d;
            }

            // jeda + autoplay kanan atas (tombol kamera ada di paling kanan)
            var jeda = Btn(p.transform, "", tr, tr, new Vector2(-300, -154), new Vector2(-208, -62), PauseRace, false, 40);
            DestroyImmediate(jeda.transform.Find("Deco").gameObject);
            DestroyImmediate(jeda.GetComponent<UiSkew>());
            jeda.name = "Btn_❚❚";
            UiKit.Style((Image)jeda.targetGraphic, UiKit.Circle, new Color(0.01f, 0.04f, 0.10f, 0.70f));
            UiKit.Fill(jeda.transform, UiKit.Ring, new Color(0.7f, 0.9f, 1f, 0.6f), -4f);
            UiKit.Icon(jeda.transform, UiKit.Pause, Color.white, 70, Vector2.zero);
            var apBtn = Btn(p.transform, "AUTOPLAY: MATI", tr, tr,
                new Vector2(-610, -140), new Vector2(-340, -76), ToggleAutoplay, false, 24);
            autoplayText = apBtn.GetComponentInChildren<Text>();

            // panel kecepatan tengah bawah
            var spd = GlassBox(p.transform, "SpeedBg", bc, new Vector2(0, 105), new Vector2(340, 170));
            foreach (float x in new[] { -188f, 188f })
            {
                var g = Img(p.transform, "GarisSpeed", bc, bc, new Vector2(x - 3, 30), new Vector2(x + 3, 170), UiKit.Cyan);
                UiKit.Skew(g, x < 0 ? 0.3f : -0.3f);
            }
            hudSpeed = Txt(spd, "0", 92, Color.white, TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, new Vector2(0, 40), Vector2.zero);
            hudSpeedUnit = Txt(spd, "KM/JAM", 26, new Color(0.75f, 0.88f, 1f), TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, new Vector2(0, 0), new Vector2(0, -104));
            var nitroBg = Img(spd, "NitroBg", new Vector2(0.08f, 0), new Vector2(0.92f, 0), new Vector2(0, 12), new Vector2(0, 20),
                new Color(1, 1, 1, 0.16f));
            nitroBarBg = nitroBg.rectTransform;
            nitroFill = Img(nitroBg.transform, "NitroFill", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, UiKit.Cyan);

            hudDrift = Txt(p.transform, "", 46, Palette.Magenta, TextAnchor.MiddleCenter,
                bc, bc, new Vector2(-300, 215), new Vector2(300, 275));
            hudCount = Txt(p.transform, "", 200, Color.white, TextAnchor.MiddleCenter,
                new Vector2(0.3f, 0.55f), new Vector2(0.7f, 0.55f), new Vector2(0, -130), new Vector2(0, 130));
            hudMsg = Txt(p.transform, "", 54, Palette.Gold, TextAnchor.MiddleCenter,
                new Vector2(0.2f, 0.74f), new Vector2(0.8f, 0.74f), new Vector2(0, -44), new Vector2(0, 44));

            // kontrol sentuh sesuai konsep "ide tombol kontrol mobile"
            var glass = new Color(0.01f, 0.05f, 0.12f, 0.55f);
            var press = new Color(0f, 0.75f, 0.95f, 0.80f);
            var neon = new Color(0.15f, 0.85f, 1f, 0.95f);
            btnLeft = GlassButton(p.transform, "‹", UiKit.Circle, bl, new Vector2(180, 180), new Vector2(218, 218), glass, press, neon);
            UiKit.Icon(btnLeft.transform, UiKit.Left, Color.white, 140, new Vector2(-4, 0));
            btnRight = GlassButton(p.transform, "›", UiKit.Circle, bl, new Vector2(440, 180), new Vector2(218, 218), glass, press, neon);
            UiKit.Icon(btnRight.transform, UiKit.Right, Color.white, 140, new Vector2(4, 0));

            btnBrake = GlassButton(p.transform, "REM", UiKit.Round(28), br, new Vector2(-405, 172), new Vector2(190, 254),
                glass, new Color(0.9f, 0.12f, 0.2f, 0.85f), new Color(0.8f, 0.88f, 1f, 0.65f));
            UiKit.Icon(btnBrake.transform, UiKit.Brake, Color.white, 110, new Vector2(0, 30));
            Txt(btnBrake.transform, "REM", 40, Color.white, TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, Vector2.zero, new Vector2(0, -140));

            btnGas = GlassButton(p.transform, "GAS", UiKit.Round(28), br, new Vector2(-175, 200), new Vector2(214, 310),
                new Color(0f, 0.42f, 0.62f, 0.62f), press, neon);
            UiKit.Icon(btnGas.transform, UiKit.Gas, Color.white, 130, new Vector2(0, 40));
            Txt(btnGas.transform, "GAS", 46, Color.white, TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, Vector2.zero, new Vector2(0, -160));

            btnNitro = GlassButton(p.transform, "⚡\nNITRO", UiKit.Circle, br, new Vector2(-175, 478), new Vector2(188, 188),
                new Color(0f, 0.16f, 0.36f, 0.68f), press, new Color(0.4f, 0.7f, 1f, 0.35f));
            nitroRing = UiKit.Fill(btnNitro.transform, UiKit.Ring, UiKit.Cyan, -8f);
            nitroRing.type = Image.Type.Filled; nitroRing.fillMethod = Image.FillMethod.Radial360;
            nitroRing.fillOrigin = (int)Image.Origin360.Top; nitroRing.fillClockwise = true;
            UiKit.Icon(btnNitro.transform, UiKit.Bolt, Color.white, 92, new Vector2(0, 22));
            Txt(btnNitro.transform, "NITRO", 30, Color.white, TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, Vector2.zero, new Vector2(0, -96));

            // panel jeda
            pausePanel = new GameObject("PanelJeda");
            pausePanel.transform.SetParent(p.transform, false);
            var prt = pausePanel.AddComponent<RectTransform>();
            prt.anchorMin = Vector2.zero; prt.anchorMax = Vector2.one;
            prt.offsetMin = prt.offsetMax = Vector2.zero;
            Img(pausePanel.transform, "Gelap", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                new Color(0.01f, 0.02f, 0.05f, 0.78f));
            Txt(pausePanel.transform, "JEDA", 84, Color.white, TextAnchor.MiddleCenter,
                new Vector2(0.3f, 0.70f), new Vector2(0.7f, 0.70f), new Vector2(0, -60), new Vector2(0, 60));
            Btn(pausePanel.transform, "LANJUTKAN", new Vector2(0.36f, 0.52f), new Vector2(0.64f, 0.52f),
                new Vector2(0, -46), new Vector2(0, 46), ResumeRace, primary: true, fontSize: 42);
            Btn(pausePanel.transform, "ULANG BALAP", new Vector2(0.36f, 0.38f), new Vector2(0.64f, 0.38f),
                new Vector2(0, -46), new Vector2(0, 46), () => { ResumeRace(); StartRace(); }, false, 42);
            Btn(pausePanel.transform, "KELUAR KE MENU", new Vector2(0.36f, 0.24f), new Vector2(0.64f, 0.24f),
                new Vector2(0, -46), new Vector2(0, 46), ExitRace, false, 42);
            pausePanel.SetActive(false);

            // skala tinggi layar + safe area (penataan tombol sudah dilakukan di atas)
            HudLayoutFix.Apply(canvas, hudRoot.GetComponent<RectTransform>(),
                null, null, null, null, null, null, null, null);
            HudLayoutFix.AddCameraButton(hudRoot.transform, () => { if (camRig != null) camRig.Toggle(); });
        }

        void BuildHasil()
        {
            var p = Panel(Screen.Hasil);
            Img(p.transform, "Gelap", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                new Color(0.01f, 0.02f, 0.05f, 0.72f));
            hasilTitle = Txt(p.transform, "FINIS!", 110, Color.white, TextAnchor.MiddleCenter,
                new Vector2(0.2f, 0.76f), new Vector2(0.8f, 0.76f), new Vector2(0, -80), new Vector2(0, 80));
            hasilBody = Txt(p.transform, "", 42, new Color(0.9f, 0.95f, 1f), TextAnchor.MiddleCenter,
                new Vector2(0.2f, 0.30f), new Vector2(0.8f, 0.68f), Vector2.zero, Vector2.zero, italic: false);
            Btn(p.transform, "BALAP LAGI", new Vector2(0.27f, 0.16f), new Vector2(0.485f, 0.16f),
                new Vector2(0, -48), new Vector2(0, 48), StartRace, primary: true, fontSize: 44);
            Btn(p.transform, "KEMBALI KE MENU", new Vector2(0.515f, 0.16f), new Vector2(0.73f, 0.16f),
                new Vector2(0, -48), new Vector2(0, 48), ExitRace, false, 44);
        }

        // ================= Showroom =================
        void BuildShowroom()
        {
            // v0.2.0: ruangan showroom 3D Lovable (lantai basah + pantulan mobil,
            // strip lampu, rim light cyan/magenta, probe ruangan). Kamera tetap
            // dikendalikan Bootstrap.Update (panel UI beda sisi per layar).
            // v0.3.1: showroom/garasi/pilih mobil menampilkan model ASLI kelas terpilih
            stage = ShowroomStage.Create(cam, "Models/CarPlayer",
                Palette.Paints[GameSave.Data.paintIndex].col, GameSave.Data.liveryIndex,
                CarModelKeys[Mathf.Clamp(GameSave.Data.carIndex, 0, 8)]);
            showroom = stage.gameObject;
            showCar = stage.Rig;
        }

        // ================= Audio =================
        void BuildAudio()
        {
            engineSrc = gameObject.AddComponent<AudioSource>();
            engineSrc.clip = AudioGen.Engine();
            engineSrc.loop = true; engineSrc.volume = 0f; engineSrc.playOnAwake = false;
            fxSrc = gameObject.AddComponent<AudioSource>();
            driftSrc = gameObject.AddComponent<AudioSource>();
            driftSrc.clip = AudioGen.Noise("drift", 1f, 0f, 0.55f);
            driftSrc.loop = true; driftSrc.volume = 0f; driftSrc.playOnAwake = false;
            clipNitro = AudioGen.Noise("nitro", 0.7f, 1.6f, 0.35f);
            clipCrash = AudioGen.Noise("crash", 0.45f, 3.2f, 0.22f);
            clipBeep = AudioGen.Beep(660f, 0.22f);
            clipGo = AudioGen.Beep(1180f, 0.5f);
        }

        void PlayBeep(float freq)
        {
            if (fxSrc != null) fxSrc.PlayOneShot(freq > 1000f ? clipGo : clipBeep, 0.5f);
        }

        // ================= Balap =================
        bool startingRace;
        public void StartRace()
        {
            if (startingRace) return;
            startingRace = true;
            Debug.Log($"[MR_RACE] StartRace enter arena={GameSave.Data.arenaIndex} car={GameSave.Data.carIndex}");
            try
            {
            // v0.3.0: 4 arena day look. Kota Senja = trek lama; 3 arena baru
            // geometri Lovable ArenaBuilder, fisika/AI/lap tetap sistem lama.
            int arenaIdx = Mathf.Clamp(GameSave.Data.arenaIndex, 0, 4);
            ArenaSave.Selected = (ArenaId)arenaIdx;
            if (builtArena != arenaIdx)
            {
                if (trackRoot != null) Destroy(trackRoot);
                trackRoot = null; spline = null; minimapTex = null;
                var oldMap = minimapDots.Find("TrekMap"); if (oldMap != null) Destroy(oldMap.gameObject);
                if (arenaIdx == 0)
                {
                    spline = TrackBuilder.MakeSpline();
                    trackRoot = new GameObject("KotaSenja");   // v0.5: dunia dari MRWorld
                    startOffset = 0f; roadLimit = Spline.RoadHalfWidth - 1.05f; aiMaxSpeed = 52f; roadHalf = Spline.RoadHalfWidth;
                }
                else if (arenaIdx == 4)
                {
                    // Cikampek -> Purwakarta: dunia sendiri (MRCikampekWorld), point-to-point
                    var def = ArenaDefs.Get(ArenaId.CikampekPurwakarta);
                    var route = ArenaCikampekPurwakarta.Load();
                    trackRoot = new GameObject("MR_Arena_" + def.key);
                    spline = new Spline(def.controlPoints(), 48);
                    startOffset = route.start;
                    roadLimit = def.halfWidth + def.shoulder * 0.55f; roadHalf = def.halfWidth;
                    aiMaxSpeed = def.aiMaxSpeed;
                    spline.SampleAt(startOffset - 13f, out var gp, out var gt, out _);
                    Vector3 gr = Vector3.Cross(Vector3.up, gt).normalized;
                    StartBanner.Place(trackRoot.transform, gp, gt, gr, def.halfWidth + def.shoulder, gp.y, ahead: 27f, side: 1f, suffix: "_" + def.key);
                }
                else
                {
                    var def = ArenaDefs.Get((ArenaId)arenaIdx);
                    var rt = ArenaBuilder.Build(def);
                    trackRoot = rt.root;
                    MidnightRush.World.MRWorld.HideOld(trackRoot);   // v0.5: dekor lama dimatikan
                    spline = new Spline(def.controlPoints(), 48);
                    startOffset = rt.startDist;
                    roadLimit = def.halfWidth + def.shoulder * 0.55f; roadHalf = def.halfWidth;
                    aiMaxSpeed = def.aiMaxSpeed;
                    // banner Idin WAJIB di start setiap arena, menghadap grid
                    spline.SampleAt(startOffset - 13f, out var gp, out var gt, out _);
                    Vector3 gr = Vector3.Cross(Vector3.up, gt).normalized;
                    StartBanner.Place(trackRoot.transform, gp, gt, gr, def.halfWidth + def.shoulder, gp.y, ahead: 27f, side: 1f, suffix: "_" + def.key);
                    if (arenaIdx == 1)
                        StartBanner.Place(trackRoot.transform, gp, gt, gr, def.halfWidth + def.shoulder, gp.y, ahead: 57f, side: -1f, suffix: "_tol_kiri");
                }
                if (arenaIdx == 4) MidnightRush.World.MRCikampekWorld.Build(trackRoot, spline);
                else MidnightRush.World.MRWorld.Build(trackRoot, arenaIdx);
                builtArena = arenaIdx;
                Debug.Log($"[MR_ARENA] Balap arena {ArenaNames[arenaIdx]} panjang {spline.Length:0} m startOffset {startOffset:0}");
            }
            if (spline == null || spline.Pts == null || spline.Pts.Length < 2)
                throw new System.InvalidOperationException("Spline arena kosong.");
            pointToPoint = arenaIdx == 4;
            finishS = pointToPoint ? ArenaCikampekPurwakarta.Load().finish : 0f;
            BuildMinimapTexture();

            string wantKey = CarModelKeys[Mathf.Clamp(GameSave.Data.carIndex,0,8)];
            if (playerRig != null && playerModelKey != wantKey)
            { Destroy(playerRig.gameObject); playerRig = null; carProbe = null; }
            if (playerRig == null)
            {
                playerModelKey = wantKey;
                playerRig = CarRig.Create("CarPlayer", Palette.Paints[GameSave.Data.paintIndex].col,
                    GameSave.Data.liveryIndex, isPlayer: true, modelKey: wantKey);
                skidL = new SkidTrail(null); skidR = new SkidTrail(null);
            }
            // v0.2.0: reflection probe mengikuti mobil pemain (cat metalik tidak hitam)
            if (carProbe == null)
                carProbe = CarReflectionProbe.Create(playerRig.transform, ShowroomStage.CarLayer);
            carProbe.Target = playerRig.transform;
            carProbe.gameObject.SetActive(false);
            playerRig.SetPaint(Palette.Paints[GameSave.Data.paintIndex].col);
            { int ci = Mathf.Clamp(GameSave.Data.carIndex,0,8);
              playerRig.transform.localScale = new Vector3(CarScale[ci,0], CarScale[ci,1], CarScale[ci,2]); }
            playerRig.SetLivery(GameSave.Data.liveryIndex);

            // bersihkan AI lama
            foreach (var ai in aiCars) if (ai.Rig != null) Destroy(ai.Rig.gameObject);
            aiCars.Clear();
            // lawan memakai mobil beragam dari roster 9 (bukan kembar):
            // tiap AI mobil beda, beda siluet skala/cat, stat mengikuti mobilnya
            int[] aiCarIdx = { 0, 4, 7 }; // Veloce Rosso, Toro Wedge, Rally
            if (aiCarIdx[0] == GameSave.Data.carIndex) aiCarIdx[0] = 5;
            for (int i = 0; i < 3; i++)
            {
                int ci = aiCarIdx[i];
                var rig = CarRig.Create("CarAI", Palette.Paints[CarPaintDef[ci]].col, (i % 3) + 1, isPlayer: false, modelKey: CarModelKeys[ci]); rig.gameObject.name = "CarAI_" + CarNames[ci];
                rig.transform.localScale = new Vector3(CarScale[ci,0], CarScale[ci,1], CarScale[ci,2]);
                aiCars.Add(new AICar { Rig = rig, CarIndex = ci,
                    Skill = Mathf.Clamp(CarStats[ci,0] / 105f, 0.62f, 1f) * (0.92f + i * 0.04f),
                    Lane = (i - 1) * 3.2f, LaneTarget = (i - 1) * 3.2f });
                Debug.Log($"[MR_CAR] Lawan {i+1}: {CarNames[ci]} top={CarStats[ci,0]*3.6f:0} km/j");
            }
            try
            {
                CarContactShadow.Attach(playerRig.gameObject);
                foreach (var ai in aiCars) if (ai.Rig != null) CarContactShadow.Attach(ai.Rig.gameObject);
            }
            catch (System.Exception e) { Debug.LogWarning("[MR_RACE] ContactShadow skip: " + e.Message); }
            try
            {
                int pbrReplaced = PbrLibrary.ApplyToScene();
                Debug.Log($"[MR_PBR] material flat diganti PBR: {pbrReplaced}");
            }
            catch (System.Exception e) { Debug.LogWarning("[MR_RACE] PbrLibrary skip: " + e.Message); }
            try { ShadowTiers.Apply(Mathf.Clamp(GameSave.Data.quality, 0, 2)); }
            catch (System.Exception e) { Debug.LogWarning("[MR_RACE] ShadowTiers skip: " + e.Message); }
            try { PbrAudit.Run(ArenaNames[Mathf.Clamp(GameSave.Data.arenaIndex,0,4)]); }
            catch { }
            try { DiagLog.Census("balap:" + ArenaNames[arenaIdx]); }
            catch { }

            // grid start: pemain paling belakang (tantangan), AI di depan
            player.MaxSpeed = CarStats[Mathf.Clamp(GameSave.Data.carIndex,0,8), 0];
            player.Accel = CarStats[Mathf.Clamp(GameSave.Data.carIndex,0,8), 1];
            PlaceOnGrid(player, startOffset - 26f, 0f);
            player.NitroMeter = 0.65f; player.DriftScore = 0; player.DriftChain = 0;
            playerLap = 1; playerIdx = 0; driftBanked = 0;
            playerProgress = startOffset - 26f; lastProgressS = spline.CumLen[playerIdx = spline.NearestIndex(player.Pos, 0, spline.Count)]; playerProgress = startOffset - 26f;
            for (int i = 0; i < aiCars.Count; i++)
            {
                var ai = aiCars[i];
                ai.S = startOffset - 8f - i * 7f;
                ai.Speed = 0; ai.Lap = 1; ai.Finished = false; ai.Progress = ai.S;
                PositionAI(ai, 0f);
            }
            skidL.Clear(); skidR.Clear();
            raceTime = 0; lapTime = 0; bestLapRace = 0; finishTimer = 0;
            phase = RacePhase.Countdown;
            countdownT = 3.6f;
            paused = false;
            pausePanel.SetActive(false);
            Time.timeScale = 1f;
            hudMsg.text = "";
            engineSrc.Play(); driftSrc.Play();
            Show(Screen.Balap);
            // v0.2.1 kamera Lovable: rig pemilik tunggal transform+FOV kamera balap.
            if (camRig != null) { camRig.Dispose(); camRig = null; }
            camRig = MRRaceCamera.Create(cam, playerRig);
            FeedCameraTelemetry();
            }
            catch (System.Exception ex)
            {
                Debug.LogError("[MR_RACE] StartRace gagal: " + ex);
                if (mobilArenaText != null)
                {
                    mobilArenaText.color = new Color(1f, 0.45f, 0.35f);
                    mobilArenaText.text = "ERR: " + ex.Message;
                }
                if (engineSrc != null) engineSrc.Stop();
                if (driftSrc != null) driftSrc.Stop();
                if (screen == Screen.Balap) Show(Screen.Mobil);
            }
            finally { startingRace = false; }
        }

        void PlaceOnGrid(CarPhysics car, float s, float lane)
        {
            spline.SampleAt(s, out var p, out var t, out _);
            Vector3 r = Vector3.Cross(Vector3.up, t).normalized;
            car.Pos = p + r * lane;
            car.Vel = Vector3.zero;
            car.HeadingDeg = Mathf.Atan2(t.x, t.z) * Mathf.Rad2Deg;
            car.Drifting = false;
        }

        void PositionAI(AICar ai, float dt)
        {
            spline.SampleAt(ai.S, out var p, out var t, out _);
            Vector3 r = Vector3.Cross(Vector3.up, t).normalized;
            Vector3 pos = p + r * ai.Lane;
            ai.Rig.transform.position = pos;
            float yaw = Mathf.Atan2(t.x, t.z) * Mathf.Rad2Deg;
            ai.Rig.transform.rotation = Quaternion.Euler(0, yaw, 0);
            ai.Rig.Animate(ai.Speed, 0f, false, false, dt, Time.time, t * ai.Speed);
        }

        Texture2D minimapTex;
        Vector2 mapMin, mapMax;
        void BuildMinimapTexture()
        {
            if (minimapTex != null) return;
            int W = 256, H = 256;
            minimapTex = new Texture2D(W, H, TextureFormat.RGBA32, false);
            var px = new Color[W * H];
            for (int i = 0; i < px.Length; i++) px[i] = new Color(0, 0, 0, 0);
            mapMin = new Vector2(float.MaxValue, float.MaxValue);
            mapMax = new Vector2(float.MinValue, float.MinValue);
            // point-to-point: peta hanya menampilkan rute start -> finis (bukan penutup loop)
            bool InMap(int i) => !pointToPoint || (spline.CumLen[i] >= startOffset - 30f && spline.CumLen[i] <= finishS);
            for (int i = 0; i < spline.Count; i++)
            {
                if (!InMap(i)) continue;
                var p = spline.Pts[i];
                mapMin = Vector2.Min(mapMin, new Vector2(p.x, p.z));
                mapMax = Vector2.Max(mapMax, new Vector2(p.x, p.z));
            }
            Vector2 pad = (mapMax - mapMin) * 0.08f;
            mapMin -= pad; mapMax += pad;
            for (int i = 0; i < spline.Count; i++)
            {
                if (!InMap(i)) continue;
                Vector2 uv = WorldToMap(spline.Pts[i]);
                int cx = (int)(uv.x * W), cy = (int)(uv.y * H);
                for (int dy = -5; dy <= 5; dy++)
                    for (int dx = -5; dx <= 5; dx++)
                    {
                        int x = cx + dx, y = cy + dy, d2 = dx * dx + dy * dy;
                        if (x < 0 || x >= W || y < 0 || y >= H || d2 > 25) continue;
                        if (d2 <= 6) px[y * W + x] = new Color(0f, 0.9f, 1f, 1f);
                        else if (px[y * W + x].a < 0.3f) px[y * W + x] = new Color(0f, 0.55f, 0.9f, 0.28f);
                    }
            }
            minimapTex.SetPixels(px);
            minimapTex.Apply();
            var mapImg = minimapDots.GetComponent<Image>();
            // gambar trek di atas latar: pakai child image
            var trackImg = Img(minimapDots, "TrekMap", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                Color.white, minimapTex);
            trackImg.transform.SetAsFirstSibling();
        }

        Vector2 WorldToMap(Vector3 p)
        {
            return new Vector2(
                (p.x - mapMin.x) / (mapMax.x - mapMin.x),
                (p.z - mapMin.y) / (mapMax.y - mapMin.y));
        }

        public void ToggleAutoplay()
        {
            autoplay = !autoplay;
            if (autoplayText != null) autoplayText.text = autoplay ? "AUTOPLAY: HIDUP" : "AUTOPLAY: MATI";
            hudMsg.text = autoplay ? "AUTOPLAY HIDUP" : "AUTOPLAY MATI";
            Debug.Log("[MR_AUTOPLAY] " + (autoplay ? "HIDUP" : "MATI"));
        }
        public bool AutoplayOn => autoplay;
        void PauseRace()
        {
            if (screen != Screen.Balap) return;
            paused = true; Time.timeScale = 0f;
            pausePanel.SetActive(true);
            engineSrc.volume = 0f; driftSrc.volume = 0f;
        }

        void ResumeRace()
        {
            paused = false; Time.timeScale = 1f;
            pausePanel.SetActive(false);
        }

        void ExitRace()
        {
            if (camRig != null) { camRig.Dispose(); camRig = null; }
            ResumeRace();
            engineSrc.Stop(); driftSrc.Stop();
            Show(Screen.Menu);
        }

        public static System.Func<Bootstrap, CarInput> QcInputHook;
        public bool QcRacing => screen == Screen.Balap && phase == RacePhase.Racing;
        public bool QcFinished => screen == Screen.Hasil || phase == RacePhase.Finished;
        public float QcProgress => playerProgress - startOffset;
        public float QcTrackLength => spline != null ? spline.Length : 0f;
        public int QcLap => playerLap;
        public float QcSpeedKmh => player.SpeedKmh;
        public CarInput QcBotInput()
        {
            // pure-pursuit spline yang sama dengan AI
            float look = 14f + player.Vel.magnitude * 0.55f;
            spline.SampleAt(playerProgress + look, out var tp, out _, out _);
            Vector3 to = tp - player.Pos; to.y = 0f;
            float ang = Vector3.SignedAngle(player.Forward, to.normalized, Vector3.up);
            spline.SampleAt(playerProgress + 34f, out _, out _, out float curv);
            float corner = curv > 0.0005f ? Mathf.Sqrt(18.5f / curv) : 70f;
            float target = Mathf.Min(aiMaxSpeed, Mathf.Max(16f, corner));
            float vf = player.SpeedForward;
            return new CarInput {
                Throttle = vf < target ? 1f : 0f,
                Brake = vf > target + 6f ? 0.85f : 0f,
                Steer = Mathf.Clamp(ang / 28f, -1f, 1f),
                Nitro = Mathf.Abs(ang) < 4f && vf > 30f && player.NitroMeter > 0.4f };
        }
        CarInput ReadInput()
        {
            if (QcInputHook != null) return QcInputHook(this);
            bool touch = btnGas.Held || btnBrake.Held || btnLeft.Held || btnRight.Held || btnNitro.Held;
            if (autoplay && touch) ToggleAutoplay(); // sentuhan user mengambil alih
            if (autoplay && Time.time < autoplayManualUntil) { /* manual sementara */ }
            else if (autoplay) { if (autoplayText != null && autoplayText.text != "AUTOPLAY: HIDUP") autoplayText.text = "AUTOPLAY: HIDUP";
                return QcBotInput(); }
            var input = new CarInput
            {
                Throttle = btnGas.Held ? 1f : 0f,
                Brake = btnBrake.Held ? 1f : 0f,
                Steer = (btnRight.Held ? 1f : 0f) - (btnLeft.Held ? 1f : 0f),
                Nitro = btnNitro.Held,
            };
            // keyboard untuk uji di editor
            if (Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow)) input.Throttle = 1f;
            if (Input.GetKey(KeyCode.S) || Input.GetKey(KeyCode.DownArrow)) input.Brake = 1f;
            if (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow)) input.Steer -= 1f;
            if (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow)) input.Steer += 1f;
            if (Input.GetKey(KeyCode.Space) || Input.GetKey(KeyCode.LeftShift)) input.Nitro = true;
            input.Steer = Mathf.Clamp(input.Steer, -1f, 1f);
            return input;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            if (screen == Screen.Splash && splashBar != null)
            {
                var rt = splashBar.rectTransform;
                rt.anchorMax = new Vector2(Mathf.Clamp01(Time.time / 2.4f), 1f);
            }
            // v0.2.1: kamera showroom dikendalikan ShowroomStage.LateUpdate
            // (jarak 5.4, FOV 33, SetFraming menu/garasi) — Bootstrap tidak lagi menimpa.
            if (screen == Screen.Balap && !paused) UpdateRace(dt);
            if (screen == Screen.Hasil && playerRig != null)
            {
                // kamera orbit podium sederhana di garis finis
                float a = Time.time * 0.35f;
                Vector3 c = playerRig.transform.position;
                cam.transform.position = c + new Vector3(Mathf.Sin(a) * 7.5f, 2.4f, Mathf.Cos(a) * 7.5f);
                cam.transform.LookAt(c + Vector3.up * 0.6f);
            }
        }

        void UpdateRace(float dt)
        {
            if (phase == RacePhase.Countdown)
            {
                countdownT -= dt;
                int n = Mathf.CeilToInt(countdownT - 0.6f);
                hudCount.text = countdownT > 0.6f ? n.ToString() : "GO!";
                hudCount.color = countdownT > 0.6f ? Color.white : Palette.Cyan;
                if (countdownT <= 0f)
                {
                    phase = RacePhase.Racing;
                    hudCount.text = "";
                }
                UpdateCarVisuals(dt);
                UpdateCamera(dt);
                UpdateHud();
                return;
            }

            raceTime += dt;
            lapTime += dt;
            var input = ReadInput();
            lastBrake = input.Brake;
            bool wasNitro = player.NitroActive;

            // fisika substep tetap
            float step = 1f / 120f;
            float remain = dt;
            while (remain > 0f)
            {
                float h = Mathf.Min(step, remain);
                player.Step(input, h);
                remain -= h;
            }
            if (player.NitroActive && !wasNitro) fxSrc.PlayOneShot(clipNitro, 0.55f);

            CollideWithTrack();
            CollideWithAI();
            UpdateProgress();
            UpdateAI(dt);
            UpdateCarVisuals(dt);
            UpdateCamera(dt);
            UpdateHud();
            UpdateAudio(input);
            // v0.2.0: vignette/chroma/motion blur nitro dari GraphicsSetup
            nitroSmooth = Mathf.Lerp(nitroSmooth, player.NitroActive ? 1f : 0f, dt * 5f);
            GraphicsSetup.SetSpeedFx(nitroSmooth, Mathf.Clamp01(player.Vel.magnitude / 70f));

            if (phase == RacePhase.Finished)
            {
                finishTimer += dt;
                if (finishTimer > 2.2f) ShowResults();
            }
        }

        // v0.5: dulu mobil yang tetap menghadap dinding kena penalti SETIAP frame sehingga laju
        // macet di beberapa km/j. Sekarang hidung diluruskan sejajar jalan, laju menyusur dinding
        // dipertahankan, dan penalti benturan hanya sekali per sentuhan.
        bool touchingWall;
        void CollideWithTrack()
        {
            playerIdx = spline.NearestIndex(player.Pos, playerIdx);
            float lat = spline.Lateral(player.Pos, playerIdx);
            float limit = roadLimit;
            if (Mathf.Abs(lat) <= limit)
            {
                if (Mathf.Abs(lat) < limit - 0.4f) touchingWall = false;
                return;
            }
            float side = Mathf.Sign(lat);
            Vector3 r = spline.Right(playerIdx) * side;          // arah ke dinding
            Vector3 tangent = spline.Tangents[playerIdx]; tangent.y = 0f; tangent.Normalize();
            player.Pos -= r * (Mathf.Abs(lat) - limit);

            float speed = player.Vel.magnitude;
            float impact = Vector3.Dot(player.Vel, r);
            bool reversing = player.SpeedForward < -0.5f;
            Vector3 along = Vector3.Dot(player.Forward, tangent) >= 0f ? tangent : -tangent;

            if (Vector3.Dot(player.Forward, r) > -0.02f)         // hidung mengarah ke dinding
            {
                Vector3 want = (along - r * 0.06f).normalized;    // sedikit menjauhi dinding
                float yaw = Mathf.Atan2(want.x, want.z) * Mathf.Rad2Deg;
                player.HeadingDeg = Mathf.MoveTowardsAngle(player.HeadingDeg, yaw, 220f * Time.deltaTime);
            }
            if (impact > 0f)
            {
                player.Vel -= r * impact;
                if (!reversing && player.Vel.sqrMagnitude > 0.01f) player.Vel = player.Forward * player.Vel.magnitude;
            }
            if (!touchingWall && impact > 2.2f)
            {
                Vector3 hitPos = player.Pos + r * 1.0f + Vector3.up * 0.45f;
                if (playerRig.Fx != null) playerRig.Fx.Sparks(hitPos, -r, Mathf.Clamp01(impact / 14f));
                fxSrc.PlayOneShot(clipCrash, Mathf.Clamp01(impact / 14f));
                shake = Mathf.Min(0.5f, impact * 0.03f);
                player.Vel *= 1f - Mathf.Min(0.25f, impact * 0.01f);
                player.DriftChain = 0f;
            }
            else player.Vel *= 1f - 0.08f * Time.deltaTime;       // gesekan ringan
            touchingWall = true;
        }

        void CollideWithAI()
        {
            foreach (var ai in aiCars)
            {
                Vector3 d = player.Pos - ai.Rig.transform.position;
                d.y = 0;
                float dist = d.magnitude;
                if (dist < 3.4f && dist > 0.01f)
                {
                    Vector3 push = d / dist;
                    player.Pos += push * (3.4f - dist) * 0.7f;
                    float closing = Vector3.Dot(player.Vel, -push);
                    if (closing > 3f)
                    {
                        if (playerRig.Fx != null)
                            playerRig.Fx.Sparks(player.Pos + Vector3.up * 0.5f, push, 0.6f);
                        fxSrc.PlayOneShot(clipCrash, 0.5f);
                        shake = 0.28f;
                    }
                    player.Vel += push * Mathf.Max(0f, closing) * 0.55f;
                    player.Vel *= 0.94f;
                }
            }
        }

        void UpdateProgress()
        {
            float s = spline.CumLen[playerIdx];
            // tangani wrap lap
            float delta = s - lastProgressS;
            if (delta < -spline.Length * 0.5f) delta += spline.Length;
            if (delta > spline.Length * 0.5f) delta -= spline.Length;
            playerProgress += delta;
            lastProgressS = s;

            if (pointToPoint)
            {
                if (playerProgress < startOffset - 70f)   // jangan mundur keluar jalan
                {
                    spline.SampleAt(startOffset - 68f, out var back, out _, out _);
                    player.Pos = back; player.Vel = Vector3.zero;
                }
                if (phase == RacePhase.Racing && playerProgress >= finishS)
                {
                    phase = RacePhase.Finished;
                    finishTimer = 0f;
                    hudMsg.text = "FINIS PURWAKARTA!";
                }
                return;
            }

            int lap = Mathf.Clamp(Mathf.FloorToInt((playerProgress - startOffset) / spline.Length) + 1, 1, 3);
            if (lap > playerLap && phase == RacePhase.Racing)
            {
                playerLap = lap;
                if (bestLapRace == 0f || lapTime < bestLapRace) bestLapRace = lapTime;
                lapTime = 0f;
                if (playerLap == 2) { hudMsg.text = "LAP TERAKHIR!"; PlayBeep(1180f); }
                if (playerLap >= 3)
                {
                    phase = RacePhase.Finished;
                    finishTimer = 0f;
                    hudMsg.text = "FINIS!";
                }
                Invoke(nameof(ClearMsg), 2.4f);
            }
        }

        void ClearMsg() { if (hudMsg != null && phase != RacePhase.Finished) hudMsg.text = ""; }

        void UpdateAI(float dt)
        {
            foreach (var ai in aiCars)
            {
                // kecepatan target dari kelengkungan di depan
                spline.SampleAt(ai.S + 34f, out _, out _, out float curv);
                float cornerSpeed = curv > 0.0005f ? Mathf.Sqrt(18.5f / curv) : 70f;
                float target = Mathf.Min(aiMaxSpeed * ai.Skill, Mathf.Max(15f, cornerSpeed));
                // rubber-banding halus
                float diff = playerProgress - ai.Progress;
                target *= Mathf.Clamp(1f + diff * 0.00045f, 0.93f, 1.07f);
                float accel = target > ai.Speed ? 11f : 24f;
                ai.Speed = Mathf.MoveTowards(ai.Speed, target, accel * dt);
                ai.S += ai.Speed * dt;
                if (pointToPoint && ai.S > finishS + 160f) { ai.S = finishS + 160f; ai.Speed = 0f; }
                ai.Progress = ai.S;
                ai.Lap = Mathf.Clamp(Mathf.FloorToInt((ai.S - startOffset) / spline.Length) + 1, 1, 3);
                if (!ai.Finished && ai.S >= (pointToPoint ? finishS : startOffset + spline.Length * 2f))
                {
                    ai.Finished = true;
                    ai.FinishTime = raceTime;
                }
                // pindah jalur perlahan, hindari pemain
                if (Random.value < dt * 0.08f)
                    ai.LaneTarget = Random.Range(-3.6f, 3.6f);
                float distToPlayer = Mathf.Abs(ai.Progress - playerProgress);
                if (distToPlayer < 14f)
                {
                    float playerLat = spline.Lateral(player.Pos, playerIdx);
                    if (Mathf.Abs(ai.Lane - playerLat) < 2.4f)
                        ai.LaneTarget = Mathf.Clamp(playerLat + (ai.Lane >= playerLat ? 3.2f : -3.2f), -4.2f, 4.2f);
                }
                ai.Lane = Mathf.MoveTowards(ai.Lane, ai.LaneTarget, dt * 1.6f);
                ai.Rig.Dust01 = 0f;
                ai.Rig.SetBrake(target < ai.Speed - 2f ? 1f : 0f);
                PositionAI(ai, dt);
            }
        }

        int PlayerPosition()
        {
            int pos = 1;
            foreach (var ai in aiCars)
                if (ai.Progress > playerProgress) pos++;
            return pos;
        }

        void UpdateCarVisuals(float dt)
        {
            spline.SampleAt(playerProgress, out var roadP, out _, out _);
            player.Pos.y = roadP.y;
            playerRig.transform.position = player.Pos;
            playerRig.transform.rotation = Quaternion.Euler(0, player.HeadingDeg, 0);
            playerRig.Dust01 = (GameSave.Data.arenaIndex == 2 || GameSave.Data.arenaIndex == 3) && Mathf.Abs(spline.Lateral(player.Pos, playerIdx)) > roadLimit - 1.5f ? 0.3f : 0f;
            playerRig.Animate(player.SpeedForward, player.SteerVisual, player.Drifting,
                player.NitroActive, dt, Time.time, player.Vel);
            playerRig.SetBrake(lastBrake);

            if (player.Drifting && player.SpeedForward > 12f)
            {
                skidL.AddPoint(playerRig.RearWheelWorld(true), player.Right, 0.17f);
                skidR.AddPoint(playerRig.RearWheelWorld(false), player.Right, 0.17f);
            }
            else { skidL.Break(); skidR.Break(); }
        }

        // v0.4.2: Bootstrap hanya mengirim keadaan mobil; gerak & FOV diatur MRRaceCamera.
        void FeedCameraTelemetry()
        {
            if (camRig != null) camRig.SetState(player.SpeedKmh, player.NitroActive);
        }

        void UpdateCamera(float dt)
        {
            shake = Mathf.Max(0f, shake - dt * 1.4f);
            if (camRig != null && shake > 0.01f) camRig.AddShake(shake);
            FeedCameraTelemetry();
        }

        void UpdateHud()
        {
            hudPos.text = PlayerPosition().ToString();
            if (nitroRing != null) nitroRing.fillAmount = player.NitroMeter;
            hudLap.text = pointToPoint
                ? $"SISA {Mathf.Max(0f, finishS - playerProgress) / 1000f:0.0} KM"
                : $"LAP {Mathf.Min(playerLap, 2)}/2";
            hudSpeed.text = Mathf.RoundToInt(player.SpeedKmh).ToString();
            nitroFill.rectTransform.anchorMax = new Vector2(player.NitroMeter, 1f);
            nitroFill.color = player.NitroActive ? Palette.Magenta : Palette.Cyan;
            hudDrift.text = player.Drifting && player.DriftChain > 30f
                ? $"DRIFT +{Mathf.RoundToInt(player.DriftChain)}" : "";
            // minimap dots
            SetMapDot(0, player.Pos);
            if (mapDots[0] != null) mapDots[0].rectTransform.localRotation = Quaternion.Euler(0, 0, -player.HeadingDeg);
            for (int i = 0; i < aiCars.Count; i++)
                SetMapDot(i + 1, aiCars[i].Rig.transform.position);
        }

        void SetMapDot(int i, Vector3 world)
        {
            if (mapDots == null || i >= mapDots.Length || mapDots[i] == null) return;
            Vector2 uv = WorldToMap(world);
            var rt = mapDots[i].rectTransform;
            rt.anchorMin = rt.anchorMax = uv;
        }

        void UpdateAudio(CarInput input)
        {
            float rpm = Mathf.Clamp01(Mathf.Abs(player.SpeedForward) / 68f);
            engineSrc.pitch = 0.75f + rpm * 1.9f + (player.NitroActive ? 0.25f : 0f);
            engineSrc.volume = 0.16f + input.Throttle * 0.16f;
            driftSrc.volume = player.Drifting ? 0.20f : 0f;
            driftSrc.pitch = 0.9f + rpm * 0.5f;
        }

        void ShowResults()
        {
            int pos = PlayerPosition();
            int baseReward = pos == 1 ? 2500 : pos == 2 ? 1800 : pos == 3 ? 1300 : 900;
            int driftBonus = Mathf.RoundToInt(player.DriftScore * 0.6f);
            int total = baseReward + driftBonus;
            GameSave.Data.coins += total;
            GameSave.Data.races++;
            if (pos == 1) { GameSave.Data.wins++; GameSave.Data.level++; }
            if (bestLapRace > 0f && (GameSave.Data.bestLap == 0f || bestLapRace < GameSave.Data.bestLap))
                GameSave.Data.bestLap = bestLapRace;
            GameSave.Store();
            driftBanked = driftBonus;

            hasilTitle.text = pos == 1 ? "JUARA 1! 🏆" : $"FINIS POSISI {pos}";
            hasilTitle.color = pos == 1 ? Palette.Gold : Color.white;
            string best = bestLapRace > 0f ? FormatTime(bestLapRace) : "-";
            hasilBody.text =
                $"Posisi finis: {pos} dari 4\n" +
                (pointToPoint ? $"Waktu Cikampek - Purwakarta: {FormatTime(raceTime)}\n"
                    : $"Waktu total: {FormatTime(raceTime)}   •   Lap tercepat: {best}\n") +
                $"Hadiah posisi: +{baseReward:N0} koin\n" +
                $"Bonus drift: +{driftBonus:N0} koin  (skor {Mathf.RoundToInt(player.DriftScore):N0})\n" +
                $"Total hadiah: +{total:N0} koin\n" +
                $"Saldo: {GameSave.Data.coins:N0} koin";
            engineSrc.Stop(); driftSrc.Stop();
            if (camRig != null) { camRig.Dispose(); camRig = null; }
            Show(Screen.Hasil);
        }

        static string FormatTime(float t)
        {
            int m = (int)(t / 60f);
            float s = t - m * 60f;
            return $"{m}:{s:00.0}";
        }
    }
}
