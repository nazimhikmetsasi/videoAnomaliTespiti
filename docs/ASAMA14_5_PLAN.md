# Aşama 14.5 — Gemini ile olay doğrulaması: uygulama planı (2026-11-30)

Kapsam ve kabul: `docs/YOL_HARITASI.md` §14.5. Sıra değişikliğiyle (16 →
14.5 → 15 → 17 → 14B) saha kayıtları henüz yok; bu aşamada kod, testler
ve **pilot kliplerle ön ölçüm** yapılır. Saha kayıtlarındaki iptal /
kaçırma sayıları `DURUM.md`'de "veri bekliyor" olarak kalır.

**Uygulayıcıya not:** burada yazmayan davranış değişikliği yapılmaz. Kötü
sayı saklanmaz.

---

## 0. Bugün

- Gemini yalnız **metin** alıyor (`api/llm.py`, ihbar cümlesi); görüntü
  gönderilmiyor. Model `GEMINI_MODEL`, varsayılan `gemini-flash-lite-latest`
  takma adı: sağlayıcı arkasındaki modeli değiştirdiğinde davranış
  sessizce değişir.
- Akış: Kafka → `api/workers/consumer.py` olayı yazar, bekleyen kanıtı
  eşler, `notify.enqueue` → bildirim iş parçacığı (`api/notify.py
  _process_event`): kur/bırak denetimi → rapor → Telegram (kanıt
  karesiyle).
- Kanıt karesi olaydan **önce** gelir (ölçüldü, son 3 saatte 226 olay:
  kanıt − olay farkı medyan −1,8 sn, p90 +1,0, en çok +17,8; 241 olayın
  226'sında kare var).
- Kanıt karesi (`frames/<kök>.jpg`) epizodun en güçlü anındaki tampon
  karesidir; kutu çizilmez. İz kutuları ve iskelet noktaları Mongo
  `pose_sequences`'te, işlenen 960x540 letterbox uzayında.
- Olay durumu: `new / acknowledged / false_positive / resolved`.
- Gemini'de kullanılabilir modeller (2026-11-30 listesi): kararlı
  `gemini-3.5-flash-lite` (3.5-flash-lite-07-2026), `gemini-2.5-flash-lite`
  (001), takma ad `gemini-flash-lite-latest`.

## 1. Gizlilik kararı (varsayılan; kullanıcı onayı bekliyor)

Ücretsiz katmanda gönderilen görüntüler sağlayıcının ürün geliştirmesinde
kullanılabilir. Kullanıcı bu aşamanın sormadan bitirilmesini istedi; geri
alınabilir, güvenli varsayılan seçildi:

- **Yüzler kaynakta bulanıklaştırılır.** Doğrulama görselini görü süreci
  üretir; Gemini'ye yalnız bu görsel gider. Bulanıklaştırılmamış kare
  hiçbir zaman dışarı çıkmaz.
- Baş bölgesi iskelet noktalarından (burun, gözler, kulaklar) bulunur;
  nokta yoksa kutunun üst %30'u kapatılır. Karedeki **tüm izler** kapatılır
  (yalnız olayın kişileri değil).
- Kalan risk: hiç iz almamış kişinin yüzü kapanmaz. Kırpım kipinde bu
  risk düşüktür (çerçeve olayın kişileri etrafında).
- Ücretli katmana geçmek bir yapılandırma işidir (aynı anahtar, faturalı
  proje); kod değişmez. Karar kullanıcıda, `DURUM.md`'de açık soru.
- Telegram'a giden kanıt karesi (operatörün iç kanalı) değişmez.

## 2. V — Doğrulama görseli (görü süreci)

### 2.1 `vision/verify_image.py` (yeni, saf fonksiyonlar)

```python
HEAD_KP = (0, 1, 2, 3, 4)          # COCO: burun, gozler, kulaklar
KP_MIN_CONF = 0.3
STRIP_H = 360                      # serit yuksekligi (px)
OFFSETS_SEC = (-1.0, 0.0, 1.0)     # en guclu anin oncesi / ani / sonrasi

def canvas_to_frame(xy: np.ndarray, frame_hw: tuple[int, int],
                    box: tuple[int, int] = (FRAME_W, FRAME_H)) -> np.ndarray:
    """Letterbox (960x540) koordinatini tampon karesine cevirir.
    scale/pad letterbox'in kendi yuvarlamasiyla (`preprocess._scaled`)."""

def head_region(kp: np.ndarray | None, bbox) -> tuple:
    """('daire', cx, cy, r) ya da ('dikdortgen', x1, y1, x2, y2).
    r = max(2 * bas noktalarinin en buyuk ikili uzakligi, 0.15 * kutunun uzun kenari, 0.6 * omuz araligi, 8)."""

def blur_heads(image: np.ndarray, people: list[dict]) -> np.ndarray:
    """Her kisinin bas bolgesini mozaikler (8x8'e kucult, geri buyut);
    kopya doner. people: [{'bbox': [x1,y1,x2,y2], 'kp': [[x,y,c]*17] | None}],
    koordinatlar CERCEVE uzayinda."""

def build_strips(frames: list[Frame], samples: list[dict], event_tracks: set[int],
                 best_wall_ts: float) -> tuple[np.ndarray, np.ndarray] | None:
    """(kirp, tam). OFFSETS_SEC anlarina en yakin uc tampon karesi; her karede
    o karenin idx'ine sahip (yoksa +-3 kare icindeki en yakin) TUM iz
    ornekleriyle baslar bulaniklastirilir. kirp: olayin izlerinin uc karedeki
    birlesik kutusu + %25 pay, uc karede AYNI cerceve (hareket gorunsun);
    tam: kare oldugu gibi. Ikisi de STRIP_H yuksekligine olceklenip yan yana,
    4 px siyah ayracla. Olayin izine ait hic ornek yoksa None (gorsel yok,
    dogrulama yok -- gizlilik once)."""
```

`samples` ögeleri `{'track_id', 'idx', 'ts', 'bbox', 'kp'}` (letterbox
uzayında); `canvas_to_frame` çağıran tarafından değil, `build_strips`
içinde uygulanır.

### 2.2 `vision/evidence.py`

- `_close_episode`: `_collect_pose` yanında, en güçlü anın ±1,5 sn'si
  içindeki **kameranın tüm izlerinin** örnekleri (`track_id` eklenerek)
  işe konur (`_Job.all_samples`).
- `_write_job`: kanıt karesi yazıldıktan sonra `build_strips`; sonuç varsa
  `frames/<kök>_vk.jpg` (kırpım) ve `frames/<kök>_vt.jpg` (tam), JPEG 85.
  Adlar kanıt karesinden türer; şema, API ve veritabanı değişmez. Hata
  kanıtı durdurmaz (`last_error`, sayaç `verify_images`).

## 3. A — Doğrulama (API / tüketici)

### 3.1 `api/config.py`

| değişken | varsayılan | anlam |
|---|---|---|
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | sabit sürüm (takma ad değil) |
| `GEMINI_MODEL_FALLBACK` | `gemini-flash-lite-latest` | sabit model listede yoksa |
| `LLM_VERIFY_MODE` | `onem` | `kapali` / `onem` / `iptal` |
| `LLM_VERIFY_IMAGE` | `kirp` | `kirp` / `tam` (§5 ölçümüyle gözden geçirilir) |
| `LLM_VERIFY_MIN_CONF` | `0.8` | `iptal` kipinde "hayır"ın en düşük güveni |
| `LLM_VERIFY_WAIT_SEC` | `5.0` | görsel henüz yoksa bekleme tavanı |

`docker-compose.yml` `consumer` ortamına aynı adlar (`${...:-varsayılan}`).

### 3.2 `api/llm.py`

```python
VERIFIABLE = {"FALL", "FIGHT", "RUN", "RUN_ZONE"}   # tek karede bakilabilenler
# ZONE_VIOLATION / LOITERING / WRONG_DIRECTION bolge ve sure baglami ister: dogrulanmaz.

@dataclass
class Verdict:
    karar: str            # "evet" | "hayir" | "belirsiz" | "yok"
    guven: float | None
    gerekce: str
    gorsel: str           # "kirp" | "tam" | ""

def check_model(list_fn=None) -> str:
    """Acilista model listesini ceker; GEMINI_MODEL listedeyse onu, degilse
    GEMINI_MODEL_FALLBACK'i etkin model yapar ve tek satir uyari basar.
    Liste alinamazsa (ag, anahtar yok) GEMINI_MODEL kalir. Asla istisna yok."""

def verify_event(ctx: dict, image_path: Path, kind: str) -> Verdict:
    """Gemini'ye bulanik dogrulama gorseli + olay tipi. Yanit JSON semali:
    {"karar": enum, "guven": number 0-1, "gerekce": string <=200}.
    Basarisizlikta Verdict("yok", None, sebep, kind); ASLA istisna yok.
    Kota sogutmasi rapor ile ORTAK (_cooldown_until)."""
```

İstem (Türkçe, sabit): görüntünün bir güvenlik kamerasından, soldan sağa
1 sn arayla üç kare olduğu, yüzlerin bilerek bulanıklaştırıldığı; sistemin
"<eylem cümlesi>" tespit ettiği; **yalnız açıkça görülmüyorsa / açıkça
başka bir şeyse "hayir"**, emin değilse "belirsiz" denmesi; gerekçe tek
cümle. `generationConfig`: `responseMimeType: application/json`,
`responseSchema`, `temperature 0`. Rapor çağrısı da etkin modeli kullanır.

### 3.3 `api/notify.py _process_event`

Kur/bırak denetiminden sonra, rapordan önce:

1. Tip `VERIFIABLE` değilse veya kip `kapali` ise doğrulama yok
   (`verify_verdict` NULL kalır).
2. Görsel yolu: `frame_path`'ten `_vk` / `_vt`. Yoksa `LLM_VERIFY_WAIT_SEC`
   boyunca 1 sn'de bir olay satırı yeniden okunur; yine yoksa
   `Verdict("yok", gerekce="gorsel yok")`.
3. `verify_event`; sonuç olaya yazılır: `verify_verdict`, `verify_conf`,
   `verify_reason`, `verify_image`.
4. Uygulama:
   - `evet` / `yok`: değişiklik yok.
   - `belirsiz`: önem bir basamak düşer (`critical→high→medium→low`).
   - `hayir`, kip `onem`: önem bir basamak düşer, olay kapanmaz;
     Telegram başlığına "(doğrulama: hayır)".
   - `hayir`, kip `iptal`, güven ≥ `LLM_VERIFY_MIN_CONF`: `status =
     'false_positive'`, `audit_log` kaydı (`actor` sistem, `action`
     `olay_dogrulama_iptal`, ayrıntıda gerekçe), Telegram gönderilmez,
     `Notification(status='skipped', error='dogrulama: hayir')`.
   - Güveni eşiğin altındaki `hayir` `iptal` kipinde de `onem` gibi işler.
5. Sayaçlar: `_counters["verify_<karar>"]`.

Tüketici açılışında (`run()`), `notify.start()`'tan önce `check_model()`.

### 3.4 Veritabanı

`events`'e: `verify_verdict VARCHAR(10) CHECK (… IN ('evet','hayir','belirsiz','yok'))`,
`verify_conf REAL`, `verify_reason TEXT`, `verify_image VARCHAR(5)`.
`infra/postgres/init.sql`, `api/db/models.py`, `api/db/migrate.py`
(`ADD COLUMN IF NOT EXISTS` + kısıt deseni), `api/schemas.py EventOut`
(salt okunur alanlar). Panel arayüzü bu aşamada değişmez; alanlar API'de
ve CSV dışa aktarımında görünür (CSV sütun listesine eklenir).

## 4. Testler

`tests/test_asama14_5_dogrulama.py` (ağ / GPU yok):

- `canvas_to_frame`: 304x540 (dikey 4K'nın tek küçültülmüşü) ve 640x360
  karede bilinen noktalar; `letterbox` ile gidiş-dönüş.
- `head_region`: noktalı / noktasız; `blur_heads` baş bölgesini değiştirir,
  dışını değiştirmez.
- `build_strips`: sentetik üç kare + örneklerle iki şerit; olay izi
  örneği yoksa None; başka bir izin başı da bulanık.
- `verify_event`: `MockTransport` ile `evet / hayir / belirsiz`, bozuk JSON,
  429 (soğutma), zaman aşımı → `yok`; isteğin görsel ve şema içerdiği.
- `check_model`: listede var / yok / liste alınamadı.
- `_process_event`: üç kipte karar uygulaması (önem düşürme, iptal + audit
  + Telegram yok, eşik altı), doğrulanmayan tip, görsel yok — sahte
  `verify_event` ve sahte veritabanı oturumuyla (mevcut notify testlerinin
  deseni).
- Göç: sütunlar ve kısıt (`test_schema_sync` deseni).

## 5. Ön ölçüm (pilot kliplerle)

### 5.1 `eval/verify_eval.py` (yeni)

```
python -m eval.verify_eval --since-id <evidence.id> [--per-group 6] [--images kirp,tam]
       [--sleep 4.5] --out logs/verify145.json
```

- Kaynak: `evidence` satırları (`frame_path` + `mongo_ref` dolu), yalnız
  etiketli pilot klipler (`eval/annotations/<kamera>.json`) ve
  `VERIFIABLE` tipler.
- **Referans:** Mongo örneklerinin sahne zamanı `ts` döngüde artmaya devam
  eder; klipteki konum = `ts mod klip_süresi` (kare sayısı / FPS). Epizot
  aynı tipteki bir açıklamalı olayla (±1 sn pay) kesişiyorsa **GT-TP**,
  değilse **GT-FP**.
- `(kamera, tip, GT)` grubu başına en çok `--per-group` epizot; her biri
  için seçilen görseller ayrı ayrı `verify_event` (istekler arası
  `--sleep`).
- Rapor: görsel × GT × karar sayıları; `iptal` kipi (güven ≥ 0,8)
  uygulansaydı **elenen yanlış alarm** ve **kaybedilen gerçek olay**
  ayrı ayrı; `onem` kipinde önemi düşen gerçek olay sayısı.

### 5.2 Veri

Kanıt görselleri yeni kodla üretilmeli: tam yığın, etiketli 5 klip
(`fall_01, run_01, zone_01, mixed_01, normal_01`), `--loop`, gerçek
zamanlı değil, ~4 dk (`perf_probe run --pilot ... --extra "--max-frames N"`
ya da `run_pilot_cameras`). Tüketici o sırada `LLM_VERIFY_MODE=kapali`
ile koşar ki ölçüm kendi isteklerini yapsın (kota).

### 5.3 Karar kuralı (ölçümden önce sabit)

- **Görsel:** `kirp` ve `tam` arasında önce GT-TP'de "hayır" (kaçırma)
  sayısı az olan, eşitse GT-FP'de "hayır" çok olan seçilir.
- **Kip:** varsayılan `onem` kalır. Yol haritası: "kaçırma varsa iptal
  kapalı kalır". Pilot ölçümde GT-TP'de güveni ≥ 0,8 bir "hayır" bile
  varsa `iptal` önerilmez; yoksa yine de saha kayıtları (14B) beklenir,
  çünkü pilot küme küçük.

## 6. Kabul (bu aşamada)

- Testler yeşil; tam paket hatasız.
- Pilot ön ölçüm tablosu (§5.1) ham sayılarla `DURUM.md`'de; saha
  kayıtlarındaki iptal / kaçırma "veri bekliyor".
- Canlı duman: tam yığında tüketici `onem` kipinde birkaç olaya karar
  yazıyor (`verify_verdict` dolu), gecikme bildirime eklenen süre olarak
  ölçülür.

## 7. Dosya listesi ve iş bölümü

| parça | dosyalar |
|---|---|
| **V — görü** | `vision/verify_image.py` (yeni), `vision/evidence.py`, testlerin V kısmı |
| **A — API** | `api/config.py`, `api/llm.py`, `api/notify.py`, `api/workers/consumer.py`, `api/db/models.py`, `api/db/migrate.py`, `infra/postgres/init.sql`, `api/schemas.py`, CSV dışa aktarımı, `docker-compose.yml` (`consumer` ortamı), testlerin A kısmı |
| **E — ölçüm** | `eval/verify_eval.py` (yeni) |

V ve A paralel; test dosyası iki parçaya bölünür:
`tests/test_asama14_5_gorsel.py` (V) ve `tests/test_asama14_5_dogrulama.py`
(A). E, A'nın `verify_event`'ini kullanır; A'dan sonra.

## 8. Sınırlar

- Tek kare / üç kare RUN'ı yürümeden ayırmakta zayıf olabilir; ölçüm
  gösterecek.
- Bölge ve süre türleri doğrulanmaz.
- Panelde doğrulama sonucu gösterilmez (API ve CSV'de var).
