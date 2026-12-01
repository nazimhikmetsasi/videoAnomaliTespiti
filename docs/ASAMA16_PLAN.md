# Aşama 16 — Hız: uygulama planı (2026-11-30)

Kapsam ve kabul: `docs/YOL_HARITASI.md` §16. Üç iş: **16a CPU rekabeti**,
**16b 4K donanımla çözme**, **16c TensorRT FP16**. Önce ölçüm düzeni (§1),
sonra her iş için "bugün ne ölçüldü → ne yazılacak → nasıl kabul edilecek".

**Uygulayıcıya not:** burada yazmayan davranış değişikliği yapılmaz. Kötü
sayı saklanmaz; eşik, sonuç güzel çıksın diye sonradan oynatılmaz. Karar
kuralları (§3.5, §4.6) ölçümden ÖNCE burada sabitlendi.

---

## 0. Bugün bilinenler (ölçülmüş, arşivden)

| bulgu | sayı | kaynak |
|---|---|---|
| Docker yığını ayaktayken görü FPS'i | 36,5 → 12–15 (tek klip, Aşama 5) | `DURUM_ARSIV.md` Aşama 5, madde 3 |
| Aynı düşüş Aşama 6'da | **tekrar etmedi**: 4K dışı kliplerde 23–31 FPS | `DURUM_ARSIV.md` Aşama 6, Ölçüm 7 |
| `--kafka` açıkken | 36,5 → 31,8; librdkafka iş parçacığı **varsayım** | `DURUM.md` açık sorular |
| 13.1 ardışık koşular | 36,3 → 24,9 → 11,8 → 11,3 → 11,2; sebep GPU'da açık oyun | `DURUM.md` 13.1 |
| Oyun kapalı, 3 kamera, 30 dk | 29,3 FPS sabit | `DURUM.md` 13.1 |
| `run_01` (H.264, 2160x3840 dikey, 30 FPS, 467 kare) | hat 9,3–16 FPS; ön işleme 23,9–29,9 ms | `DURUM_ARSIV.md` Aşama 2, 6 |
| `run_01` gerçek zamanlı | hat 12,8 FPS, kaynak 30 istiyor; gecikme 39,3 → 72,8 sn (geçersiz) | `DURUM_ARSIV.md` 12.4 |
| Çıkarım (YOLO26s-pose, PyTorch FP16) | 17,8–18,7 ms/kare tek kamera; 4 kamera toplu 10,5 ms/kare | Aşama 2.1, 10.3 |

Çıkarımlar (koddan, ölçülmedi):

- `pace_lag` yalnız **yakalama iş parçacığının** (çözme + tampon kopyası)
  kaynak hızına yetişip yetişmediğini ölçer. Gerçek zamanlı kipte devir
  teslim tek yuvalı ve eskiyi düşürür; hat yavaşsa kare düşer, `pace_lag`
  büyümez. Yani 4K'daki `pace_lag` sorunu **yakalama tarafındadır**.
- 4K karede bugün **iki** küçültme var: yakalama iş parçacığında tampon
  kopyası (`INTER_AREA`, 960 genişliğe, `source.py:_buffer_copy`) ve ana
  döngüde `letterbox` (`INTER_LINEAR`, 960x540 kutuya). 10.2'de
  `INTER_AREA` 4K'da `INTER_LINEAR`'dan 4,4 kat yavaş ölçüldü; ilki hâlâ
  yakalama iş parçacığında çalışıyor.
- Görü süreci tek Python süreci; yakalama, kanıt, kalp atışı, eşik, WS ve
  Kafka iş parçacıkları GIL için ana döngüyle yarışır. "CPU rekabeti"nin bir
  kısmı süreç içi olabilir; dış süreç ölçümü bunu göstermez (§2.2).

**Ortam (2026-11-30):** i7-12650H (10 çekirdek / 16 iş parçacığı), 16 GB,
RTX 3050 Laptop 4 GB, sürücü 616.56; Python 3.11.9, torch 2.5.1+cu121,
ultralytics 8.4.127, OpenCV 5.0.0 (FFMPEG hazır ikili, `CAP_PROP_HW_ACCELERATION`
var), onnxruntime-gpu 1.22.0, psutil 7.2.2. **TensorRT kurulu değil**, sistemde
`ffmpeg` ikilisi yok.

---

## 1. Ölçüm düzeni (üç iş için ortak)

### 1.1 Ön koşullar (her ölçüm oturumunun başında, `perf_probe preflight`)

- GPU'yu kullanan oyun yok (`nvidia-smi --query-compute-apps`). 13.1'de açık
  bir oyun FPS'i üçte bire indirdi.
- Tarayıcı kapalı (Aşama 2'de açık tarayıcı FPS'i koşudan koşuya %40
  oynattı). Kapatılamıyorsa kayda geçer.
- Adaptör takılı (dizüstü pilde kısılır).
- Docker yığını kurulu; koşullar arasında `docker compose pause / unpause`
  ile açılıp kapatılır (yeniden kurma değil: hızlı ve kapsayıcı durumu
  korunur).
- Ölçüm sonunda artık Python süreçleri temizlenir.

### 1.2 Makinenin kendi sürüklenmesini ayırmak

Sorun: aynı ayarla ardışık koşular 36 → 11'e kayabildi. Üç önlem:

1. **Nöbetçi koşu.** Her serinin başında ve sonunda aynı "çıplak" koşu
   (koşul A: yığın duraklatılmış, görü yalnız `--rules`). Nöbetçi
   değişimi `(A_son − A_ilk) / A_ilk`. **|değişim| > %10 ise seri geçersiz**;
   o seriden yalnız yan yana koşuların farkı yorumlanır, mutlak sayı değil.
2. **Palindromik sıra.** Koşullar `A B C C B A` sırasıyla koşulur; doğrusal
   bir kayma (ısınma) her koşulun ortalamasına eşit biner ve farkı bozmaz.
3. **Makine durumu her koşuda kaydedilir:** GPU sıcaklığı ve SM saati,
   Windows `% Processor Performance` (100'ün altı = kısılma, üstü = turbo),
   toplam CPU ve süreç grubu başına çekirdek. Kayma olduğunda sebebi
   (ısı, arka plan süreci) sayıdan okunabilir.

Koşular arası 20 sn boşta bekleme. Her koşu sabit kare sayısıyla biter
(`--max-frames`), süreyle değil: rapor süreç kapanırken basıldığı için
süreci dışarıdan öldürmek raporu kaybettirir.

### 1.3 Araç: `eval/perf_probe.py` (yeni)

```
python -m eval.perf_probe preflight
python -m eval.perf_probe run --label A1 --out logs/perf16.jsonl [--interval 2.0]
       [--code-root <dizin>] [--pilot fall_01,zone_01,police_run [--bare]]
       [--extra "--max-frames 1500"] [-- <komut ...>]
python -m eval.perf_probe decode --source data/pilot/run_01.mp4 [--hw]
       [--work none|old|new] [--frames 0] [--diff 0] [--label ..] [--out ..]
python -m eval.perf_probe summary logs/perf16.jsonl [--sentinel A]
```

**`preflight`:** GPU uygulamaları (`nvidia-smi --query-compute-apps=pid,process_name`),
`python.exe` dışındakiler `UYARI` ile; `psutil.sensors_battery()` (adaptör);
3 sn içinde en çok CPU yiyen 8 süreç; `docker ps` durumları. Çıkış kodu
her zaman 0 (karar insanda).

**`run`:** alt süreci başlatır, çıktısını hem ekrana hem
`logs/perf16_<label>.log`'a yazar, bitene kadar `--interval` sn'de bir
örnekler, sonunda `--out`'a **bir JSON satırı** ekler.

- Komut ya `--` sonrasında açıkça verilir ya `--pilot` ile kurulur:
  `--pilot` `.env`'i okur (`scripts.run_pilot_cameras.load_env_file`),
  `login` + `fetch_cameras` ile kaynakları API'den alır,
  `build_run_command` ile **dağıtımdaki komutun aynısını** kurar, sonuna
  `--extra`'yı ekler. `--bare` aynı kaynaklarla yalnız
  `--source/--camera-id/--rules/--loop` bırakır (WS, Kafka, kanıt, eşik,
  kalp atışı yok); `--bare` API'ye yine de bir kez bağlanır (kaynak listesi
  için) — yığın duraklatılmışsa kaynaklar `--` ile açık verilir.
- `--code-root`: görü kodunun alınacağı dizin (ana dizin = "önce",
  worktree = "sonra"). Alt süreç **ana dizinde** (`--data-root`,
  varsayılan bu betiğin `ROOT`'u) koşar; kod kökü
  `python -u -c "import sys, runpy; sys.path.insert(0, KOK); sys.argv=['vision.run']+sys.argv[1:]; runpy.run_module('vision.run', run_name='__main__')" <args>`
  ile en öne alınır (`-m` çalışma dizinini öne koyduğu için ana dizinin
  kodu kazanırdı). Ortama `.env` değerleri geçirilir.
- Örnekler (her `--interval`):
  - `psutil.cpu_percent()` toplam; süreç grupları **çekirdek** biriminde
    (`cpu_percent / 100`): `goru` (alt süreç ve çocukları), `docker`
    (`vmmem*`, `com.docker.*`, `Docker Desktop*`, `wslservice*`,
    `wslhost*`), `tarayici` (`brave`, `chrome`, `msedge`, `firefox`),
    `diger`. `AccessDenied` alan süreç sessizce `diger`e değil
    `erisilemedi` sayacına yazılır.
  - `nvidia-smi --query-gpu=utilization.gpu,temperature.gpu,clocks.sm,power.draw --format=csv,noheader,nounits`
  - `typeperf "\Processor Information(_Total)\% Processor Performance" -sc 1`
    (ayrı iş parçacığında; ~1 sn sürer)
  - her 10 sn'de `docker stats --no-stream --format "{{json .}}"`:
    kapsayıcı başına CPU (çekirdek = `CPUPerc / 100`).
- JSON satırı: `label, cmd, code_root, started, duration_sec, exit_code,
  tcn (bool, "TCN hakemi acik" satırından), fps_total, fps_per_cam [..],
  infer_ms_med [..], loop_ms_med [..], pre_ms_med [..], pace_lag [..],
  hw_decode [..], cpu {total_cores, goru, docker, tarayici, diger}
  (ortalama), docker_by_container {ad: çekirdek}, gpu {util, temp_mean,
  temp_max, sm_mhz}, cpu_perf_pct, threads [..] (varsa §2.2 tablosu)`.
- Ayrıştırma görü raporunun satırlarından yapılır (§5.1'deki biçimler
  sözleşmedir).

**`decode`:** hattı açmadan, yalnız yakalama işini ölçer — 4K'da sorunun
hangi parçada olduğunu ayırmak için (§3.2).

- `cv2.VideoCapture(src, cv2.CAP_FFMPEG, [cv2.CAP_PROP_HW_ACCELERATION, cv2.VIDEO_ACCELERATION_ANY])`
  (`--hw`) ya da düz `cv2.VideoCapture(src)`; açıldıktan sonra
  `cap.get(cv2.CAP_PROP_HW_ACCELERATION)` değeri ve adı raporlanır.
- `--work none`: yalnız çözme. `old`: bugünkü yakalama işi
  (`source.py`'deki `INTER_AREA` tampon kopyası). `new`: §3.3'teki tek
  `INTER_LINEAR` küçültme (`preprocess.fit_size` ile).
- Rapor: kare sayısı, duvar süresi, **kare/sn**, süreç CPU zamanı /
  duvar süresi (= çekirdek), kare başına medyan / p95 ms.
- `--diff N`: ilk N kareyi yazılımla ve donanımla çözer, kare başına en
  büyük mutlak piksel farkını basar (H.264 çözme bit düzeyinde tanımlı;
  fark 0 beklenir, değilse tespit girdisi değişir ve not edilir).

**`summary`:** dosyadaki satırları sırasıyla tablo olarak basar; etiketin
sondaki rakamları atılarak koşul gruplanır (`A1`, `A2` → `A`), grup başına
ortalama / en düşük / en yüksek FPS; `--sentinel A` ile nöbetçi değişimi
ve %10 kuralı.

Testler (`tests/test_asama16_olcum.py`, GPU / Docker gerektirmez):
rapor ayrıştırma (örnek çıktı metniyle; tek ve çok kamera, `pace_lag`,
`--perf-threads` tablosu, TCN satırı), süreç adı → grup eşlemesi,
`docker stats` JSON satırı → çekirdek, `typeperf` çıktısı ayrıştırma,
`summary` gruplama ve nöbetçi kuralı, `--pilot --bare` komut kurulumu
(sahte kamera listesiyle, ağ yok).

---

## 2. 16a — CPU rekabeti

### 2.1 Tanı serisi S1 (değişiklikten önce, ana dizin kodu)

İş yükü: 3 dosya kamerası `fall_01,zone_01,police_run`, `--loop`, gerçek
zamanlı DEĞİL (dağıtımdaki `run_pilot_cameras` komutu da gerçek zamanlı
değil; ölçülen şey hattın kapasitesi), `--max-frames 1500`.

| koşul | görü | yığın |
|---|---|---|
| A (nöbetçi) | `--pilot ... --bare` (yalnız `--rules`, TCN açık) | duraklatılmış |
| B | A ile aynı | açık, boşta (görü yayın yapmadığı için Spark'a veri yok) |
| C | `--pilot ...` dağıtım komutu: WS, Kafka, kanıt, eşik, kalp atışı, nabız | açık |
| C0 | C + `--tick-sec 0` (13.1'den kalan: nabzın FPS etkisi) | açık |

Sıra: `A1 B1 C1 C01 C02 C2 B2 A2` (8 koşu, ~25 dk). Panel kapalı (WS'ye
istemci yok, JPEG kodlanmaz); bu bir sınır olarak not edilir.

Okunacaklar: A→B farkı = boştaki yığının bedeli; B→C = görünün kendi yan
işlerinin + aktif yığının bedeli; C↔C0 = nabız. Her koşuda toplam CPU
doygun mu (16 mantıksal çekirdeğin kaçı), `docker` grubu kaç çekirdek,
hangi kapsayıcı.

### 2.2 Süreç içi tablo: `vision.run --perf-threads` (yeni bayrak)

Dış ölçüm görü sürecini tek sayı görür. Bayrak açıkken döngü başında ve
kapanıştan hemen önce `psutil.Process().threads()` alınır; Python iş
parçacıkları `threading.enumerate()`'in `native_id`'siyle adlandırılır,
adsızlar (CUDA, ONNX Runtime, FFmpeg, librdkafka) tek satırda toplanır.
Rapor (bkz. §5.1): ad, döngü boyunca CPU sn, ortalama çekirdek. Python
iş parçacığının CPU süresi kabaca GIL'i tuttuğu süredir; ana döngünün
GIL'i kime kaptırdığını gösterir. S1'deki C koşularında açık.

### 2.3 Düzeltme adayları (S1'den sonra seçilir)

| aday | ne zaman | nasıl |
|---|---|---|
| **Docker CPU sınırı** | her durumda ölçülür (yol haritası) | `docker update --cpus` ile canlı açılıp kapatılır (yeniden kurma yok); kalıcı değer `docker-compose.yml`'e servis düzeyinde `cpus:` olarak |
| WSL sanal makinesine çekirdek sınırı | `docker` grubu kapsayıcı toplamından belirgin fazlaysa | `%UserProfile%\.wslconfig` `processors=`; depo dışı, yalnız kullanıcıya önerilir |
| görü süreci önceliği | toplam CPU doygunsa | `--priority above` → `psutil.Process().nice(ABOVE_NORMAL_PRIORITY_CLASS)` |
| süreç içi sıcak nokta | §2.2 tablosunda ana döngü dışı bir Python iş parçacığı ≥ 0,3 çekirdekse | o iş parçacığının işi; ayrı plan eki |

Başlangıç sınırları (S1'deki kapsayıcı ölçümüne göre düzeltilir; tepe
kullanımın altına inilmez): `spark 2.0` (`local[2]`), `kafka 1.0`,
`mongo 1.0`, `postgres 1.0`, `api 1.0`, `consumer 1.0`, `kafka-init` ve
`spark-eval` sınırsız (kısa ömürlü / değerlendirme). Toplam tavan 7
çekirdek; görüye en az 9 mantıksal çekirdek kalır.

Seçilen düzeltmeler bu dosyaya "§2.5 S1 sonrası karar" olarak eklenir,
sonra uygulanır.

### 2.4 Doğrulama serisi S2 ve kabul

`A1 C1 C*1 C*2 C2 A2`; C* = sınırlar açık + worktree kodu + seçilen
düzeltme. **Kabul:** tam yığında (C) canlı FPS öncesi / sonrası ham
sayılarla, nöbetçi değişimiyle birlikte `DURUM.md`'de. Kazanç yoksa da
yazılır; sınırlar zararsızsa (C* ≥ C − gürültü) yine de kalır, çünkü 24
saatlik koşuda (18) yığının ani CPU tepeleri görüyü aç bırakmasın.

---

## 3. 16b — 4K donanımla çözme

### 3.1 Bugün

`run_01` gerçek zamanlı akarken `pace_lag` 0,5 sn'yi aşıyor, 4K gecikmesi
ölçülemiyor. Hangi parçanın yetişemediği (çözme mi, `INTER_AREA` mı, GIL
mi) ayrıştırılmadı.

### 3.2 Ayrıştırma serisi S0 (`perf_probe decode`, yığın duraklatılmış)

`run_01` üzerinde: `sw/none`, `sw/old`, `sw/new`, `hw/none`, `hw/old`,
`hw/new`, sonra ters sırayla bir kez daha; ayrıca `--diff 60`.
Karşılaştırma için `fall_01` (768x432) ve `normal_01` (1280x720) üzerinde
`sw/none` ve `hw/none` (donanımla çözme küçük karede zarar veriyor mu).

Okunacak: kaynak 30 FPS istiyor; `sw/old` 30'un altındaysa yakalama
tek başına yetişemiyor demektir. `sw/none` ile `sw/old` farkı tampon
kopyasının, `sw` ile `hw` farkı çözmenin payı.

### 3.3 Yazılacak

**`vision/stages/preprocess.py`**

```python
def fit_size(w: int, h: int, box_w: int = FRAME_W, box_h: int = FRAME_H) -> tuple[int, int] | None:
    """Kare kutudan buyukse letterbox'in kullanacagi (new_w, new_h); degilse None.
    Yuvarlama letterbox ile BIREBIR ayni: scale = min(box_w / w, box_h / h),
    new = max(1, round(boyut * scale))."""
```

- `letterbox` bu fonksiyonu kullanır (tek yuvarlama kaynağı) ve hedef
  boyut kaynak boyutuna eşitse `cv2.resize` çağırmaz.

**`vision/source.py`**

```python
class VideoSource:
    def __init__(self, source, *, buffer_frames=BUFFER_FRAMES,
                 reconnect_max_sec=RECONNECT_MAX_SEC, loop=False, realtime=False,
                 hw_decode: bool = False,
                 fit: tuple[int, int] | None = None) -> None: ...
    hw_accel: int          # cap.get(CAP_PROP_HW_ACCELERATION) son acilista; 0 = yazilim
    hw_note: str           # "kapali" / "d3d11" vb. / "istendi, acilamadi (yazilim)"
```

- `fit` verilirse yakalama iş parçacığı kareyi `fit_size(*fit)` sonucu
  büyükse **bir kez** `DOWNSCALE_INTERP` (`INTER_LINEAR`) ile küçültür;
  kuyruğa VE tampona aynı küçük kare gider. Böylece `_buffer_copy`
  (genişlik ≤ 960) ve `letterbox`'taki küçültme (§3.3 no-op) devreden
  çıkar: 4K'da iki küçültme → bir.
- Kutudan küçük kare (`zone_01` 640x360) dokunulmadan geçer; büyütme
  yine `letterbox`'ta.
- `fit=None` (varsayılan) bugünkü davranış: `eval/` betikleri değişmez.
- `hw_decode=True`: dosya ve RTSP kaynağında
  `cv2.VideoCapture(target, cv2.CAP_FFMPEG, [cv2.CAP_PROP_HW_ACCELERATION, cv2.VIDEO_ACCELERATION_ANY])`.
  Açılmazsa ya da ilk `read()` başarısızsa **bir kez** yazılımla yeniden
  açılır, `hw_note = "istendi, acilamadi (yazilim)"`, tek satır uyarı
  basılır. Webcam'de yok sayılır. `__init__`'teki FPS yoklaması yazılımla
  kalır.
- Döngüde başa sarma (`CAP_PROP_POS_FRAMES = 0`) donanımla çözmede de
  aynı; S4'te doğrulanır.

**Eşdeğerlik (ölçümle değil kurgu ile):** `letterbox(ham)` ile
`letterbox(fit(ham))` CLAHE kapalıyken **bit düzeyinde aynıdır** — aynı
`fit_size`, aynı yöntem, ikinci adımda ölçek tam 1. Tek fark CLAHE
kapısı: `needs_clahe` artık küçültülmüş kareden 1/8 örnekliyor; eşik
sınırındaki karede karar değişebilir (`run_01`'de CLAHE 0/467). Kanıt
klibi dikey 4K'da 960x1707 yerine 304x540 olur (panel zaten 960x540
gösteriyor); yatay 16:9 4K'da değişmez (960x540).

**`vision/camera.py`:** `VideoSource(..., hw_decode=getattr(args, "hw_decode", False), fit=(FRAME_W, FRAME_H))`.

**`vision/run.py`:** `--hw-decode` bayrağı; raporda her zaman
`donanimla cozme` satırı, gerçek zamanlı kipte her zaman `pace_lag`
satırı (§5.1). Mevcut "GERCEK ZAMANLI AKIS TUTTURULAMADI" uyarısı kalır.

**Varsayılan:** `--hw-decode` kapalı başlar. S0 + S4 sonucunda donanımla
çözme 4K'da yazılımdan hızlıysa ve küçük karede FPS kaybettirmiyorsa
`scripts/run_pilot_cameras.py` `build_run_command`'a eklenir (dağıtım
açık, değerlendirme kapalı — tekrar edilebilirlik).

**ffmpeg NVDEC yedeği:** yalnız OpenCV yolu kabulü geçemezse. Sistemde
`ffmpeg` yok; indirme kullanıcı onayıyla. Plan eki olarak yazılır.

Testler (`tests/test_asama16_hiz.py`):
- `fit_size`: 3840x2160 → (960, 540); 2160x3840 → (304, 540);
  1280x720 → (960, 540); 640x360 → None; 960x540 → None.
- Bit eşdeğerliği: rastgele 2160x3840 ve 3840x2160 dizilerde
  `letterbox(a)` == `letterbox(resize(a, fit_size(...)))`.
- `letterbox` hedef = kaynak boyutunda `cv2.resize` çağırmıyor (yama ile).
- `VideoSource(fit=...)`: `tmp_path`'e `cv2.VideoWriter` ile yazılmış
  1920x1080 sentetik klip → kuyruktaki kare 960x540, tampondaki aynı
  boyut; `fit=None` → 1920x1080 (bugünkü davranış).
- `hw_decode=True` aynı klipte kare okur (donanım varsa da yoksa da),
  `hw_note` boş değil, `hw_accel` int.

### 3.4 Kabul serisi S4 (tam yığın, `run_01` tek başına, gerçek zamanlı)

`perf_probe run --pilot run_01 --extra "--realtime --max-frames 2700"`
(~90 sn × 30 FPS), yanda `python -m eval.latency_watch --camera run_01`.
Sıra: `R_once1 R_sonra1 R_sonra2 R_once2`; önce = ana dizin kodu,
yazılım; sonra = worktree kodu + `--hw-decode`. Her koşuda `pace_lag`,
hat FPS'i, düşen kare, olay sayısı; `latency_watch --report --since-id`
ile koşu başına gecikme (medyan, aralık, "ÖLÇÜM GEÇERSİZ" uyarısı).

**Kabul:** "sonra" koşularında `pace_lag` < 0,5 sn ve 4K gecikmesi
geçerli olarak ölçülmüş (latency_watch uyarısız). Hat FPS'i 30'un
altında kalabilir (kare düşer, zaman tabanlı pencereler 13.3'ten beri
buna dayanıklı); bu sayı da yazılır.

---

## 4. 16c — TensorRT FP16

### 4.1 Kurulum (kullanıcı onayıyla)

`venv/Scripts/python.exe -m pip install tensorrt-cu12` (sürüm kurulumda
sabitlenir ve `DURUM.md`'ye yazılır; indirme ~GB düzeyinde). Kurulmazsa
16c yapılmaz, sebebiyle yazılır. `requirements.txt`'ye yalnız
benimsenirse, yorumlu isteğe bağlı satır olarak girer.

### 4.2 Motor üretimi: `scripts/fetch_models.py --engine`

```python
def build_engine(weights: Path = MODELS_DIR / "yolo26s-pose.pt", *, batch: int = 6) -> Path:
    """FP16 TensorRT motoru: models/yolo26s-pose.engine.
    YOLO(weights).export(format="engine", half=True, imgsz=(544, 960),
                         dynamic=True, batch=batch, device=0, simplify=False)"""
```

- Girdi şekli **(B, 3, 544, 960)**: hat 960x540 letterbox veriyor,
  PyTorch yolu da `rect` ile 540'ı 544'e tamamlıyor. Kare (960x960) motor
  %77 fazla piksel işler ve karşılaştırmayı bozar. Uygulayıcı her iki
  arka uçta gerçek girdi tensörünün şeklini doğrular ve rapora yazar.
- `batch=6` (veritabanındaki kamera sayısı tavanı); dinamik toplu boyut
  1..6. Üretim süresi ve motor boyutu yazılır.
- Motor makineye ve TensorRT sürümüne bağlıdır; `*.engine` zaten
  `.gitignore`'da.

### 4.3 `vision/stages/pose_detector.py`

- `weights` uzantısı `.engine` ise: `quantize` geçilmez (FP16 motorda
  gömülü), `_register_feats_hook` zaten `nn.Module` bulamayıp devre dışı
  kalır (YOLO26 end2end, ReID ayrı ağdan; değişiklik yok).
- `max_batch: int` özelliği: motorda motorun en büyük toplu boyutu
  (ultralytics üst verisinden ya da motor profilinden), PyTorch'ta
  `sys.maxsize`.
- `vision/run.py`: kaynak sayısı `detector.max_batch`'i aşarsa açık hata
  ve çıkış 2 (`check_batch(n, max_batch) -> str | None`, saf fonksiyon,
  testli).
- Başlangıçta tek satır: `dedektor: <yol> (tensorrt fp16 | pytorch fp16)`.

### 4.4 Ölçüm serisi S3 (yığın duraklatılmış)

1. **ms/kare:** `fall_01` tek kamera (`--loop --rules --max-frames 1500`)
   ve 3 kamera (`fall_01,zone_01,police_run`), her biri `PT TRT TRT PT`
   sırasıyla. Çıkarım medyan / p95 (rapordaki "cikarim" satırı, toplu
   çağrı kameraya bölünmüş hâli), döngü medyanı ve uçtan uca FPS.
   10.2 dersi: çıkarım kritik yoldaysa FPS artar, değilse artmaz; ikisi de
   yazılır.
2. **Doğruluk:** `python -m eval.tcn_eval --modes rule,hybrid --limit 15 --fps 0 --weights <pt|engine> --out logs/trt16_<ad>.json`,
   sıra `PT TRT PT` (iki PT koşusu çalıştırmadan çalıştırmaya gürültüyü
   verir), sonra `--compare`. FALL ham / süzgeçli F1 ve TP/FP/FN, toplam
   F1, diğer tipler.
3. Yan kontrol: `fall_01`'de iki arka ucun kare başına iz sayısı ve
   anahtar nokta konum farkı (medyan piksel) — doğruluk farkı çıkarsa
   nereden geldiğini gösterir.

### 4.5 Karar kuralı (ölçümden önce sabit)

TensorRT **benimsenir** ancak:
- çıkarım ms/kare tek ve 3 kamerada **≥ %15** düşer, VE
- holdout hibrit FALL TP / FP / FN, PT'nin iki koşusunun aralığından en
  fazla 1 sayı sapar ve toplam F1 düşüşü ≤ 0,02, VE
- uçtan uca FPS nöbetçi gürültüsünden (S3'ün A koşularının farkı) büyük
  artar.

Biri tutmazsa **vazgeçilir**: kod (motor desteği) kalır, varsayılan
PyTorch FP16 kalır, sayılar `DURUM.md`'ye yazılır. INT8 denenmez.

Benimsenirse: `run_pilot_cameras.build_run_command` motor dosyası
varsa `--model models/yolo26s-pose.engine` geçer; yoksa `.pt` (motor
makineye bağlı, her kurulumda yeniden üretilir).

Testler (`tests/test_asama16_hiz.py`): `.engine` yolunda `quantize`
kwargs'a girmiyor (sahte `YOLO` ile), `check_batch`, `fetch_models`
argümanı (`--engine` `build_engine`'i çağırıyor; export sahte).

---

## 5. Sözleşmeler

### 5.1 Görü raporu satırları (`perf_probe` bunları ayrıştırır)

Var olanlar (değişmez):

```
  gercek FPS           : 12.3
  cikarim                    14.2       18.0
  on isleme                   1.7        2.9
  dongu toplam               60.1       75.3
  TOPLAM: 3 kamera, 35.1 FPS (kamera basina ortalama 11.7)
  TCN hakemi acik (tcn_min_conf=0.6)
```

Yeni:

```
  pace_lag             : 0.12 sn
  donanimla cozme      : d3d11
  dedektor: models/yolo26s-pose.engine (tensorrt fp16)

  IS PARCACIGI CPU (--perf-threads, 182.4 sn)
    MainThread                       95.1     0.52
    capture                          41.0     0.22
    yerel (23 adet)                 120.3     0.66
```

`pace_lag` ve `donanimla cozme` kamera başına raporun içinde ("gercek FPS"
satırından sonra); iş parçacığı tablosu süreç başına bir kez, kamera
raporlarından sonra. Sütunlar: ad (28), CPU sn (8.1f), çekirdek (6.2f).

### 5.2 Dosya listesi ve iş bölümü

| parça | dosyalar | bağımlılık |
|---|---|---|
| **Ö — ölçüm aracı** | `eval/perf_probe.py` (yeni), `tests/test_asama16_olcum.py` (yeni) | §5.1 biçimleri; `scripts/run_pilot_cameras.py`'den yalnız içe aktarır, değiştirmez |
| **G — görü** | `vision/stages/preprocess.py`, `vision/source.py`, `vision/camera.py`, `vision/run.py`, `vision/stages/pose_detector.py`, `scripts/fetch_models.py`, `tests/test_asama16_hiz.py` (yeni) | §5.1 biçimleri |
| **Y — yığın** | `docker-compose.yml` (`cpus:`), `scripts/run_pilot_cameras.py` (`--hw-decode` / motor) | S1, S0, S3 sonuçları |

Ö ve G paralel yazılır; Y ölçümden sonra. Tam test paketi her parçadan
sonra yeşil kalır (bugün: 13.7 sonu tam paket hatasız).

### 5.3 Ölçüm oturumu sırası (makine ~2 saat boşta)

1. `preflight`
2. S0 — çözme ayrıştırması (~5 dk)
3. S1 — CPU tanı serisi (~25 dk) → §2.5 karar eki
4. S3 — TensorRT ms/kare (~15 dk) + `tcn_eval` × 3 (~30–45 dk)
5. Y — sınırlar / varsayılanlar
6. S2 — CPU doğrulama (~20 dk)
7. S4 — 4K tam yığın + gecikme (~15 dk)
8. Artık süreç temizliği; `DURUM.md`

---

## 6. Kabul tablosu (`DURUM.md`'ye ham sayılarla)

| ölçüt | önce | sonra |
|---|---|---|
| tam yığın (C), 3 kamera toplam FPS | S1 C | S2 C* |
| nöbetçi değişimi (S1, S2) | % | % |
| yığın bedeli (A→B, B→C), nabız (C↔C0) | çekirdek, FPS | — |
| TensorRT çıkarım ms/kare (1 ve 3 kamera) | PT | TRT |
| TensorRT FALL F1 ve toplam F1 farkı | PT ×2 | TRT |
| `run_01` gerçek zamanlı `pace_lag` | S4 önce | S4 sonra (< 0,5 sn) |
| 4K gecikmesi (medyan, aralık, n) | ölçülemez / geçersiz | S4 sonra |
| çözme kare/sn ve çekirdek (S0) | sw | hw |

## 7. Uygulama notları (kod yazıldıktan sonra)

- **İşlemci performans yüzdesi PDH ile okunuyor**, `typeperf` ile değil:
  Türkçe Windows'ta `typeperf` İngilizce sayaç adını kabul etmiyor ("No
  valid counters"). `PdhAddEnglishCounterW` yerel ayardan bağımsız; ilk
  okuma %123.
- **Etiket gruplama yalnız son rakamı atar:** `A1`→`A`, `C01`→`C0`,
  `C1`→`C`. Bu yüzden etiketler tek haneli sayıyla biter (§2.1'deki sıra
  buna uygun).
- **`--code-root` yalnız `--pilot` ile kurulan komuta uygulanır.** A
  koşusu da `--pilot --bare` ile kurulur; kaynak listesi API'den geldiği
  için A'da `api` ve `postgres` duraklatılmaz (boştalar), geri kalan
  servisler duraklatılır.
- **Donanımla çözülen kare yazılımla bit düzeyinde aynı DEĞİL.** `fall_01`
  ilk 20 karede en büyük piksel farkı 14, her karede sıfırdan farklı
  (oyun açıkken alınmış ilk sayı; büyük olasılıkla renk dönüşümü, çözme
  değil). Sonuç: `--hw-decode` tespit girdisini biraz değiştirir.
  Değerlendirme (`eval/`) yazılımla kalır; S0'da `run_01` için de `--diff`
  alınır ve benimsenirse 4K'da pilot sonuçlarının değişmediği bir
  `pilot_eval` koşusuyla gösterilir.
- İlk duman sayıları (oyun açıkken, ölçüm değil): `fall_01` (768x432)
  yazılım 1635 kare/sn, donanım 471 kare/sn; `run_01` 120 kare,
  gerçek zamanlı: yazılım + tek küçültme `pace_lag` 0,06 sn, donanım
  0,39 sn. Donanımla çözmenin 4K'da kazanç getireceği varsayılmaz; S0
  karar verir.

**Düzeltme (§2.3):** `docker update --cpus 0` tavanı kaldırmıyor, sessizce
yok sayıyor; tavan canlı açılabilir ama kapatılamaz (yalnız kapsayıcı
yeniden kurularak). S2'de `C2`, `B2` ve S4'te "önce" koşuları bu yüzden
tavanlı koştu (`DURUM.md` Aşama 16).

### 7.0 S1 sonrası karar (§2.5, 2026-11-30)

S1 (`logs/perf16_s1.jsonl`, worktree kodu, 3 kamera, 1500 kare):

| koşu | A1 | B1 | C1 | C01 | C02 | C2 | B2 | A2 |
|---|---|---|---|---|---|---|---|---|
| toplam FPS | 52,0 | 51,9 | 44,9 | 45,2 | 46,7 | 45,5 | 50,6 | 51,7 |
| makine CPU (çekirdek / 16) | 3,2 | 3,2 | 5,8 | 5,9 | 5,3 | 5,7 | 4,2 | 3,5 |

- Nöbetçi değişimi −%0,6: seri geçerli. **36 → 12–15 düşüşü tekrar
  etmedi**; tam yığının bedeli ~%11 (51,9 → 45,5–46,7). Makine CPU'su hiç
  doymadı; ana iş parçacığı her koşulda ~0,96 çekirdekte: hat tek
  iş parçacığına (GIL) bağlı.
- **Kök neden süreç içinde:** C'de `health-client` 0,25–0,27 çekirdek,
  üç eşik iş parçacığı 0,13–0,17'şer. `httpx.get/patch` her çağrıda yeni
  SSL bağlamı kuruyor (OpenSSL 3.0.13): çağrı başına 206 ms CPU, kalıcı
  istemciyle 1,6 ms (ölçüldü). Her aşama C'de aynı oranda yavaşlıyor
  (çıkarım 11,2 → 11,8 ms, ön işleme `zone_01` 7,8 → 9,5, TCN 1,6 → 2,1).
- Kazara bulgu: **yığını `docker compose pause` ile duraklatmak Spark'ı
  düşürüyor** (unpause sonrası `RpcEndpointNotFoundException`, kapsayıcı
  yeniden başladı; C1 ve C01 bu yüzden Spark'ın çöküş / açılış yükünü
  taşıyor). Sonraki serilerde yığın duraklatılmaz.
- Nabız: tek temiz çift C02 (kapalı) 46,7 / C2 (açık) 45,5; fark gürültü
  düzeyinde, kesin değil.
- Docker grubu tam yığında 1,2–1,7 çekirdek; makinede boş çekirdek var,
  sınırın FPS'e etkisi beklenmez. Yol haritası gereği yine de ölçülür
  ve 18 için (ani tepeler) kalır.

**Seçilen düzeltme:** eşik istemcisi, kalp atışı ve kanıt yazıcısı tek
kalıcı `httpx.Client` kullanır (WS sunucusunun 60 sn'lik doğrulaması
değişmez, ihmal edilebilir). **S2 yeni sırası** (yığın açık, duraklatma
yok, nöbetçi = B): `B1 C1 L1 F1 F2 L2 C2 B2`; C = ana dizin kodu,
sınırsız; L = ana dizin kodu + `docker update --cpus`; F = worktree kodu
(tek küçültme + kalıcı istemci) + sınırlar.

### 7.1 S0 sonrası karar (2026-11-30)

S0 (`logs/decode16.jsonl`, yığın duraklatılmış, iki tur) `run_01` için:
yazılımla yalnız çözme 68,6 / 70,9 kare/sn; bugünkü tampon kopyasıyla
48,5 / 49,7 (6,2–6,7 çekirdek); tek küçültmeyle 67,2 / 66,4 (3,8–4,0
çekirdek); d3d11 ile 33,1–33,9 kare/sn (1,4–1,7 çekirdek). Donanım küçük
karede 3–7 kat yavaş; `run_01`'de 60 karenin hepsinde fark var (en büyük
16).

- **Düzeltme tek küçültmedir**, donanımla çözme değil: yakalama işinin
  pahalı kısmı `INTER_AREA` kopyasıydı (kare başına ~6 ms, +2,5 çekirdek).
- **`--hw-decode` varsayılan kapalı kalır**, `run_pilot_cameras`'a
  eklenmez: 4K'da kaynak hızının (30) ancak üstünde (29–34) ve kare
  yazılımla aynı değil. CPU'su dar bir makinede seçenek olarak durur.
- S4 buna göre: `önce` = ana dizin kodu; `sonra` = worktree kodu,
  yazılım; ek koşul `hw` = worktree kodu + `--hw-decode`. Sıra
  `önce sonra hw hw sonra önce`.

### 7.2 S3 sonrası karar — TensorRT benimsendi (2026-11-30)

Motor: TensorRT 10.16.1.11, FP16, girdi (1..6, 3, 544, 960), üretim
308 sn, 25,6 MB, bağlam VRAM'i +773 MiB. İki arka uçta gerçek girdi
tensörü (B, 3, 544, 960) doğrulandı. TensorRT'nin ONNX ayrıştırıcısı ASCII
olmayan yolu ("Masaüstü") açamıyor; `build_engine` ASCII geçici dizinde
üretip motoru geri taşıyor.

| koşu (yığın açık, `--bare`) | çıkarım ms/kare | FPS |
|---|---|---|
| `fall_01` PyTorch P1 / P2 | 15,8 / 14,2 | 46,3 / 51,8 |
| `fall_01` TensorRT T1 / T2 | 8,0 / 8,0 | 77,2 / 78,9 |
| 3 kamera PyTorch Q1 / Q2 | 11,7 / 11,5 | 48,2 / 49,4 |
| 3 kamera TensorRT U1 / U2 | 7,1 / 6,9 | 64,0 / 65,8 |

`tcn_eval --limit 15 --fps 0`: iki PyTorch koşusu birebir aynı; TensorRT'de
FALL değişmedi (holdout hibrit TP/FP/FN 10/0/4, kural 4/0/10, pilot 1/0/0),
tek fark holdout'ta bir fazla RUN yanlış pozitifi (5 → 6, iki modda);
holdout ham F1 hibrit 0,67 → 0,66, kural 0,37 → 0,36.

§4.5'in üç koşulu sağlandı (çıkarım −%40–49; FALL aynı, toplam F1 −0,01;
FPS +%33–56, tek kameralı nöbetçinin %12'lik kaymasının çok üstünde).
`run_pilot_cameras` motor dosyası varsa `--model models/yolo26s-pose.engine`
geçer.

## 8. Sınırlar

- Ölçümler gerçek zamanlı akıtılan dosya kliplerle; gerçek 4K IP kamera
  yok (RTSP yolunda aynı `CAP_FFMPEG` bayrağı geçerli, ölçülmedi).
- Panel kapalıyken (JPEG kodlanmıyor); açık panelin bedeli ayrı bir koşul
  olarak bu aşamada ölçülmez.
- Tek dizüstü: ısıl kısılma ve Windows arka plan işleri ölçümün parçası;
  nöbetçi ve makine durumu kaydı bunları ayırır, ortadan kaldırmaz.
