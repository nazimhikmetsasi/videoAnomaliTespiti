# Aşama 17 — Kamera geometrisi: uygulama planı (2026-12-01)

Kapsam ve kabul: `docs/YOL_HARITASI.md` §17. İki parça: **hareketli
kamera koruması** (17a) ve **zemin kalibrasyonu** (17b). 17b'nin kabulü
(derinlik yönündeki koşu) saha kaydı ister: "veri bekliyor".

**Uygulayıcıya not:** burada yazmayan davranış değişikliği yapılmaz. Kötü
sayı saklanmaz.

---

## 0. Ön inceleme (ölçüldü, 2026-12-01)

`zone_01` bir otomatik takipli PTZ kamera kaydı. Kareler:
- 0–22 sn: ev konumu, bölge çizimi videoya gömülü.
- ~23–51 sn: kamera kişiyi izleyerek dışarı döner.
- ~52 sn'de ev konumuna döner; 58 sn'de bölgede yine kişi var.

Yani soru "kamera dönüyor mu" değil, **"kamera bölgelerin çizildiği
görünümde mi"**.

| sinyal | sonuç |
|---|---|
| ardışık kare faz korelasyonu (160x90) | ayırt etmiyor: `zone_01` sabit kısım p95 0,124, hareketli 0,120 genişlik/sn; gece görüntüsünde yanıt 0,05 |
| referansa NCC (64x36, maskesiz) | ayırıyor (dışarıda ≤ 0,43) ama sabit kamerada büyük kişi düşürüyor (`fall_01` 0,53, `normal_01` 0,84) |
| **referansa NCC, kişi kutuları maskeli** | `zone_01` evde ≥ 0,62 (çoğu ≥ 0,94), dışarıda ≤ 0,39; `normal_01` 1,0; `police_run` ≥ 0,96; `fall_01` en düşük 0,54 (düşen kişi kadrajı kaplıyor, 1 sn'den kısa); `mixed_01` 8–13 sn 0,24 — bu klipte kamera gerçekten hareket ediyor (takip çekimi, yakınlaşma) |
| kenar (Sobel) NCC, maskeli | yoğunluktan kötü (`fall_01` 0,48, `mixed_01` gürültülü) |

## 1. 17a — Hareketli kamera koruması

### 1.1 `vision/stages/camera_guard.py` (yeni)

```python
SMALL = (64, 36)
SAMPLE_SEC = 0.5          # en sik olcum
AWAY_NCC = 0.5            # altinda AWAY_SEC kalirsa "disarida"
HOME_NCC = 0.7            # ustunde HOME_SEC kalirsa "evde"
AWAY_SEC = HOME_SEC = 1.0
REF_EMA = 0.02            # evdeyken ve NCC >= 0.9 iken referans bu oranla guncellenir (isik kaymasi)
MIN_VISIBLE = 0.3         # kisiler kareyi kaplarsa (gorunur < %30) olcum yok, durum korunur

class CameraGuard:
    """Bolgelerin cizildigi gorunume (referans) kisi maskeli NCC.
    Durum: 'evde' | 'disarida'. Ilk olcum referans olur."""
    def update(self, canvas_bgr, boxes_xyxy, ts) -> str: ...
    def reset(self) -> None:          # referansi bir sonraki karede yeniden al
    @property
    def away(self) -> bool: ...
    last_ncc: float | None
```

- Görüntü: işlenen 960x540 letterbox karesi (bölgelerle aynı uzay), gri,
  `INTER_AREA` ile 64x36, 3x3 Gauss. Kişi kutuları (bir önceki karenin
  izleri) küçük ızgarada 1 hücre payla maskelenir; NCC yalnız iki görüntüde
  de görünür hücrelerde.
- Histerezis: `disarida`'ya geçiş için NCC < 0,5 kesintisiz 1 sn; `evde`'ye
  dönüş için ≥ 0,7 kesintisiz 1 sn.
- Referans ilk ölçümde alınır. `reset()` bölgeler panelden değişince
  çağrılır: yeni çizim, yeni referans.
- Eşikler öncesinden seçildi: NCC 0,5 = varyansın yarısı ortak. Kliplere
  göre ayarlanmadı.

### 1.2 Hangi kurallar askıya alınır

Bölgeye ya da görüntü konumuna bağlı olanlar: `ZONE_VIOLATION`,
`RUN_ZONE`, `LOITERING`, `WRONG_DIRECTION`.
- `RuleEngine.zones_suspended: bool`; True iken bu adaylar üretilmez.
- `evde → disarida` geçişinde oyalanma ve yön durumları sıfırlanır
  (`set_zones(self.zones)` ile aynı etki).
- FALL, RUN ve FIGHT etkilenmez (kişinin kendi hareketi).
- Ayrıca kameranın kendi hareketi RUN'ın görüntü hızını şişirir; bu
  ölçülür ama bu aşamada değiştirilmez (§3).

### 1.3 Açma / kapama: yalnız hareketli kamerada

Sabit kamerada koruma **kapalı**. Gerekçe: gece/gündüz geçişinde
(özellikle ani kızılötesi geçişi) referans benzerliği düşebilir ve bölge
alarmlarını susturabilir; sabit kamerada kazancı yok, riski var.

- `cameras.motion_guard BOOLEAN NOT NULL DEFAULT FALSE` (göç, `init.sql`,
  model, şema).
- Panelde kamera ayarında "Hareketli kamera (PTZ)" anahtarı.
- Görü bayrağı sağlık / eşik yoklamasıyla gelir; `vision.run
  --camera-guard` komut satırından zorlar (değerlendirme için).

### 1.4 Görünürlük

- Sağlık belgesine `konum: 'evde' | 'disarida' | null` ve `konum_ncc`.
- `/api/health/cameras` bunu döndürür. Panelin canlı ızgarasında kamera
  kutusuna "BÖLGELER ASKIDA" rozeti (`disarida` iken).
- Görü raporu: koruma açık kameralarda dışarıda geçen süre ve geçiş
  sayısı.

## 2. 17b — Zemin kalibrasyonu

### 2.1 Veri

`cameras.ground_calib JSONB`:
`{"img": [[x,y] x4], "world": [[X,Y] x4]}`.
- `img`: 0–1 normalize, bölgelerle aynı 960x540 letterbox uzayı.
- `world`: metre.
- Doğrulama: dört nokta, üçü doğrusal değil, `cv2.getPerspectiveTransform`
  tekil değil.

API: `GET/PUT /api/cameras/{id}/geometry` → `{motion_guard,
ground_calib}` (yazma admin, `audit_log`).

### 2.2 `vision/stages/ground.py` (yeni)

```python
RUN_MPS = 2.5             # kosu: >= 2,5 m/s (hizli yuruyus ~1,5-2,0)
GROUND_SEC = 1.0          # hiz penceresi

class GroundPlane:
    @classmethod
    def from_calib(cls, calib: dict) -> "GroundPlane | None": ...
    def to_world(self, foot_norm: np.ndarray) -> np.ndarray: ...   # (X, Y) metre
```

- `FrameFeatures`'a `ground_speed: float | None`. FeatureEngine kalibrasyon
  varsa ayak noktasının (mevcut `foot`) dünya konumunu tutar; hız =
  `GROUND_SEC` penceresinde dünya yer değiştirmesi / süre.
- `RunRule` üçüncü yol: kalibrasyon varsa ve son `GROUND_SEC`'teki karelerin
  ≥ %60'ında `ground_speed ≥ RUN_MPS` → RUN (`metrics["ground_speed_median"]`).
- Kalibrasyon yoksa davranış birebir aynı.
- Kalibrasyon eşik yoklamasıyla gelir (`FeatureEngine.set_ground`).

### 2.3 Panel

Bölgeler sayfasında (kamera görüntüsü üzerinde çizim zaten orada)
"Zemin kalibrasyonu" kipi:
- 4 nokta tıklanır, her biri için X / Y metre girilir.
- Kaydedilince `PUT .../geometry`.
- "Hareketli kamera" anahtarı aynı sayfada.

## 3. Ölçüm (mevcut kliplerle) — `eval/geometry_eval.py` (yeni)

1. **Koruma zaman çizelgesi:** tüm pilot kliplerde saniye başına durum ve
   NCC; klip başına dışarıda geçen süre. Beklenen:
   - `normal_01`, `police_run`, `fall_01`: 0 sn;
   - `mixed_01`: >0 (hareketli kamera, doğru);
   - `zone_01`: ~24–52 sn.
2. **`zone_01` önce / sonra:** aynı hat (dedektör + izleyici + öznitelik +
   kural, `eval/zones.json`), koruma kapalı ve açık. Bölümler:
   - ev₁ 0–23 sn,
   - dışarı 23–52 sn,
   - ev₂ 52–60,6 sn.

   Tip başına aday sayısı.

   **Kabul:** dışarı bölümünde bölge tipi aday (ZONE_VIOLATION, RUN_ZONE,
   LOITERING, WRONG_DIRECTION) 0; ev₁'de sayılar aynı; ev₂'de değişim
   raporlanır (geri dönüşteki 1 sn histerezis).
3. **RUN ve kamera hareketi:** dışarı bölümünde RUN adayı sayısı (bilgi
   için; değiştirilmez).
4. **Maliyet:** `CameraGuard.update` ms (64x36, 2 Hz; ihmal edilebilir
   olmalı).
5. **17b:** kalibre edilmiş, gerçek mesafeli sahne yok. Sentetik test +
   birim testleri; derinlik yönündeki koşu duyarlılığı **veri bekliyor**
   (14B'de zemin üzerinde 4 işaretli nokta + bilinen mesafe çekilmeli;
   `docs/ASAMA14_PLAN.md`'ye not).

## 4. Testler

- `tests/test_asama17_guard.py` (V):
  - sabit sentetik sahne + hareketli kişi → evde kalır;
  - kaydırılmış sahne → 1 sn sonra dışarıda;
  - geri dönüş → 1 sn sonra evde;
  - kişi kareyi kaplıyor → durum korunur;
  - `reset()`;
  - `RuleEngine.zones_suspended` bölge adaylarını keser, FALL/RUN'a
    dokunmaz;
  - geçişte oyalanma sıfırlanır.
- `tests/test_asama17_ground.py` (V): bilinen homografi ile `to_world`;
  geçersiz kalibrasyon → None; 3 m/s'lik sentetik iz → `ground_speed` ≈ 3
  ve RUN; 1,2 m/s → RUN yok; kalibrasyonsuz davranış aynı.
- `tests/test_asama17_api.py` (A): geometry ucu (yetki, doğrulama, audit),
  göç sütunları, sağlık ucunda `konum`.

## 5. İş bölümü

| parça | dosyalar |
|---|---|
| **V — görü** | `vision/stages/camera_guard.py`, `vision/stages/ground.py` (yeni), `vision/stages/features.py`, `vision/rules/engine.py`, `vision/rules/run.py`, `vision/camera.py`, `vision/run.py`, `vision/settings_client.py`, `vision/health_client.py`, testler V |
| **A — API / panel** | `api/db/*`, `infra/postgres/init.sql`, `api/schemas.py`, `api/routers/cameras.py`, `api/routers/health.py`, `frontend/js/bolgeler.js`, `frontend/js/live.js` (rozet), `scripts/build_frontend.py` ile derleme, testler A |
| **E — ölçüm** | `eval/geometry_eval.py` (yeni) |

Sözleşme:
- geometry yanıtı `{motion_guard: bool, ground_calib: {img, world} | null}`.
- Sağlık belgesi alanları `konum`, `konum_ncc`.
- Görünün yoklama ucu: `GET /api/cameras/{id}/geometry`, kamera kimliği ad
  ya da id (`resolve_camera_id`).

## 6. Sınırlar

- Referans tek görünüm: PTZ'nin birden çok ön ayarı desteklenmez
  (yapılamayacaklar listesinde).
- Kameranın kendi hareketi RUN'ın görüntü hızını şişirebilir; bu aşamada
  telafi yok.
- Zemin kalibrasyonu düz zemin varsayar; merdiven / eğim yanlış hız verir.
