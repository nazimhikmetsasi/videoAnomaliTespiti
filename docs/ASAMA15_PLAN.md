# Aşama 15 — Yüz tanıma (Faz 2), bilinen kişi ve Kur/Bırak: uygulama planı (2026-12-01)

Kapsam ve kabul: `docs/YOL_HARITASI.md` §15. Sıra değişikliğiyle (14B en
sonda) saha kayıtları yok; bu aşamada kod, testler, mevcut kliplerle ön
ölçüm ve FPS etkisi ölçülür. Gerçek mesafe taraması ve ReID dağılımı
`DURUM.md`'de "veri bekliyor".

**Uygulayıcıya not:** burada yazmayan davranış değişikliği yapılmaz. Kötü
sayı saklanmaz.

---

## 0. Hedef (v1 `TEZ_KAPSAM.txt` Faz 2)

- Bilinen kişi (aile) → bildirim bastırılır.
- Yabancı + Koruma açık → bildirim.
- Kritik filtre: açıkken yalnız FALL / RUN_ZONE bildirim üretir.
- Evde modu + kritik filtre + bilinen kişi birlikte çalışır.
- Sınır: uzak / arkadan / bulanık yüzde tanıma düşer (tezde yazılır).

Bugün: Kur/Bırak var (`detection_settings.armed`, 12.3). Yüz yok. ReID
galerisi (Aşama 11) ölçüldü, çalışmadı (tekrar girişte F1 0,15),
bağlanmadı.

## 1. Model seçimi

| seçenek | lisans | bağımlılık | karar |
|---|---|---|---|
| InsightFace (buffalo_l) | ağırlıklar ticari olmayan | yeni paket + ~300 MB | hayır |
| **OpenCV YuNet + SFace** | Apache 2.0 | yok: `cv2.FaceDetectorYN`, `cv2.FaceRecognizerSF` kurulu OpenCV'de; iki ONNX (~0,2 + ~37 MB) | **evet** |
| Haar + basit gömme (v1 planı) | BSD | yok | hayır: Haar profil/küçük yüzde zayıf, gömme ayırt etmez |

SFace: 128 boyutlu gömme, kosinüs; LFW'de üreticinin 1:1 eşiği 0,363.
Bizim eşik §6 ölçümüyle seçilir. Modeller `models/`'e iner
(`scripts/fetch_models.py`, `*.onnx` zaten `.gitignore`'da).

## 2. Kimlik akışı

```
görü: kare (ham) ──► baş bölgesi ──► YuNet ──► kalite ──► SFace gömmesi
        iz başına en iyi k=5 gömme (kalite sıralı) ──► galeriyle eşleşme
        epizot kapanınca: kişiler = [{iz, durum, kişi, skor, yüz_px}]
        ──► POST /api/evidence (persons) ──► evidence.persons ──► events.persons
bildirim: Koruma? → kritik filtre? → hepsi bilinen mi? → Telegram / atla
```

Durumlar: `bilinen` (skor ≥ `FACE_KNOWN`), `belirsiz` (≥ `FACE_UNSURE`),
`taninmayan` (altı, yüz yok, yüz küçük). **Belirsiz tanınmayan sayılır**
(bildirim tarafında güvenli yön: gürültülü olan).

## 3. V — Görü

### 3.1 Ham kare (`vision/source.py`)

Aşama 16'da kare yakalamada küçültülüyor; yüz için çözünürlük kaybı
olmamalı. `Frame`'e `raw: np.ndarray | None = None`.

- `VideoSource(..., raw_every_sec: float = 0.0)`: 0 = kapalı. Açıkken
  yakalama iş parçacığı en çok `raw_every_sec`'te bir kareye küçültülmemiş
  kopyayı `raw` olarak koyar (yalnız `fit` küçültme yaptıysa; küçültme
  yoksa `raw = image`).
- Tampona giden kopyada `raw = None` (4K'da tampon belleği değişmez).
- Kuyruk 64 kare olsa da ham kare taşıyan en çok ~`64 / (fps ·
  raw_every_sec)` kare olur; 4K'da 2 Hz → ~5 ham kare (~125 MB tavan).

### 3.2 `vision/face.py` (yeni)

```python
MIN_FACE_PX = 40          # ham karede yuz genisligi; alti "taninmayan"
DET_SCORE = 0.8
TOP_K = 5
SAMPLE_SEC = 0.5          # iz basina en sik yuz denemesi
FACE_KNOWN = 0.40         # §6 olcumuyle gozden gecirilir
FACE_UNSURE = 0.30

@dataclass
class FaceSample: emb: np.ndarray; quality: float; face_px: int; ts: float

class FaceEngine:
    """YuNet + SFace; tek is parcaciginda calisir (OpenCV DNN GIL birakir)."""
    def __init__(self, det_path, rec_path) -> None: ...
    def embed(self, head_bgr: np.ndarray) -> FaceSample | None:
        """Bas kirpimindaki en yuksek skorlu yuz; yuz_px < MIN_FACE_PX ise None.
        Kalite = yuz_px * keskinlik (Laplacian varyansi, hizali 112x112 yuzde)
        * cephe (goz-burun simetrisi, 0-1)."""

def head_crop(raw, canvas_bbox, kp) -> np.ndarray | None:
    """Letterbox kutusunu ham kareye cevirir (`verify_image.canvas_to_frame`),
    bas bolgesi = kutunun ust %35'i (bas noktalari varsa onlarin cevresi,
    `verify_image.head_region` ile ayni), %30 pay."""

class FaceTracker:
    """Kamera+iz basina en iyi TOP_K ornek. Arka plan is parcacigi + sinirli
    kuyruk (maxsize 8, doluysa dusur ve say). Ana dongu yalniz `offer()`
    cagirir: SAMPLE_SEC dolmamissa ya da kare ham degilse aninda doner."""
    def offer(self, camera_id, frame, tracks) -> None: ...
    def identity(self, camera_id, track_id) -> dict:
        """{'durum', 'kisi_id', 'ad', 'skor', 'yuz_px', 'ornek'}; gomme yoksa
        durum 'taninmayan', skor None."""
    def set_gallery(self, gallery: dict[int, tuple[str, np.ndarray]]) -> None:
        """kisi_id -> (ad, gommeler NxD, L2 normalize)."""

def match(emb_mean, gallery) -> tuple[int | None, str | None, float]:
    """Iz gommesi = en iyi k'nin ortalamasi (L2 normalize). Kisi skoru = o
    kisinin gommeleriyle en yuksek kosinus. En iyi kisi ve skoru."""
```

İz kaybolunca (`POSE_BUFFER_SEC` sessizlik) örnekleri silinir.

### 3.3 Galeri istemcisi

`vision/settings_client.py`'deki yoklamaya ek: 30 sn'de bir
`GET /api/persons/embeddings` (kalıcı istemci, jetonlu) → `FaceTracker.set_gallery`.
Hata → son galeri kalır; hiç yoksa boş galeri (herkes tanınmayan → bildirim
gider; güvenli yön).

### 3.4 Bağlantılar

- `vision/run.py`: `--faces` bayrağı (varsayılan kapalı; `run_pilot_cameras`
  model dosyaları varsa açar). Açıkken `raw_every_sec = SAMPLE_SEC`,
  tek `FaceTracker` tüm kameralar için.
- `vision/camera.py consume()`: izlerden sonra `face_tracker.offer(...)`.
- `vision/evidence.py`: epizot kapanınca olayın izleri için
  `identity()`; `POST /api/evidence` gövdesine `persons: [...]`.
- Raporda: yüz denemesi, kuyruktan düşen, gömme üretilen iz sayısı.

## 4. A — API, veritabanı, bildirim, panel

### 4.1 Tablolar

```sql
CREATE TABLE known_persons (
  id SERIAL PRIMARY KEY, name VARCHAR(80) NOT NULL,
  consent BOOLEAN NOT NULL CHECK (consent),          -- riza yoksa kayit yok
  created_by INT REFERENCES users(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE face_embeddings (
  id SERIAL PRIMARY KEY,
  person_id INT NOT NULL REFERENCES known_persons(id) ON DELETE CASCADE,
  embedding BYTEA NOT NULL,                          -- 128 x float32, L2 normalize
  face_px INT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now());
ALTER TABLE evidence ADD COLUMN persons JSONB;
ALTER TABLE events   ADD COLUMN persons JSONB;
ALTER TABLE detection_settings ADD COLUMN critical_only BOOLEAN NOT NULL DEFAULT FALSE;
```

Göç (`migrate.py`), `init.sql`, `models.py`, şemalar. **Fotoğraf
saklanmaz**: yükleme bellekte işlenir, yalnız gömme yazılır. Kişi
silinince gömmeleri `CASCADE` ile gider. Kayıt ve silme `audit_log`'a.

### 4.2 `api/routers/persons.py` (yeni)

- `GET /api/persons` (operatör+): ad, gömme sayısı, tarih.
- `POST /api/persons` (admin, multipart): `name`, `consent=true` (yoksa
  422), `photos` 1–5 dosya. Her fotoğrafta tam bir yüz (0 ya da >1 → o
  fotoğraf reddedilir), yüz ≥ 80 px; en az bir geçerli fotoğraf yoksa
  422 ve kayıt yok.
- `DELETE /api/persons/{id}` (admin).
- `GET /api/persons/embeddings` (görü için; jetonlu): `[{id, name,
  embeddings: [[128 float]...]}]`.
- Gömme API içinde hesaplanır: `api/faces.py` görünün `FaceEngine`'inin
  aynısını kullanmaz (konteyner `vision/`'u içermiyor); küçük bir kopya
  YuNet + SFace sarmalayıcısı. `api/requirements.txt`'e
  `opencv-python-headless` (görüdeki OpenCV ile aynı ana sürüm);
  `docker-compose.yml` `api`'ye `./models:/models:ro`, ortam
  `FACE_DET_MODEL`, `FACE_REC_MODEL`.

### 4.3 Evidence → olay

`POST /api/evidence` gövdesinde isteğe bağlı `persons` (liste) →
`evidence.persons`. Eşleşmede (`consumer._match_pending_evidence`,
`routers/evidence.py`) `events.persons` doldurulur. `EventOut`'a
`persons`; CSV'ye `kisiler` (ör. `bilinen:Ali(0.62);taninmayan`).

### 4.4 Bildirim kararı (`api/notify.py`)

Kur/Bırak denetiminden hemen sonra, doğrulamadan önce (kota harcanmaz):

```python
CRITICAL = {"FALL", "RUN_ZONE"}
def suppress_reason(anomaly_type, persons, critical_only) -> str | None:
    """None = gonder. 'kritik filtre' / 'bilinen kisi'.
    - critical_only ve tip CRITICAL degil -> 'kritik filtre'
    - tip CRITICAL degil ve persons dolu ve HEPSI 'bilinen' -> 'bilinen kisi'
    - persons bos / None (kanit gelmedi) -> gonder (guvenli yon)
    Kritik tipler bilinen kiside de gider: ailedeki birinin dusmesi tam
    bildirilmesi gereken olaydir."""
```

`persons` olay satırından; boşsa doğrulamanın bekleme döngüsüyle aynı
biçimde ≤ `LLM_VERIFY_WAIT_SEC` beklenir. Bastırılan olay:
`Notification(status='skipped', error='bilinen kisi' | 'kritik filtre')`.
`critical_only` çözümü `armed` ile aynı: kamera satırı, yoksa genel satır.

### 4.5 Panel

- `frontend/kisiler.html` + `js/kisiler.js` (yeni; şablon düzeni
  `kullanicilar` sayfasıyla aynı): liste, ekleme formu (ad, 1–5
  fotoğraf, **rıza onay kutusu zorunlu**, KVKK notu: "yalnız yüz gömmesi
  saklanır, fotoğraf saklanmaz"), silme. Kenar menüsüne "Kişiler".
- Ayarlar: Kur/Bırak düğmesinin yanında "Kritik filtre" anahtarı.
- Olay ayrıntısı: kişiler satırı (bilinen adı / tanınmayan).
- `scripts/build_frontend.py` ile derleme (önbellek etiketi).

## 5. Testler (ağ / GPU yok; yüz modelleri yoksa ilgili testler atlanır)

- `tests/test_asama15_yuz.py` (V): `head_crop` koordinatları; `match`
  (bilinen / belirsiz / tanınmayan); `FaceTracker` en iyi k ve kuyruk
  düşürme (sahte `FaceEngine`); `raw_every_sec` (sentetik klip: ham kare
  aralığı, tamponda `raw` yok); evidence gövdesinde `persons`.
- `tests/test_asama15_kisi.py` (A): `suppress_reason` tablosu; kişi
  CRUD (rıza yok → 422, yüzsüz fotoğraf → 422, silmede gömme gider,
  audit); embeddings ucu; göç sütunları; `critical_only` çözümü;
  `_process_event` bastırma yolu (sahte oturum).

## 6. Ön ölçüm (mevcut kliplerle) — `eval/face_eval.py` (yeni)

1. **Yüz bulunabilirliği:** pilot kliplerde (`fall_01`, `normal_01`,
   `mixed_01`, `police_run`, `run_01`, `zone_01`) iz başına yüz bulunan
   örnek oranı ve yüz px dağılımı.
2. **Boyut taraması (benzetim):** yüz bulunan ham baş kırpımları hedef
   yüz genişliğine (20, 30, 40, 50, 60, 80 px) küçültülüp yeniden
   işlenir. Kimlik referansı: aynı iz = aynı kişi (iz değişimi olmayan
   kısa pencereler), aynı anda iki iz = farklı kişi, farklı klip = farklı
   kişi. Her boyut için: yüz bulma oranı; aynı kişi kosinüs medyanı;
   farklı kişi kosinüs p99; `FACE_KNOWN`'da doğru eşleşme ve yanlış kabul.
   Galeri = kişinin en büyük yüzlü 3 karesi, sorgular = diğer kareler.
3. **Eşik:** farklı kişi kosinüsünün p99'u ile 0,40'tan büyüğü
   (`FACE_KNOWN`); `FACE_UNSURE` = p95. Kimlik sayısı az: bu ön seçimdir.
4. **FPS etkisi:** `perf_probe` A/B, 3 kamera, `--faces` açık / kapalı,
   `K0 K1 K1 K0` sırası; kabul: fark nöbetçi gürültüsü içinde.

Gerçek mesafe taraması (gönüllüler, 1–10 m), yabancıyı bilinen sayma
oranı ve ReID aynı / farklı kişi dağılımı: **14B'den sonra** (veri
bekliyor). ReID için ham kare kırpımı bu aşamada `eval/reid_eval.py`'ye
seçenek olarak eklenmez; veri gelince yapılır.

## 7. İş bölümü

| parça | dosyalar |
|---|---|
| **V — görü** | `vision/face.py` (yeni), `vision/source.py`, `vision/camera.py`, `vision/run.py`, `vision/evidence.py`, `vision/settings_client.py`, `scripts/fetch_models.py`, `scripts/run_pilot_cameras.py`, `tests/test_asama15_yuz.py` |
| **A — API / panel** | `api/faces.py`, `api/routers/persons.py` (yeni), `api/main.py`, `api/db/*`, `infra/postgres/init.sql`, `api/schemas.py`, `api/routers/evidence.py`, `api/workers/consumer.py`, `api/notify.py`, `api/routers/settings.py`, `api/routers/events.py` (CSV), `api/requirements.txt`, `docker-compose.yml`, `frontend/kisiler.html`, `frontend/js/kisiler.js`, `frontend/js/ayarlar.js`, `frontend/js/olay-detay.js`, kenar menüsü, `tests/test_asama15_kisi.py` |
| **E — ölçüm** | `eval/face_eval.py` (yeni) |

V ve A paralel; sözleşme `persons` listesinin biçimi (§2, §3.4) ve
`GET /api/persons/embeddings` yanıtı (§4.2). E, V'nin `FaceEngine`'ini
kullanır.

## 8. Uygulama notları (2026-12-01)

- OpenCV bu makinede ASCII olmayan yoldan ("Masaüstü") ONNX açamıyor;
  `FaceEngine` modelleri bayt olarak yükler. API kapsayıcıda `/models`.
- 2 kat büyütülmüş karede YuNet yüzü bulamadı; kayıt fotoğrafı büyütülmez.
- §6.3'ten sapma: `FACE_UNSURE` p95 (0,14) yerine 0,30'da kaldı (farklı
  kişi çiftleri 2–3 oyuncudan; "belirsiz" bildirimi etkilemez).
- Kişi bilgisi bekleme döngüsü yalnız kayıtlı kişi varken çalışır.
- Ölçüm sonuçları `DURUM.md` "Aşama 15".

## 9. Sınırlar

- Kimlik sayısı az, gerçek mesafe yok: ön ölçüm boyut benzetimidir.
- Arkadan / profil / maskeli yüz tanınmaz → tanınmayan → bildirim gider.
- Fotoğraflı kayıt sahteciliğe (basılı foto) açık; canlılık denetimi yok.
