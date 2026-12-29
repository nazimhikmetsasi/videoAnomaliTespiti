# Proje Durumu

Bu dosya her aşama sonunda güncellenir. Yeni oturumda okuma sırası: bu
dosya → `docs/YOL_HARITASI.md` (kalan işin sırası ve kabul ölçütleri) →
başlanacak aşamanın plan dosyası. Aşama 0–12.6'nın ölçümleri ve bulguları
`docs/DURUM_ARSIV.md`'de, mimari `docs/PLAN.md`'de.

**Son güncelleme:** 2026-12-29

---

## Şu an neredeyiz

**Aşama 14B tamamlandı — çekim yerine açık veri** (2026-12-28). Kullanıcı
çekim yapamıyor; bekleyen ölçümler CAVIAR, BEHAVE, GMDCSA-24, ChokePoint
ve Surveillance Camera Fight ile yapıldı. İlk ölçümün (B0) bulduğu
sorunlar B1–B5'te düzeltildi ya da azaltıldı; yüz, Gemini ve panel B6–B8'de. Ayrıntı:
"Aşama 14B". **18 (24 saatlik koşu) ertelendi** (2026-12-29,
kullanıcı kararı).

**Aşama 17 tamamlandı** (2026-12-01; açık veriyle ölçüldü, 14B B5).
- **Hareketli kamera koruması:** referans görünüme kişi maskeli benzerlik.
  Kamera ev konumundan ayrılınca bölge kuralları askıya alınır. Yalnız
  "hareketli kamera" işaretli kameralarda açık.
- `zone_01`'de bölge adayları:
  - dışarıdayken 444 → 37; kalan 37'nin hepsi hareketin ilk 1,5 sn'sinde
    (koruma tepki süresi), sonrasında 0;
  - ev konumunda değişmedi (229 / 49).
- Sabit kameralarda koruma hiç tetiklenmedi.
- **Zemin kalibrasyonu:** panelden 4 nokta; ayak noktasından m/s hız,
  2,5 m/s üstü koşu. BEHAVE'de yanlış koşu olayını 19 → 9'a indirdi,
  kalan 9'u gerçek koşu (B5).

Ayrıntı: "Aşama 17".

**Aşama 15 tamamlandı** (2026-12-01; ChokePoint ile ölçüldü, 14B B6).
- Koruma modunda olaydaki herkes kayıtlı "bilinen" kişiyse bildirim
  bastırılır. Düşme ve koşarak bölge ihlali hariç; onlar her zaman
  bildirilir.
- "Kritik filtre" açıkken yalnız bu iki tip bildirilir.
- Yüz: OpenCV YuNet + SFace; yalnız gömme saklanır, fotoğraf saklanmaz,
  rıza zorunlu.
- Ölçüm:
  - Tipik gözetim açısında yüzler 9–17 px, yani tanıma yalnız yakın
    kamerada mümkün.
  - Yüz 30 px ve üstüyse aynı kişi 0,30'da %96–100, 0,40'ta %75–84
    tanınıyor.
  - FPS'e ölçülebilir etkisi yok.

Ayrıntı: "Aşama 15".

**Aşama 14.5 tamamlandı** (2026-11-30; açık veriyle ölçüldü, 14B B7).
Gemini, FALL / FIGHT / RUN olaylarını yüzleri bulanıklaştırılmış üç
karelik bir görselle doğruluyor. Bulanıklaştırma görü sürecinde
yapılıyor; dışarı bulanıksız kare çıkmıyor. Varsayılan kip `onem`:
"hayır" ve "belirsiz" kararında önem bir basamak düşer, olay iptal
edilmez.

Pilot ön ölçümünde:
- `run_01`'deki yanlış FALL'lar (koşucu; klibin 3,2 ve 8,9. sn'si) 5/5
  "hayır 0,95–0,99".
- Gerçek olaylar 7/7 "evet"; kaçırma 0.
- `zone_01`'in yanlış RUN'ı 2/2 "evet": model hızlı yürümeyi koşudan
  ayıramadı.

Doğrulama bildirime çağrı başına 1,1–2,4 sn ekliyor. **Gizlilik kararı
(2026-12-28): yüzler bulanık, ücretsiz katman.**
Ayrıntı: "Aşama 14.5".

**Aşama 16 tamamlandı** (2026-11-30). Tam yığında 3 kamera toplam FPS
42,5–46,8 → 65,4–65,5. 4K (`run_01`) gerçek zamanlı akışta `pace_lag`
49–87 sn → 0,07–0,11 sn; 4K'da tespit → alarm medyanı 7,0–7,2 sn.
Üç düzeltme yapıldı:
- TensorRT FP16 motoru: çıkarım −%40–49, FALL sonuçları aynı.
- 4K'da tek küçültme: pahalı `INTER_AREA` kopyası kalktı.
- Görü sürecindeki HTTP istemcileri kalıcı: çağrı başına 206 ms CPU
  harcatan SSL bağlamı artık bir kez kuruluyor.

Docker CPU tavanları eklendi, FPS'e etkisi gürültü içinde. Ayrıntı:
"Aşama 16".

Sıra değişti: 16 → 14.5 → 15 → 17, saha çekimi (14B) en sona alındı
(kullanıcı kararı; ayrıntı "Bir sonraki adım").

**Aşama 14A tamamlandı** (2026-11-26): çekim protokolü, kayıt aracı
(`scripts/record_session.py`) ve saha değerlendirme aracı
(`eval/field_eval.py`). **Sıradaki adım kullanıcının:** çekim oturumu
(sahne listesi `docs/ASAMA14_PLAN.md` §1.2). Ayrıntı: "Aşama 14A".

**Aşama 13 tamamlandı; son adım 13.7** (2026-11-26): giriş deneme sınırı,
WS jeton iptali (≤ 60 sn), olayların CSV dışa aktarımı; eski
`test_asama8_6` hatası kapandı. Tam paket hatasız. Sıradaki 14 (saha
kayıtları kullanıcıda). Ayrıntı: "Aşama 13.7".

**Aşama 13.6 tamamlandı** (2026-11-26). Kırmızı alarmda ses, alarm
penceresinden tek tıkla onay, kalkamadı alarmı panelde, sistem sağlığında
"aday var, olay yok" göstergesi; tarayıcıda uçtan uca doğrulandı.
Ayrıntı: "Aşama 13.6".

**Aşama 13.5 tamamlandı** (2026-11-26). Ters yön ve bölgede koşma
kuralları; panelde yön bölgesi; panelde çizilen bölgeler artık görüye
ulaşıyor (önceden hiç ulaşmıyordu). Ayrıntı: "Aşama 13.5".

**Aşama 13.4 tamamlandı** (2026-11-26). Düşen kişi izleniyor; olaya
"kalkamadı / kalktı / belirsiz" sonucu ekleniyor, Telegram'a ikinci mesaj
gidiyor. Duman testi bir tasarım hatası çıkardı (model adayı inişten önce
geliyordu), düzeltildi; uçtan uca canlı koşu ve sıra yarışı geçti.
Ayrıntı: "Aşama 13.4 — kod" ve "Aşama 13.4 — doğrulama".

**Aşama 13.3 tamamlandı.** (2026-11-24)

Hibrit holdout ham F1:
- 10 FPS: 0,17–0,24 → 0,59–0,62
- 5 FPS: 0 → 0,47–0,54
- özgün hız: 0,67 → 0,67

Özgün hızda süzgeçli F1 0,57 → 0,48. Düşüşün tamamı FIGHT'tan: holdout
FIGHT klipleri (1,2–2,9 sn) yeni 1,96 sn'lik pencereye sığmıyor.
Kullanıcı bunu kabul etti.

Ayrıntı: "Aşama 13.3 — B2" ve "Aşama 13.3 sonucu".

Plan: `docs/ASAMA13_3_PLAN.md`.

- **B0** (değişiklikten önce) sorunun büyüklüğünü ölçtü. Holdout'ta
  hibritin F1'i özgün hızda 0,67, 10 FPS'te ~0,2, 5 FPS'te 0. 5 FPS'te
  59 klibin hiçbirinde aday yok.
- **13.3b:** kural, öznitelik ve izleyici sabitleri saniyeye çevrildi.
- **B1:** kural modunda holdout F1 10 FPS'te 0,20 → 0,34 (özgün hızda
  0,37), 5 FPS'te 0 → 0,16.
- **13.3c:** TCN girdisi 25 Hz zaman ızgarasına alındı (1,96 sn). Model
  kare düşürme artırımıyla yeniden eğitildi.
- **B2:** sonuçlar yukarıda.

Ayrıntı aşağıda: "Aşama 13.3 — B0", "Aşama 13.3b", "Aşama 13.3 — B1",
"Aşama 13.3c", "Aşama 13.3 — B2", "Aşama 13.3 sonucu".

**Aşama 13.2 tamamlandı.** (2026-11-23)

Sekiz hızlı düzeltme canlı yığında doğrulandı (ayrıntı aşağıda "Aşama 13.2
sonucu"): XSS (9 yer), veritabanı ve Kafka portları yalnız geri dönüşe,
Gemini anahtarı başlıkta, sağlık sorgusu dizine uygun, JPEG kapısı kamera
başına, kanıt sayfalama, göreli kamera kaynağı, satır sonundan bağımsız
önbellek etiketi. Yolda: yalnız `127.0.0.1`'e bağlanan portlar Windows'ta
her yeni bağlantıya 2–3 sn ekliyordu (`localhost` önce `::1`'e çözülüyor);
portlar `[::1]`'e de bağlandı.

**Aşama 13.1 tamamlandı.** (2026-11-23)

Spark akışının iki sessiz olay kaybı giderildi ve canlı deneylerle
doğrulandı (ayrıntı aşağıda "Aşama 13.1 sonucu"):

- **A1 — sessiz sahnede tek düşme:** önce 45 sn olay yok; şimdi 7,5–7,9 sn
- **A2 — çoklu kamerada kayıp:** önce `fall_01` adaylarının %80'i,
  `run_01`'inkilerin %75'i geç sayılıp atılıyordu; şimdi 0
- **Alarm gecikmesi:** 13,99 → **7,58 sn** (medyan, 11/11 düşme)
- Yolda bulunan üçüncü kök neden: Spark'ın varsayılan 200 shuffle bölümü
  her yığını 4–5 sn yapıyordu; 2 bölümle < 1 sn

`docs/TEZ.md` §3.7 yeni sayılarla yazıldı. §3.5'in (8 saatlik koşu) olay
sayıları hâlâ geçersiz; düzeltilmiş sayılar 24 saatlik koşudan (18) gelecek.

**Açık kritik bulgu — canlı kamerada doğruluk kare hızına bağlı (13.3).**
Kural pencereleri (`fall.py`, `run.py`, `zone.py`, `loiter.py`,
`features.py`), TCN girdisi (50 kare) ve izleyici tamponu (`track_buffer`,
Ultralytics 8.4'te FPS'e göre ölçeklenmiyor) kare sayısıyla tanımlı.
Çevrimdışı değerlendirme her kareyi işler (25–30 FPS, 50 kare = 2 sn); tam
yığında canlı kamera ~10 FPS'te çalışır ve aynı pencere ~5 sn'ye uzar.
**Koddan çıkarım**; büyüklüğü 13.3'ün ilk adımında alt örneklenmiş
değerlendirmeyle ölçülecek.

**Çalışma ortamı notları:**

- Proje dizini: `C:\Users\pc\OneDrive\Masaüstü\projeler\videoAnomaliTespiti`
- Terminal bazen cmd.exe, bazen Windows PowerShell 5.1: komutlar
  zincirlenmeden (`;`, `&&` yok), her biri ayrı satırda çalıştırılır.
- Ölçümden önce GPU'yu kullanan oyun / tarayıcı kapatılır: 13.1'de açık
  kalan bir oyun görü FPS'ini üçte bire düşürdü ve bir FPS karşılaştırmasını
  geçersiz kıldı.
- `api/` değiştiğinde API imajı yeniden derlenir
  (`docker compose up -d --build api`); konteyner kodu imajın içindedir,
  `stream/` ise bağlanmış klasördür, yeniden başlatmak yeter.

## Aşama durumu

| # | Aşama | Durum |
|---|---|---|
| — | Plan ve mimari (`docs/PLAN.md`) | Tamamlandı |
| 0 | Ortam hazırlığı | Tamamlandı |
| 1 | Altyapı (Docker, veritabanı şeması) | Tamamlandı |
| 2 | Kaynak ve görü çekirdeği | Tamamlandı |
| 2.1 | YOLOv8 → YOLO26 geçişi | Tamamlandı |
| 3 | Öznitelik ve kural motoru | Tamamlandı |
| 4 | Kafka ve Spark | Tamamlandı |
| 5 | Veri katmanı ve API | Tamamlandı |
| 6 | Canlı görüntü (WebSocket) | Tamamlandı |
| 7 | LLM ve Telegram | Tamamlandı |
| 8 | Panel (kullanıcı şablonu) | Tamamlandı (8.1–8.6) |
| 9 | TCN modeli ve yeni sınıflar | Tamamlandı (9.1–9.5) |
| 10 | Ölçek ve tez çıktıları | **tamam** — 10.5 dahil: 8.0 saat, 4 kamera, kesintisiz |
| 11 | ReID ölçümü ve FIGHT kök nedeni | Tamamlandı — ReID ölçüldü (F1 0.15), hatta bağlanmadı; FIGHT duyarlılığı 0.07 → 0.80 |
| 12 | İşletim sağlamlaştırma | Tamamlandı (12.1–12.6) |
| 13 | Bütünsel inceleme ve düzeltmeler | Tamamlandı (13.0–13.7) |
| 14 | Saha kayıtları + TCN ince ayarı | 14A tamam (protokol, kayıt ve değerlendirme araçları); 14B açık veriyle tamam (çekim kalktı) |
| 16 | Hız: CPU rekabeti, TensorRT FP16, 4K çözme | Tamamlandı — tam yığın 3 kamera 42,5–46,8 → 65,4–65,5 FPS; 4K `pace_lag` 0,07–0,11 sn |
| 14.5 | Gemini ile olay doğrulaması | Tamamlandı — açık veride 123 olayla ölçüldü (14B B7); kip `onem` kalıyor |
| 15 | Yüz tanıma, bilinen kişi, kritik filtre | Tamamlandı — ChokePoint ile ölçüldü (14B B6); eşikler değişmedi, ReID hatta bağlanmıyor |
| 17 | Hareketli kamera koruması, zemin kalibrasyonu | Tamamlandı — koruma hatası düzeltildi, BEHAVE'de ölçüldü (14B B5) |
| 14B | Bekleyen ölçümler, açık veriyle | Tamamlandı (B0–B8) |
| 18, 19 | 24 sa koşu, tez | Sırada |

---

## Aşama 0–12.6 sonuçları

Ölçümler, kök nedenler ve plandan sapmalar: `docs/DURUM_ARSIV.md`.

---

## Aşama 13 — Bütünsel inceleme (2026-11-10)

Proje baştan, koddan okundu (`api/`, `vision/`, `stream/`, `models/`,
`frontend/js/`, `infra/`, `docker-compose.yml`). Bulgular, kanıt düzeyleri
(ölçüldü / koddan / hipotez) ve düzeltme tasarımı `docs/ASAMA13_PLAN.md`'de;
burada yalnızca kayıt.

### Ölçülenler

| bulgu | ölçüm |
|---|---|
| A1 — sessiz sahnede tek düşme | 3 FALL adayı, sonra sessizlik: **45 sn olay yok**; ilgisiz tek aday basılınca 5,3 sn ve 6,7 sn sonra geldi (iki bağımsız koşu) |
| A2 — çoklu kamerada kayıp, gerçek veri | 8 saatlik koşuda `fall_01` ve `run_01` ilk ~20 dk'dan sonra **7 saat sıfır olay**; `zone_01` saatte ~60 |
| A2 — kontrollü deney | 3 dosya kamerası, 4 dk: zone_01 (25 FPS) ortak saati sürükledi; fall_01 adaylarının %80'i, run_01'inkilerin %75'i su işaretinin altında (anlık yaklaşım, üst sınır) |
| C1 — sağlık sorgusu | 1 haftalık sentetik veride (483.840 belge) **445 ms → 1 ms**; dizinle eşleşen sıralama `DISTINCT_SCAN`'e geçiyor |

### Neden şimdiye kadar görülmedi

Bütün ölçümler döngüdeki kliplerle yapıldı: sürekli aday geldi, su işareti
hep ilerledi (A1 gizlendi). `scripts/soak_test.py` yalnız **toplam** olay
sayısını izliyordu; toplam, tek kamera sayesinde düzgün arttı (A2
gizlendi). 12.4'teki 13,99 sn gecikmesi de büyük olasılıkla A1'in ürünü:
her düşme, su işaretini ilerletecek bir sonraki klip döngüsünü bekledi
(7,9 sn döngü + 5 sn taban ≈ 14 sn) — hipotez. **13.1'de ölçüldü: kısmen
doğru.** Gecikmenin bir kaynağı A1'di, öteki Spark'ın 200 shuffle bölümü;
ikisi giderilince 7,58 sn.

### Deney betikleri depoda

`eval/stream_probe.py` — `tek-dusme` ve `saat-kaymasi`. Çıkış kodu hatayı
kodlar; bugün `tek-dusme` 1 döner, 13.1'den sonra 0 dönmeli. Veritabanına
dokunmazlar.

---

## Aşama 13.0 sonucu — belge düzeni (2026-11-23)

- Aşama 0–12.6 sonuçları `docs/DURUM_ARSIV.md`'ye **aynen** taşındı
  (2980 satır, satır satır denetlendi); bu dosya birkaç yüz satıra indi
- Kalan iş `docs/YOL_HARITASI.md`'de sıralandı: 13.0–19, her aşamanın
  kabul ölçütü ve commit mesajıyla. Yeni aşamalar: **13.3 zaman tabanlı
  pencereleme** ve **14.5 olay doğrulaması**; yüz tanıma (Faz 2) artık
  kapsamda (15)
- Açık sorular ayıklandı, her birine kapatılacağı aşama yazıldı
- Plan belgelerinin ve iki kod yorumunun dili sadeleştirildi

---

## Aşama 13.1 sonucu — akış doğruluğu (2026-11-23)

Uygulama sözleşmesi `docs/ASAMA13_1_PLAN.md`. Yazılan:

- ortak duvar saati: `Candidate.event_time`; `CameraPipeline.consume()`
  kare başına bir kez `time.time()` atar. Süre ölçütü yine sahne zamanı `ts`
- kamera başına saniyede bir `_TICK` nabzı (`--tick-sec`, 0 = kapalı)
- Spark: iç tipler toplama sütunu `internal` ile çıkıştan elenir; gelecek
  tarihli ret (`SPARK_FUTURE_SEC` 30); tetik 1 sn; shuffle bölümü 2;
  `AGG_VERSION` 4
- değerlendirme yalıtımı: `spark-eval` servisi (`--profile eval`),
  `eval-candidates` / `eval-events` konuları
- kamera başına aday sayacı sağlık belgesinde; `soak_test.py` kamera
  başına aday / olay artışı ve "aday üretiyor, olay üretmiyor" uyarısı
- `eval/stream_probe.py gelecek` deneyi

Testler: 252 geçti, 7 atlandı.

### Ölçümler (ana dizin, Docker yığını, 2026-11-23)

| deney | önce | sonra |
|---|---|---|
| A1 — sessiz sahnede tek düşme (`stream_probe tek-dusme`) | nabız kapalı: 45 sn olay yok, ilgisiz aday gelince 7,7 sn sonra (çıkış 1) | nabız açık: **7,5 / 7,7 / 7,9 sn** (çıkış 0) |
| gelecek tarihli ret (`stream_probe gelecek`, +3600 sn) | — | ret çalışıyor; ardından düşme 7,8 sn'de (çıkış 0) |
| A2 — 3 dosya kamerası, 280 sn (`saat-kaymasi`) | `fall_01` adaylarının %80'i, `run_01`'inkilerin %75'i geç | geç aday **0**; Spark olayı fall_01 10, run_01 13, zone_01 8 |
| tespit → alarm (`latency_watch`, `fall_01` gerçek zamanlı) | 13,99 sn (12.4, n=4) | **7,58 sn** medyan, 7,23–8,09 (n=11, 11 düşmenin 11'i) |
| değerlendirme yalıtımı (`spark-eval` + `spark_eval --from-cache`) | canlı su işaretini ~1,4 sa ileri itiyordu | Aşama 4 tablosu birebir (F1 0,50 → 0,60); hemen ardından canlı `tek-dusme` 9,1 sn (çıkış 0) |
| 30 dk kısa koşu, 3 kamera (`soak_test`) | 8 sa koşuda iki kamera 7 sa sıfır olay | kamera başına olay artışı fall_01 72, run_01 74, zone_01 35; uyarı yok; toplam FPS 29,3 sabit, düşen kare 0 |
| kap ↔ Spark konteyneri saat kayması | — | 0,32 sn |

### Yolda bulunan üçüncü kök neden: 200 shuffle bölümü

İlk A1 koşusu düzeltmeyle geçti ama olay **15,2 sn**'de geldi, beklenen
5–7 değil. Spark kayıtları: her mikro-yığın 4–5 sn sürüyor ve tetik
aralığını (1 sn) aşıyordu; Spark sürekli **~%294 CPU** yakıyordu. Sebep
Spark'ın varsayılan `spark.sql.shuffle.partitions = 200`'ü: durumlu
toplama, `local[2]`'de her yığında 200 görev koşuyordu. Nabız Spark'a her
saniye veri getirdiği için bu maliyet artık sürekliydi.

Ayrı bir test konteyneriyle (`--conf spark.sql.shuffle.partitions=2`,
ayrı checkpoint) ölçüldü: yığın < 1 sn, CPU **~%68**, A1 olayı 15,2 →
**7,5–7,9 sn**. Ayar `stream/spark_job.py`'ye kondu; bölüm sayısı
checkpoint'e yazıldığı için `AGG_VERSION` 4. 12.4'te "ayrıştırılmadı"
denen ~9 sn'lik Spark payı buydu.

### Nabzın maliyeti

| durum | Spark CPU |
|---|---|
| boşta (kamera yok) | ~%0,5 |
| yalnız nabız (aday üretmeyen tek kamera) | ~%33–42 |
| 3 dosya kamerası, adaylarla | ~%45–77 (nabız açık / kapalı ayırt edilmedi) |

Görü FPS'ine etkisi **ölçülemedi**: aynı ayarla ardışık koşularda toplam
FPS 36,3 → 24,9 → 11,8 → 11,3 → 11,2'ye kaydı. Sebep sonradan bulundu:
ölçüm sırasında GPU'da bir oyun açıktı (GPU %51, 87 °C, 3,3 GB). Oyun
kapatılınca 3 kamera 30 dakika boyunca 29,3 FPS'te sabit kaldı. Nabzın
FPS etkisi temiz koşullarda 16'da yeniden ölçülecek.

### Yolda bulunan diğer arızalar

1. **Veritabanındaki kamera kaynakları eski dizini gösteriyordu.**
   `scripts/seed_pilot.py` mutlak yol yazıyor; proje 2026-11'de
   `projeler\` altına taşınınca 6 dosya kamerası açılamadı ("kaynak
   açılamadı"). Yerel veritabanında yollar yeni dizine çevrildi (6 satır);
   kalıcı çözüm 13.2'de (göreli yol).
2. **API konteyneri eski koddu.** `api/` imaja gömülü (`build: ./api`);
   yeni `candidates` alanı imaj yeniden derlenene kadar dönmedi. Derleme
   ilk denemede Docker Hub TLS zaman aşımına düştü, ikincide geçti.
3. Docker Desktop ölçüm sırasında bir kez kapandı;
   `docker desktop start` ile açıldı, yığın kendiliğinden kalktı.

### Sınırlar

- Ölçümler gerçek zamanlı akıtılan dosya kliplerle; kameranın önünde
  gerçek bir olayla gecikme hâlâ ölçülmedi (14).
- Bir süreç kapanırken attığı `_EOS` su işaretini ~13 sn ileri iter; aynı
  anda çalışan **başka** bir görü sürecinin adayları o süre geç sayılır.
  Tek süreçli dağıtımda geçerli değil.
- `Zone.active_at` dosya kaynağında hâlâ sahne saniyesiyle çağrılıyor
  (ASAMA13_PLAN D1) — 13.3'te.

---

## Aşama 13.2 sonucu — hızlı düzeltmeler (2026-11-23)

Sözleşme `docs/ASAMA13_2_PLAN.md`. Testler: 261 geçti, 7 atlandı; tam
paket iki kez koşunca `frontend/` farkı birebir aynı (testler artık izlenen
dosyaları değiştirmiyor).

| madde | yapılan | canlı doğrulama |
|---|---|---|
| B1 XSS | `olaylar.js`'teki kamera adı/konum açığı + taramada bulunan, sunucu hata mesajını kaçışlamadan basan 8 yer `_escXml`'den geçiyor; kalan `innerHTML`'ler sabit metin veya zaten kaçışlı | statik testler |
| B2 portlar | Postgres / Mongo / Kafka yalnız `127.0.0.1` ve `[::1]` | yerel ağ adresinden (192.168.1.104) 5433 / 27018 / 9092 **kapalı**, `localhost`'tan açık; API 8000 ağa açık kaldı |
| B4 Gemini | anahtar URL'den `x-goog-api-key` başlığına; hata çıktılarına sızmadığı testli | tüketici konteynerinde gerçek çağrı `mod=llm`, 0,76 sn |
| C1 sağlık sorgusu | sıralama `{camera_id: 1, ts: -1}` | gerçek veride (1108 belge) plan `IXSCAN` → `DISTINCT_SCAN`, 3 → 2 ms, sonuç aynı; uç kalıcı bağlantıda 6 ms |
| C2 JPEG kapısı | istemci sayacı `(tür, kamera)` başına, `StreamServer.clients()` | birim testi (gerçek sunucu, iki kamera) |
| C3 kanıt | `limit` (50, tavan 500) / `offset` | `limit=3` → 3 satır, `limit=9999` → 500 |
| kamera kaynağı | seed göreli yazar (`data/pilot/<ad>.mp4`), var olanı günceller | 6 satır güncellendi; başlatıcı kamerayı göreli yolla açtı |
| önbellek etiketi | özet CRLF → LF normalleştirilerek | iki tam koşu sonrası `frontend/` değişmedi |

### Yolda bulunan: yalnız `127.0.0.1` bağlaması 2–3 sn gecikme ekledi

Portlar yalnız `127.0.0.1`'e bağlanınca ana makinedeki her istemci önce
`::1`'i denedi — Windows `localhost`'u önce IPv6'ya çözer, kapalı porta
bağlanma denemesi de hemen reddedilmez:

| bağlantı | yalnız `127.0.0.1` | `127.0.0.1` + `[::1]` |
|---|---|---|
| Kafka gidiş-dönüş (`check_kafka.py`) | 2906 ms, her istemcide `Connect to ipv6#[::1]:9092 failed` | **734 ms**, hata yok |
| Postgres | `::1` için 3 sn zaman aşımı, sonra IPv4 | doğrudan |

Atılacak bir konteynerle Docker Desktop'ın `[::1]` bağlamasını desteklediği
önce sınandı (`localhost` 8 ms). Üç port iki adrese de bağlandı; yerel ağ
adresinden yine kapalı.

### Ölçülen ama sorun olmayan

- Sağlık ucu yeni bir HTTP bağlantısıyla ~270 ms, kalıcı bağlantıyla 6 ms;
  `/health` da aynı. Maliyet istemcinin her istekte bağlantı (ve TLS
  bağlamı) kurmasında, uçta değil. Panel bağlantıyı açık tutar.
- Seed betiği modül olarak ve `.env` değişkenleriyle koşar (aşağıda
  "Sistemi açmak").

---

## Aşama 13.3a sonucu — kare hızı tarama aracı (2026-11-23)

Sözleşme `docs/ASAMA13_3_PLAN.md` §2. Hat koduna dokunulmadı; B0 bugünkü
davranışı ölçecek.

- `models/tcn.py`: `FrameDropper` (düzenli / düzensiz kare düşürme, tohumlu).
  13.3c'de eğitim artırımı da bunu kullanacak.
- `eval/tcn_eval.py`:
  - `--fps`, `--drop`, `--seeds`, `--out`, `--compare` bayrakları
  - Spark süzgecinden geçmiş ikinci puan (`session_filter`,
    `stream.filters.session_passes` ile)
  - pilot kümede `eval_end_sec` artık uygulanıyor (önce atlanıyordu)
  - etiketsiz pilot klipler (`police_run`) ham aday sayısıyla raporlanıyor
- `eval/pilot_eval.py`: ortak `load_annotation`.
- Testler: **274 geçti, 7 atlandı** (13 yeni); paket sonrası `git status`
  temiz.

**Duman koşusu** (gerçek GPU; `fall_01` + `police_run`, sınıf başına 1
holdout klibi; kural ve hibrit; özgün ve 5 FPS):

- Araç beklendiği gibi çalışıyor. Etkin FPS 5,0 / 5,1 / 5,2.
  Tutulan kareler: `fall_01` 236 → 40, `police_run` 300 → 100.
- **İlk gözlem (6 klip, ölçüm değil):** 5 FPS'te iki modda da **hiç aday
  yok**. Özgün hızda `fall_01` FALL'ı, holdout RUN ve FIGHT'ı buluyordu.
- `fall_01`'de neden kare kare görüldü. İz 5 FPS'te de var, takip
  çalışıyor:
  - eğim 5,61 sn'de 45,3°
  - iz 5,81 sn'de kayboluyor (özgün hızda da düşüşün hemen ardından
    kayboluyor)
  - dikey hız 5 kare geriye bakılarak hesaplanıyor; 5 FPS'te bu 1 sn
    demek ve düşüş −0,06'ya yayılıyor. Özgün hızda son görülen karede
    1,68 (eşik 1,20).

  `VELOCITY_SEC` dönüşümü (13.3b) tam bunu hedefliyor.
- Hibrit, 5 FPS'te holdout'ta modelden aday almadı. Holdout klipleri
  1,5–13,6 sn; 50 karelik pencere 5 FPS'te 10 sn sürüyor ve dolmuyor.

## Aşama 13.3 — B0: kare hızına karşı doğruluk, değişiklikten önce (2026-11-23)

Komut (ana dizinde, `0bfab27`, ~1 sa):

    venv/Scripts/python.exe -m eval.tcn_eval --modes rule,hybrid --limit 15 --fps 0,10,5 --drop regular,jitter --seeds 0,1,2 --out logs/fps_b0.json

Ham sonuçlar `logs/fps_b0.json` ve `logs/fps_b0.log` dosyalarında (git dışı).
Küme: 6 pilot klip (5'i etiketli, 4 olay) ve 59 holdout klip (44 olaylı +
15 NORMAL). Düzensiz kare kaybı üç tohumla koşuldu; aşağıda ortalama
[min–maks] verildi.

**Araç doğrulaması.** Özgün hız satırları önceki ölçümleri birebir verdi:
- holdout kural: F1 0,41 (TP 13 / FP 6 / FN 31, Aşama 9.5 ile aynı)
- holdout hibrit: F1 0,67 (Aşama 11 ile aynı)

Seyreltme olmadığında araç hattı değiştirmiyor.

**F1, ham adaylar:**

| mod | küme | özgün (24–27) | 10 düzenli | 10 düzensiz | 5 düzenli | 5 düzensiz |
|---|---|---|---|---|---|---|
| kural | holdout | **0,41** | 0,20 | 0,16 [0,12–0,24] | **0,00** | 0,00 |
| hibrit | holdout | **0,67** | 0,24 | 0,17 [0,12–0,24] | **0,00** | 0,00 |
| kural | pilot | 0,50 | 0,33 | 0,36 [0,33–0,40] | 0,40 | 0,40 |
| hibrit | pilot | 0,32 | 0,27 | 0,27 [0,25–0,31] | 0,18 | 0,26 [0,20–0,33] |

**F1, Spark süzgecinden sonra** (`min_hits = 2`, tipe göre `min_sec`):

| mod | küme | özgün | 10 düzenli | 10 düzensiz | 5 düzenli | 5 düzensiz |
|---|---|---|---|---|---|---|
| kural | holdout | 0,32 | 0,13 | 0,10 [0,09–0,13] | 0,00 | 0,00 |
| hibrit | holdout | 0,57 | 0,17 | 0,10 [0,09–0,13] | 0,00 | 0,00 |

**Ham sayılar:**

- Holdout'ta aday üreten klip sayısı (59 klip içinde):

  | mod | özgün | 10 FPS | 5 FPS |
  |---|---|---|---|
  | kural | 19 | 6 | **0** |
  | hibrit | 34 | 7 | **0** |

- Holdout'ta hibritin bulduğu olaylar (TP):

  | | özgün | 10 FPS | 5 FPS |
  |---|---|---|---|
  | FALL | 9 | 3 | 0 |
  | RUN | 7 | 3 | 0 |
  | FIGHT | 12 | 0 | 0 |

  FIGHT 10 FPS'te tamamen kayboluyor.
- **Pilot F1 yanıltıcı.** Küme 4 olaydan oluşuyor: FALL 1, RUN 2, ZONE 1.
  10 ve 5 FPS'te yalnız ZONE bulunuyor; FALL ve RUN kaçıyor. Kuralın
  duyarlılığı 0,75 → 0,25. F1 5 FPS'te 0,40'a "çıkıyor", çünkü
  RUN adayları (385 → 0) ve onlarla birlikte sahte RUN'lar da yok oluyor.
- Hibrit, pilotta 5 FPS'te **6 sahte FALL** üretiyor. Uzun kliplerde 50
  karelik pencere 10 sn'de doluyor ve model 10 sn'lik hareketi 2 sn'lik
  gibi okuyor.

**Açık soruların karşılığı:**

- `zone_01`'in sahte RUN'ı 10 FPS'te kayboluyor, ama gerçek RUN da
  kayboluyor. Bu bir düzeltme değil, kör nokta.
- `police_run` hiçbir hızda aday üretmiyor, özgün 15 FPS'te de. Sorun
  düşük kare hızı değil; derinlik yönündeki hız (17) olarak kalıyor.

**Yan bulgu: Spark süzgeci özgün hızda bile holdout duyarlılığını
düşürüyor.**
- hibrit duyarlılık 0,64 → 0,45; FIGHT TP 12 → 6
- Holdout klipleri kısa (FIGHT ortanca 2,8 sn). Oturum `min_hits` /
  `min_sec`'i doldurmadan klip bitiyor.
- Canlıda olay sürdükçe aday akmaya devam eder; bu kısmen kısa kliplerin
  yarattığı yapay bir durum. Kayıt olarak burada.

**Mekanizma** (koddan ve `fall_01` kare dökümünden). Kare sayısıyla
tanımlı bakışlar 5 FPS'te 5 kat uzuyor:
- hız 1 sn'ye yayılıyor (düşüş tepesi 1,68 → −0,06)
- adım ritmi 10 sn'lik pencere istiyor (holdout RUN klipleri ortanca
  4,5 sn)
- uzuv hızı 0,6 sn'ye yayılıyor
- TCN 10 sn'lik pencere istiyor

**Sonuç.** Sorun ölçüldü ve büyük:
- 10 FPS'te holdout F1: hibrit 0,67 → ~0,2
- 5 FPS'te her iki mod da 0

Canlı yığın ~10 FPS'te çalıştığı için bugünkü canlı doğruluk çevrimdışı
tablolardan belirgin biçimde düşük olmalı (çıkarım; canlıda ölçülmedi).

## Aşama 13.3b — kural, öznitelik ve izleyici sabitleri saniyeye (2026-11-23)

Sözleşme `docs/ASAMA13_3_PLAN.md` §1 ve §4. Hiçbir eşik değişmedi. Her
sabit bugünkü 25 FPS karşılığından türetildi (dönüşüm tablosu plan §1'de).

- `features.py`:
  - `TrackWindow` zamanla budanıyor (`RETAIN_SEC = 2.0`; bellek tavanı
    250 kare)
  - iki yeni erişim: `since(sn)` ve `covering(sn)`
  - hız (`VELOCITY_SEC = 0.2`) ve uzuv hızı (`LIMB_SEC = 0.12`) saniyeyle
    geri bakıyor
  - iz yaşı `STALE_SEC = 3.6` ile; bu sabit tek kaynak, düzleyici ve
    loiter buradan alıyor
- Kurallar:
  - FALL `HOLD_SEC 0.08`, `VY_SEC 0.56`
  - RUN `SPEED_SEC 0.36` + %60 isabet; `GAIT_SEC 1.96`
  - ZONE `HOLD_SEC 0.08`, `SCORE_SEC 0.16`
  - FIGHT: dizinin başladığı `ts` tutuluyor (`HOLD_SEC 0.08`)
  - LOITER `ts` tabanlı
- **D1 kapandı:** `RuleEngine(clock=time.time)`. `restricted_hours`
  bölgeleri artık kare zamanına değil duvar saatine bakıyor; dosya
  kaynağında 1970'e çözülmüyor.
- `arbiter.py`: model `idx % 5` yerine zamana göre (`MODEL_EVERY_SEC 0.2`)
  koşuyor. Eski koşulda canlıda kare atlanınca `idx` evresi 5'in katını hiç
  tutturmayabiliyordu.
- `tracker.py`:
  - `update(result, image, ts)`; `ts` zorunlu
  - Ultralytics 8.4.127 kayıp iz tamponunu kare sayısıyla tutuyor
    (`max_frames_lost`). Tampon artık ölçülen kare aralığından
    `TRACK_BUFFER_SEC = 2.4`'e göre her karede yeniden hesaplanıyor: 25 FPS'te
    60, 10'da 24, 5'te 12 kare.
- `tracker.update`'i çağıran altı değerlendirme betiği ve `camera.py`
  güncellendi. `extract_sequences.split_runs` boşluğu saniyeyle ölçüyor.
- Testler:
  - **306 geçti, 7 atlandı**; 32'si yeni (`tests/test_asama13_3_zaman.py`)
  - boşluksuz 25 FPS'te eski davranışla eşdeğerlik
  - aynı fiziksel hareketin 25, 10 ve 5 FPS'te tetiklemesi (RUN, FALL,
    ZONE, FIGHT)
  - iz yaşı, model sıklığı, izleyici tamponu, D1
- Var olan testlerden yalnız `test_fight_rule` değişti. Test aynı kareyi
  (`ts = 0`) üç kez veriyordu; eski kare sayacıyla çalışıyordu. Artık
  `ts` 0,04 sn ilerliyor; beklenen sonuç aynı.
- Duman koşusu (`fall_01` + `police_run`, sınıf başına 1 holdout klibi,
  kural, özgün ve 5 FPS):
  - `police_run` özgün hızda (15 FPS) artık **7 RUN adayı** üretiyor;
    B0'da hiç üretmiyordu. Hız eskiden 5 kare = 0,33 sn geriye
    bakıyordu, şimdi 0,2 sn.
  - `fall_01` 5 FPS'te yine bulunmuyor. İz düşüşten hemen sonra
    kayboluyor: 5 FPS'te son iki karede eğim 41,3° ve 45,3°, eşik 45°.
  - B1 kümenin tamamında ölçecek.

## Aşama 13.3 — B1: kurallar saniyeye çevrildikten sonra (2026-11-23)

Komut (ana dizinde, `210dc0f`):

    venv/Scripts/python.exe -m eval.tcn_eval --modes rule --limit 15 --fps 0,10,5 --drop regular,jitter --seeds 0,1,2 --out logs/fps_b1.json

Ham sonuçlar `logs/fps_b1.json` ve `logs/fps_b1.log` dosyalarında. Küme
B0 ile aynı: holdout klip listesi birebir aynı, `--compare` uyarı
vermedi.

**Kural modu, holdout, F1 (ham) — B0 → B1:**

| | özgün | 10 düzenli | 10 düzensiz | 5 düzenli | 5 düzensiz |
|---|---|---|---|---|---|
| F1 | 0,41 → 0,37 | 0,20 → **0,34** | 0,16 → **0,32** [0,31–0,34] | 0,00 → **0,16** | 0,00 → **0,13** [0,12–0,15] |
| duyarlılık | 0,30 → 0,25 | 0,11 → 0,23 | 0,09 → 0,21 | 0,00 → 0,09 | 0,00 → 0,08 |
| süzgeçli F1 | 0,32 → 0,32 | 0,13 → 0,35 | 0,10 → 0,27 | 0,00 → 0,12 | 0,00 → 0,08 |

- 10 FPS'te kural, özgün hızdaki F1'ine neredeyse geri döndü (0,37'ye
  karşı 0,34).
  - RUN TP 3 → 7; özgün hızda da 7.
  - Aday üreten holdout klibi 6 → 14; özgün hızda 16.
- 5 FPS'te 0'dan çıktı; aday üreten klip 0 → 7. Hâlâ özgün hızın çok
  altında.
- FALL 10 FPS'te 3/14 (özgün 4/14). Pilot `fall_01` 10 ve 5 FPS'te hâlâ
  bulunmuyor: iz düşüşten hemen sonra kayboluyor. Hibritte FALL'ın
  çoğunu model buluyordu (özgün 9/14); 13.3c'de görülecek.
- FIGHT kural modunda her hızda 0. Kural tabanlı FIGHT zaten zayıftı
  (Aşama 11); asıl yükü model taşıyor.
- Pilot: RUN 10 ve 5 FPS'te yeniden bulunuyor; duyarlılık
  0,25 → 0,50.

**Özgün hızdaki fark (0,41 → 0,37) aday düzeyinde açıklandı.** Değişen 18
klip var.

- **25 FPS'lik kliplerde dönüşüm doğrulandı.** `zone_01` ve
  `casia_angleview_p01_faint_a1` eski (`55a0537`) ve yeni kodla aynı
  algılayıcıyla kare kare koşuldu.
  - İzler birebir aynı.
  - Farklı çıkan 21 adayın **21'i de** izde son ~2 sn içinde boşluk olan
    karelerde: eski pencere gözlenen kareyi, yeni pencere süreyi sayıyor
    (plan §1).
  - Boşluksuz pencerede tek fark yok.
- **Kaybedilen 2 TP ikisi de 30 FPS'lik klipte:**
  - `urfd_fall-25-cam0`: tek FALL adayı vardı
  - `bitint_kick_0016`: tek FIGHT adayı vardı

  30 FPS'te eski pencereler zamanca %17 kısaydı. Örneğin FALL'ın eğim
  tutması 3 kare = 0,067 sn idi, şimdi 0,08 sn (4 kare). İki aday da
  sınırdaydı. Eşik oynatılmadı.
- Bir FP gitti: `bitint_bend_0007` (NORMAL, 30 FPS), tek RUN adayı.
- Kabul ölçütü (özgün hızda gerileme yok) B2 için tanımlı. B1 bir ara
  noktadır; bu fark B2'de kural satırında yine görülecek.

## Aşama 13.3c — TCN girdisi zaman ızgarasına, kod (2026-11-24)

Sözleşme `docs/ASAMA13_3_PLAN.md` §6.

- `models/tcn.py`:
  - `resample` (25 Hz, 50 nokta = 1,96 sn), güven puanını hesaba katan
    ara değerle. Satırlar yine `frame_vector`'dan geçiyor.
  - pencereleme artık eğitim sırasında yapılıyor: `split_runs`,
    `clip_windows`
  - kare düşürme artırımı (`augment_keep`, 15 / 10 / 5 FPS)
  - `build_split`: doğrulama hız başına ayrı tutuluyor
  - sabit tohum
  - `TCNClassifier`, meta verisinde `grid_hz` yoksa `ValueError` atıyor;
    eski ağırlık yeni girdiyle sessizce çalışmıyor. `camera.build_engine`
    bunu yakalayıp yalnız kurala düşüyor.
- `arbiter.window_tensor` → `resample(..., t_end=son kare)`.
  `TrackWindow.recent` kalktı.
- `eval/extract_sequences.py` artık ham iz yazıyor:
  `data/tracks/<SINIF>/<klip>.npz`. Alanlar: kare indeksi, iz, bbox,
  eklemler, poz bayrağı, URFD olay kareleri. Pencere kurmuyor.
- `tcn_eval`, `conf_sweep`, `domain_gap`: `--sequences` → `--tracks`.
- Testler: **318 geçti, 8 atlandı**. 13 yeni test var; holdout listesi
  testi `data/tracks` olmayan dizinde atlanıyor. Testlerin kapsadıkları:
  - 25 FPS'e oturan girdi, eski kare kare vektörleri 1e-5 içinde veriyor;
    düşük güvenli eklem ve pozsuz kare dahil
  - sabit hızlı iz 10 ve 5 FPS'te 25 FPS'tekine yakın çıkıyor
  - bölme klip bazında, sızıntı yok
- `resample` pencere başına 0,44 ms.

**Gözden geçirmede bulunan iki sorun, ikisi de düzeltildi:**

1. **Pencere sonu hedeften önceki örneğe çekiliyordu.** 30 FPS'lik
   klipte ilk hedef 1,96 sn; ondan önceki örnek 1,933 sn'de kalıyordu ve
   pencere 1,96 sn'yi kapsamadığı için `resample` `None` döndürüyordu.
   Sonuç: 2,6 sn'lik FIGHT klibinden **hiç pencere çıkmıyordu**. Son artık
   hedeften sonraki ilk örnek; kapsam garanti.
2. **Kaydırma bütün sınıflarda 0,4 sn** (plan: FALL 0,4, diğerleri 1,0).
   - Eski pencere 50 gözlenmiş kareydi: 30 FPS klipte 1,67 sn. Yeni
     pencere 1,96 sn.
   - 1 sn kaydırmayla kısa klipler yarı pencere veriyordu
     (`bitint_box_0002`: 10 → 5). FIGHT kliplerinin ortancası 2,8 sn.
   - 0,4 sn ile deneme kliplerinin hepsinde pencere sayısı eskiye eşit
     veya üstünde (FIGHT 4 / 10 = eski; FALL 20 / 15 / 5, eski 17 / 14 / 5;
     RUN 2, eski 1).
   - Sınıf dengesizliği zaten ağırlıklı kayıpla karşılanıyor.

Kod commit'li ve `main`'de: `44529ee`. Eski model
`runs/tcn_kare_tabanli/` altında; özet sağlaması aynı.

**Yeniden çıkarım yarıda kesildi** (2026-11-24): oturum kapandı. Durum:
- 1080 klipten 218'i yazılı: NORMAL 218/600; FALL, RUN, FIGHT 0.
- Son dosya yarım yazılmıştı (`casia_angleview_p08_walk_a2.npz`, "not a
  zip file"); silindi.
- `extract_sequences` artık önce `.tmp` dosyasına yazıp sonra yerine
  koyuyor (`os.replace`), böylece kesinti bozuk dosya bırakmıyor. Bu
  düzeltme `fix: asama 13.3 - iz cikariminda atomik yazim` commit'iyle
  girdi. Testler: 318 geçti, 8 atlandı.

### İz çıkarımı sonucu (2026-11-24)

Kaldığı yerden sürdü (01:51–03:08, ~7 klip/dk). Kayıt:
`logs/extract_tracks.log`.

| Sınıf | Klip | Örnek | İz | İzsiz klip | Eski izsiz (9.2) |
|---|---|---|---|---|---|
| NORMAL | 600 | 102 508 | 1147 | 104 | 185 |
| FALL | 66 | 5 696 | 111 | 7 | 28 |
| RUN | 144 | 8 582 | 124 | 40 | 65 |
| FIGHT | 270 | 55 205 | 750 | 13 | 40 |

- İzsiz klip eskisinden az. Eski çıkarım 50 gözlenmiş karelik pencere
  istiyordu; ham iz her uzunlukta tutuluyor.
- İzsiz kliplerin 36'sı hiç açılmıyor (`n_frames = 0`: NORMAL 22,
  FIGHT 13, RUN 1). Bunlar 9.2'de bulunan, kaynakta bozuk dosyalar
  (`moov atom not found`).
- Kalanlarda kare okunuyor ama kimse algılanmıyor: RUN 39 (CASIA ve
  UCARG), NORMAL 82 (çoğu CASIA), FALL 7 (hepsi CASIA `faint`).
  CASIA'da kişi uzak ve küçük. 9.2'de de vardı.

### Eğitim sonucu (2026-11-24)

Ana dizinde `models.tcn --train`. Kayıt: `logs/tcn_train.log`. Epoch
başına ~3 sn. 30. epoch en iyi; 40'ta erken durdu.

- Eğitim 25 002 pencere, doğrulama 5 997 pencere. Her klip özgün hızda
  ve 15 / 10 / 5 FPS'e düşürülmüş halde.
- `tcn_meta.json`: `grid_hz = 25.0`, `window_sec = 1.96`.
- Pencere başına çıkarım 1,14 ms (eski 1,20).

**Hız başına doğrulama makro F1'i:**

| Hız | Makro F1 | Pencere |
|---|---|---|
| özgün | 0,719 | 1553 |
| 15 FPS | 0,702 | 1521 |
| 10 FPS | 0,714 | 1498 |
| 5 FPS | 0,707 | 1425 |

Model hıza duyarsız: 5 FPS ile özgün hız arasındaki fark 0,012. 13.3c'nin
amacı buydu.

**Sınıf başına** (dört hız birlikte; eski model 9.3, yalnız özgün hız):

| Sınıf | Kesinlik | Duyarlılık | F1 | Pencere | Eski F1 |
|---|---|---|---|---|---|
| NORMAL | 0,877 | 0,858 | 0,868 | 4149 | 0,760 |
| FALL | 0,421 | 0,356 | **0,385** | 284 | 0,568 |
| RUN | 0,838 | 0,927 | 0,880 | 317 | 0,817 |
| FIGHT | 0,683 | 0,738 | 0,709 | 1247 | 0,649 |
| **makro** | | | **0,711** | | 0,698 |

Karışıklık matrisi (satır = gerçek, sütun = tahmin):

| | NORMAL | FALL | RUN | FIGHT |
|---|---|---|---|---|
| **NORMAL** | 3561 | 123 | 45 | 420 |
| **FALL** | 176 | 101 | 0 | 7 |
| **RUN** | 15 | 8 | 294 | 0 |
| **FIGHT** | 307 | 8 | 12 | 920 |

**Bulgu — FALL zayıfladı.** F1 0,568 → 0,385. FALL pencerelerinin
%62'si NORMAL tahmin ediliyor. Karşılaştırma kesin değil: doğrulama
kümeleri farklı (eski 71 pencere, yeni hız başına ~70). FALL doğrulaması
~13 klip, bu yüzden oynaklığı yüksek. Belirleyici ölçüm B2'nin holdout
FALL satırları. Orada da düşüş görülürse aşama kapanmaz (plan §8.3);
klip klip incelenir ve karar kullanıcıya sorulur.

Eski model `runs/tcn_kare_tabanli/` altında.

## Aşama 13.3 — B2: TCN zaman ızgarasından sonra (2026-11-24)

Komut (ana dizinde, `9b598bf` ve yeni model; ~37 dk):

    venv/Scripts/python.exe -m eval.tcn_eval --modes rule,hybrid --limit 15 --fps 0,10,5 --drop regular,jitter --seeds 0,1,2 --out logs/fps_b2.json

Ham sonuçlar `logs/fps_b2.json` ve `logs/fps_b2.log` dosyalarında.
Holdout listesi B0 ile birebir aynı: 59 klip, `meta.holdout` eşit.

**Kural satırları B1 ile birebir aynı** (bütün hız ve tohumlar). Beklenen
sonuç: 13.3c kural yoluna dokunmadı. Özgün hızdaki 0,41 → 0,37 farkı
13.3b'den geliyor ve B1 bölümünde aday düzeyinde açıklandı.

**Hibrit, holdout, F1 — B0 → B2:**

| | özgün | 10 düzenli | 10 düzensiz | 5 düzenli | 5 düzensiz |
|---|---|---|---|---|---|
| ham F1 | 0,67 → 0,67 | 0,24 → **0,62** | 0,17 → **0,59** [0,58–0,60] | 0,00 → **0,54** | 0,00 → **0,47** [0,42–0,51] |
| süzgeçli F1 | 0,57 → **0,48** | 0,17 → 0,44 | 0,10 → 0,35 [0,31–0,39] | 0,00 → 0,28 | 0,00 → 0,24 [0,22–0,26] |

Tip başına ham F1 (düzensiz satırlarda üç tohumun ortalaması):

| | özgün | 10 düzensiz | 5 düzensiz |
|---|---|---|---|
| FALL | 0,78 → 0,83 | 0,25 → 0,58 | 0,00 → 0,55 |
| RUN | 0,48 → 0,52 | 0,25 → 0,53 | 0,00 → 0,14 |
| FIGHT | 0,75 → **0,67** | 0,00 → 0,66 | 0,00 → 0,65 |

- 13.3'ün amacı tuttu: hibrit 10 FPS'te özgün hızına neredeyse döndü,
  5 FPS'te sıfırdan 0,47–0,54'e çıktı.
- **FALL holdout'ta gerilemedi.** Özgün hızda TP 9 → 10. Eğitim
  doğrulamasındaki FALL düşüşü (0,568 → 0,385) holdout'ta görülmüyor.
- RUN 5 FPS'te kuralla aynı (0,14). Model RUN'a bu hızda bir şey
  katmıyor.
- Pilot hibrit: özgün 0,32 → 0,57 ham, 0,35 → 0,60 süzgeçli.

**Gerileme — özgün hızda FIGHT.** Ham ve süzgeçli TP/FP/FN, B0 → B2:

| Tip | ham | süzgeçli |
|---|---|---|
| FALL | 9/0/5 → 10/0/4 | 8/0/6 → 8/0/6 |
| RUN | 7/7/8 → 7/5/8 | 6/3/9 → 6/3/9 |
| FIGHT | 12/5/3 → 10/5/5 | **6/3/9 → 2/3/13** |

Süzgeçli toplamdaki 0,57 → 0,48 düşüşünün tamamı FIGHT'tan.

**Kök neden: holdout FIGHT klipleri pencereden kısa.** Klip klip:

- Holdout FIGHT klipleri BIT-Interaction'dan, 30 FPS, 1,2–2,9 sn.
- Eski pencere 50 gözlenmiş kareydi: 30 FPS'te 1,67 sn. Yeni pencere
  1,96 sn. Model ancak iz 1,96 sn yaşlanınca koşuyor.
  - Bu yüzden klip başına model koşusu kısalıyor. **Her FIGHT klibinde**
    aday sayısı düştü. Örnek: `box_0016` 2,57 sn'de 20 → 11,
    `box_0001` 2,63 sn'de 6 → 2.
  - 1,96 sn'den kısa klipler artık hiç aday vermiyor: `box_0046`
    (1,90 sn, 3 → 0) ve `kick_0016` (1,73 sn, 2 → 0). Ham FN 3 → 5'in
    ikisi bunlar.
- Süzgeç FIGHT'ta iz çifti başına en az 2 aday ve en az 0,5 sn süre
  istiyor. Model 0,2 sn'de bir koşuyor. 2,4 sn'lik bir klipte bu süre
  için kalan pay eskiden ~0,7 sn'ydi, şimdi ~0,4 sn; 0,5 sn'lik süreye
  yetmiyor. Süzgeçli TP 6 → 2.
- Mekanizma B1'deki kural farkıyla aynı: 30 FPS'te eski kare tabanlı
  pencereler zamanca %17 kısaydı.

Canlı kamerada etkisi: kavga en az ~2 sn sürmeden model koşmuyor;
öncekine göre ~0,3 sn daha geç. Değerlendirmede bu, kısa klip yapaylığı
olarak görünüyor.

Plan §8.3'e göre aşama bu gerilemeyle kapanmaz; karar kullanıcıya
soruldu. **Karar (2026-11-24): kabul.** Pencere 1,96 sn kalıyor.
Gerekçe:

- Gerileme klip uzunluğu yapaylığı; mekanizma klip klip açıklandı.
- Canlıdaki bedeli ~0,3 sn daha geç model kararı.
- Pencereyi holdout sonucuna bakarak kısaltmak holdout'u ayar kümesine
  çevirirdi.

Saha verisiyle (14) yeniden bakılabilir.

## Aşama 13.3 sonucu — kapanış (2026-11-24)

**Canlı duman testi.** Ana dizinde koşuldu, 80 sn. Kayıt:
`logs/smoke_13_3c.log`.

    venv/Scripts/python.exe -m vision.run --source data/pilot/fall_01.mp4 --rules --realtime --loop --max-frames 2400

- Çökme yok. 2400 kare 80,3 sn'de işlendi: 29,9 FPS, kaynak 30 FPS,
  düşen kare 6.
- TCN 79 kez koştu. Model çıkarımı medyan 1,5 ms, p95 2,9 ms.
- 20 FALL adayı, 10 döngüde 10 izde. İlk tetik 5,8 sn'de.
- İzleyici tamponu 72 kare: 2,4 sn × 30 FPS. İşlenen FPS ile tutarlı.

Rapor, TCN koşu sayısını ve izleyici tamponunu basmıyordu. Sayaç
(`HybridArbiter.model_runs`) rapor için konmuştu ama bağlanmamıştı.
`vision/run.py` raporuna iki satır eklendi. Duman testi ana dizinin
kodunu koştu; iki satır bir sarmalayıcıyla aynen basıldı.

**Testler:** worktree'de 318 geçti, 8 atlandı. Ana dizinde 319 geçti,
7 atlandı; holdout listesi testi gerçek veriyle koştu. Atlananlar
veritabanı testleri (Docker kapalıydı). Paket koştuktan sonra
`git status` temiz.

**Kabul (plan §8):**

1. Testler yeşil.
2. B0, B1, B2 tabloları bu dosyada.
3. Özgün hızda FIGHT gerilemesi var. Klip klip açıklandı ve kullanıcı
   kabul etti.
4. 10 ve 5 FPS önce / sonra raporlandı.
5. Holdout listesi aynı.
6. Duman testi geçti.
7. `docs/TEZ.md` §4.5 taslağı yazıldı.

**Plandan sapma:** yol haritasındaki hız artırımı (0,5x–2x)
uygulanmadı. Gerekçe plan §6.2'de.

---

## Aşama 13.4 — düşme sonrası izleme, kod (2026-11-26)

Sözleşme `docs/ASAMA13_4_PLAN.md`; plan 2026-11-26'da onaylandı.

**Planın kararları:**
- karar süresi 25 sn: gerçek düşmelerde >24,5 sn dinlenme kalkamamayı
  öngörüyor (Schwickert 2018, AUC 0,796)
- hareketsizlik şartı yok: kalkmayı deneyip başaramayanlar daha çok
  hareket ediyor; karar yalnız duruşa bakar, hareket raporlanır
- "kalktı" = kesintisiz 2 sn ayakta, kutu yüksekliği düşme öncesinin
  ≥ 0,88'i; sandalyede oturan bilinçli olarak "kalktı" sayılmaz
- sonuç olayı günceller (`events.fall_outcome`), yeni olay açmaz; yol
  `fall-outcomes` konusu → tüketici; kalktıysa önem `critical` → `high`
- Telegram'a ikinci mesaj: "kalkamadı" ve "kalktı" (şablon, LLM yok)

**Ön ölçüm** (plan §0): düşen kişinin izi URFD'de 30 klibin 16'sında,
CASIA'da 8'in 4'ünde düşmeden hemen sonra kayboluyor; bir kısmında aynı
yerde yeni iz kimliği doğuyor. İzleyici bu yüzden izi yerinde devralıyor.

**Yazılan:**
- `vision/rules/postfall.py`: `PostFallMonitor`; `camera.py` her karede
  çağırır, sonuç `publish.py` ile `fall-outcomes`'a gider;
  `vision.run --postfall-sec` ve rapor satırları
- `api/workers/consumer.py`: iki konu; `outcome_to_update`,
  `_apply_outcome`, olaydan önce gelen sonuç için `PendingOutcomes`
  (60 sn)
- `api/notify.py`: kuyruk öğesi `(tür, olay, ek)`; `enqueue_outcome`,
  şablonlu ikinci mesaj, evde modunda `skipped`
- `events.fall_outcome` (`init.sql` + `migrate.py`), `EventOut`, Olaylar
  listesinde "Düşme · kalkamadı" rozeti; `build_frontend` önbellek
  etiketleri
- `infra/kafka/topics.sh`: `fall-outcomes`

**Gözden geçirmede bulunan iki hata, ikisi de düzeltildi:**
1. **"Kalktı" görülmeyen karede de veriliyordu.** 1 sn ayakta görünüp
   kaybolan (yeniden yere yığılıp algılanmayan) kişi 2 sn dolunca "kalktı"
   sayılırdı. Karar artık yalnız görülen ayakta karede. Test eklendi.
2. **Güncelleme SQL'i gerçek veritabanında patladı**
   (`AmbiguousParameter: inconsistent types deduced for parameter $1`):
   sonuç parametresi hem `SET` hem `CASE` içinde, psycopg sunucu tarafı
   bağlamada iki ayrı tip çıkarıyordu. `CAST(... AS VARCHAR(10))` ile
   düzeldi. Veritabanı testleri Docker kapalıyken atlandığı için ilk
   koşuda görünmedi.

**Testler** (worktree, Postgres ve Mongo açık): **405 geçti, 1 atlandı,
1 başarısız.** 13.4'ün testleri 81 (izleyici 40, olay yolu 41).
- Başarısız test 13.4 ile ilgisiz ve eski:
  `test_asama8_6.py::test_settings_camera_id_accepts_name_against_real_db`
  değişmemiş `main` kodunda da aynı biçimde düşüyor. Test, ilk kameranın
  kendi ayar satırı olduğunu varsayıyor; satır yoksa uç küresel ayarı
  (`camera_id = None`) döndürüyor. Docker kapalı koşularda hep atlandığı
  için görülmemişti. Açık soru olarak aşağıda.
- Atlanan: `data/tracks` worktree'de yok (holdout listesi testi).
- Veritabanı testinin düzeneği göçü canlı veritabanında koştu:
  `events.fall_outcome` sütunu yerel kurulumda artık var (boş). Göç
  açılışta da koşacaktı; satırlara dokunulmadı.

Kod `main`'de: `702adf2`.

## Aşama 13.4 — doğrulama (2026-11-26)

### Duman testi bir tasarım hatası buldu: model adayı inişten önce geliyor

Ana dizinde, `vision.run` her karede izleyici durumunu basan bir
sarmalayıcıyla (geçici betik). Kayıt: `logs/smoke_13_4.log`.
`--postfall-sec 5`, yalnız mekanizmayı görmek için.

- **CASIA p02:** ilk FALL adayı (TCN) kişi ayaktayken geldi (eğim 30°,
  boy oranı 0,89). Kişi sallanarak 4,8 sn ayakta kaldı, sonra yere indi
  (eğim 45°, oran 0,48). 5 sn'lik süre neredeyse tamamen inişten önce
  geçti.
- **CASIA p24:** TCN adayları kişi ayaktayken (eğim 21–26°, oran
  0,98–1,03) geldi. İzleme 2 sn ayakta görüp **"kalktı"** dedi, kapandı;
  sonraki aday yeni izleme açtı. Aynı iz için sonuçlar: kalktı, kalktı,
  belirsiz, bekleyen. Canlıda ilk "kalktı" olayın önemini yanlışlıkla
  düşürürdü.

**Düzeltme (plan §2.2'ye eklendi):** aday izlemeyi yalnız silahlar; süre
ilk yatay karede (iniş) başlar. Son adaydan sonra `ARM_SEC = 3` sn (Spark
oturum boşluğu) içinde iniş yoksa sonuç verilmez. Kapanan izlemenin izinden
3 sn içinde gelen aday yeni izleme açmaz; bir FALL oturumuna bir sonuç.
Testler eklendi (5 senaryo, üç FPS).

**Düzeltmeden sonra** (`logs/smoke_13_4b.log`):
- **p02:** silahlı bekledi, iniş ilk adaydan 4,8 sn sonra; iz 0,36 sn
  sonra kayboldu, 3,8 sn sonra yerde yeni iz (7) doğdu ve devralındı;
  sonuç `down`, yatay oranı 0,93, `limb_speed_med` 1,34.
- **p24:** kişi hiç yatay görülmedi (eğik görünüm, kutu dar). Sonuç yok,
  biri iniş beklerken klip bitti. Yanlış "kalktı" yok.
- **`fall_01 --loop`, 25 sn:** iz düşme karesinden 0,07 sn sonra kayboldu;
  döngü başında aynı yerde beliren kişi devralındı (döngü yapaylığı: kişi
  "ışınlanıyor"), sonuç 25,02 sn'de `down`.

### Uçtan uca canlı koşu

`docker compose run --rm kafka-init` (`fall-outcomes` açıldı),
`up -d --build api consumer`. Görü düzeltilmiş kodla (worktree) ana
dizinin model ve verisiyle koştu: `fall_01 --realtime --loop --kafka
--postfall-sec 10`. Kayıt `logs/e2e_13_4.log`.

| olay | iz | önem | sonuç | not |
|---|---|---|---|---|
| 2402 | 2 | critical | `down` | başlangıç 18:44:31,7, yazılma 18:44:39 (7,3 sn); sonuç 10 sn sonra; Telegram 2 mesaj (alarm + kalkamadı), ikisi de `sent` |
| 2403 | 3 | critical | — | döngünün ikinci düşmesi; iz 3, iz 2'nin izlemesine devralınmıştı, ayrı sonuç yok |
| 2405 | 77 | **high** | `recovered` | sıra yarışı denemesi (aşağıda) |

Mongo `telemetry` belgelerinde `fall_outcome` alanı var (2402, 2405).

**Sıra yarışı:** sentetik `recovered` sonucu, olaydan **önce** basıldı;
ardından aynı iz için 3 FALL adayı ve 15 sn nabız. Tüketici sonucu
bekletti, olay yazılınca uyguladı: önem `critical` → `high`, iki bildirim.

**Not:** 2400 ve 2401 numaralı olaylar (başlangıç 17:26) bu koşudan değil,
Spark'ın önceki koşulardan kalan aday birikimi; yazılırken Telegram'a
gittiler.

**Testler:** 418 geçti, 1 atlandı, 1 başarısız (eski ve ilgisiz
`test_asama8_6`, yukarıda).

**Tez:** `docs/TEZ.md` §4.6 taslağı ve kaynaklar.

**Plandan sapmalar:** silahlanma (yukarıda); "kalktı" yalnız görülen ayakta
karede (kod bölümünde). Döngüde aynı kişinin ikinci düşmesi, ilk düşmenin
izlemesine devralındığı için ayrı sonuç almadı; gerçek kamerada aynı kişinin
25 sn içinde ikinci kez düşmesi durumunda da böyle olur.

---

## Aşama 13.5 — yön ihlali ve bölgede koşma (2026-11-26)

Sözleşme `docs/ASAMA13_5_PLAN.md`. Kullanıcı 13.4'ten sonra "sormadan
sonraki aşamaya geç, commit'i bana bırak" dedi; plan onaysız uygulandı.

**Okurken bulunan eksik (plan §0):** panelde çizilen bölgeler görüye hiç
ulaşmıyordu; görü yalnız `--zones` dosyasını okuyordu. Pilot bölgeler aynı
dosyadan tohumlandığı için tutarlı görünüyordu. Artık `SettingsClient`
bölgeleri de 5 sn'de bir `GET /api/zones?camera_id=<ad|id>` ile çekiyor;
değişince `set_zones`. İkinci hata: yalnız yön bölgesi olan kamerada
`LoiterRule` bölge moduna geçip hiç tetiklenmiyordu; düzeltildi.

**Yazılan:**
- `vision/rules/direction.py`: `WRONG_DIRECTION` (1 sn net yer
  değiştirme, ≥ 0,25 boy/sn ters bileşen, ±60°; piksel uzayında)
- `zone.upgrade_run_in_zone`: yasak bölgedeki RUN → `RUN_ZONE`; kamerada,
  hakemden sonra (değerlendirme betikleri görmez)
- `RuleEngine.set_zones`, hakemde geçiş; `load_zones` vektörü okuyor
- API: `list_zones` ad ya da id; `direction_vector` doğrulaması; Spark
  `min_sec` eşlemesine iki tip (davranış aynı, açık yazıldı)
- Panel: "Yön (ters yön)" tipi, poligondan sonra iki tıklamayla ok,
  vektörsüz kayıt yok, var olan bölgelerde ok gösterimi

**Gözden geçirmede düzeltilen:** `list_zones` bilinmeyen kamerada boş
liste döndürüyordu. Görü bunu "bölge yok" diye okuyup dosyadaki bölgeleri
silerdi (veritabanında kaydı olmayan webcam gibi). Artık 404; görü hata
sayıp son bilinen bölgeleri koruyor.

**Duman testi — yön** (`logs/smoke_13_5_yon.log`; tam kareyi kaplayan
yön bölgesi, ok bir kez sağa bir kez sola; geçici bölge dosyaları):

| klip | ok → | ok ← |
|---|---|---|
| `normal_01` | iz 1: 104 aday, 1,0–5,3 sn, ters hız ortancası 0,38 boy/sn | aday yok |
| `mixed_01` | iz 1: 45 aday, 3,0–19,5 sn, 0,28 | iz 1: 40 aday, 10,0–18,4 sn, 0,30 |
| `zone_01` | iz 1: 101 aday (14,5–39,2 sn, 0,34); iz 5, 6: 34 + 12 aday (59–61 sn, 0,81–0,88) | iz 1: 160 aday, 10,6–42,0 sn, 0,60 |

- `normal_01`'de kişi tek yöne (sola) yürüyor: yalnız sağa bakan bölgede
  olay. Mekanizma yönü ayırıyor.
- `mixed_01` ve `zone_01`'de kişiler farklı anlarda iki yöne de gidiyor;
  aynı anda iki koşuda birden aday olması yapı gereği imkânsız (cos ≤ −0,5
  hem v hem −v için tutmaz).
- `zone_01`'in 28. saniyeden sonrası hareketli kamera: oradaki adaylar
  görüntü kaymasından (17'nin konusu).
- Doğruluk iddiası değil; saha kaydı 14'te.

**Duman testi — RUN_ZONE** (`logs/smoke_13_5_runzone.log`, `zone_01`,
`eval/zones.json`): 13.5 öncesi RUN 42; sonrası RUN 27 + RUN_ZONE 15
(toplam aynı). ZONE_VIOLATION 704 ve LOITERING 1 değişmedi.

**Uçtan uca** (`logs/e2e_13_5.log`). API imajı ana dizinden derlendiği
için worktree'deki API yerelde 8001'de koşuldu; jeton süreç içinde
üretildi, dosyada tutulup sonra silindi.
- `GET /api/zones?camera_id=yok_kamera` → 404; `?camera_id=zone_01` →
  `['bina girisi']`; sıfır vektörle `POST` → 422; geçerli yön bölgesi →
  201
- Görü (`--settings-url` 8001, `--kafka`, gerçek zamanlı, 40 sn):
  `bolgeler guncellendi: 2 bolge`
- Veritabanı: `WRONG_DIRECTION` ×2 (medium, bölge `t135-yon`), `RUN_ZONE`
  (high, `bina girisi`), `ZONE_VIOLATION`, `RUN`. Telegram'a gittiler.
- Test bölgesi silindi (204); `zone_01`'de yalnız `bina girisi` kaldı.

**Testler:** 455 geçti, 1 atlandı, 1 başarısız (eski `test_asama8_6`).
13.5'in testleri 37 (görü 27, API ve panel 10).

**Yapılmadı:** panel tarayıcıda görülmedi (ok çizimi, iki tıklama akışı
yalnız statik testlerle ve `node --check` ile denendi). Ana dizindeki API
imajı eski kod; `main`'e alındıktan sonra `docker compose up -d --build
api` gerekir, yoksa görü bölgeleri adla isteyince 422 alır ve dosyadaki
bölgelerle sürer.

**Tez:** `docs/TEZ.md` §4.7 taslağı.

---

## Aşama 13.6 — operatör deneyimi (2026-11-26)

Sözleşme `docs/ASAMA13_6_PLAN.md`. 13.5'in API imajı bu aşamanın başında
yeniden derlendi (`up -d --build api`).

**Yazılan:**
- Alarm sesi (`index.js`): Web Audio bip dizisi, dosya yok. critical ve
  kalkamadı 3 × 880 Hz, high 2 × 660 Hz. İlk tıklamada kilit açılır;
  sessize alma düğmesi (`localStorage` `alarmMuted`). Saniyede en çok bir
  çalma.
- Tek tıkla onay: toast'ta Görüldü / Yanlış Alarm / Kapat. Olay kimliği
  tıklamada `GET /api/events` ile bulunur (kamera, tip, ±2 sn; 3 deneme),
  sonra `PATCH`.
- Kalkamadı alarm penceresinde: `/ws/alerts` yayıncısı `fall-outcomes`'u
  da okuyor (`outcome_alert`); `down` kırmızı toast ve ses, `recovered`
  yalnız akış kartı.
- Kamera nabzı: `GET /api/health/cameras?window_min=10` →
  `candidates_window`, `events_window`, `stalled`. `stalled` = ≥ 20 aday,
  0 olay, belge taze, pencere ≥ 60 sn. Sistem sağlığı tablosu "N aday ·
  M olay" ve "Aday var, olay yok"; 15 sn'de bir yenileniyor.
- Canlı katmanda yön oku (`live.js`, meta `direction_vector`); ölü
  `window_frames` alanı ayarlarda gizli (değer aynen gönderiliyor).

**Tarayıcıda doğrulama.** Worktree API'si yerelde 8001'de, paneli de
servis ederek koştu. Konteyner API'si alarm tüketici grubunu paylaştığı
için deneme boyunca durduruldu, sonra başlatıldı. Oturum: jeton süreç
içinde üretildi, ayrı bir yerel sunucudan yüklenen betikle sayfanın
`localStorage`'ına kondu (parola girilmedi, jeton sohbete düşmedi);
betik ve jeton dosyası sonra silindi.

| senaryo | sonuç |
|---|---|
| `fall_01` düşmesi, panel açık, sayfaya bir kez tıklanmış | toast "Düşme Tespit Edildi fall_01 - 21:49:39", ses fonksiyonu `critical` ile çağrıldı, `AudioContext` `running` |
| 10 sn sonra kalkamadı | toast "Kalkamadı — fall_01 / Düşmeden 10 sn sonra hâlâ yerde", akışta "Düşme: kalkamadı" |
| kalkamadı toast'ında **Görüldü** | "Görüldü ✓"; olay 2435 (FALL, `down`) `status = acknowledged`, `acked_by = admin`, denetim kaydında `update_status` |
| sonraki düşmede **Yanlış Alarm** | "Yanlış alarm olarak işaretlendi"; olay 2437 `false_positive` |
| Spark durduruldu, `run_01` kalp atışıyla | 15 sn içinde satır "129 aday · 0 olay — Aday var, olay yok"; API `stalled: true` |
| Spark başlatıldı | olay geldi: "476 aday · 1 olay — Canlı" |
| yön oku (`drawOverlay`, gerçek tarayıcı tuvali) | vektörlü bölgede 168 ok pikseli, vektörsüzde 0; ok ağırlık merkezinde |
| ayarlar | `window_frames` seçimi görünmüyor, değeri 50 |

**Doğrulamada bulunan ve düzeltilen:** "aday var, olay yok" işareti her
kamera açılışında birkaç saniye yanlış yanabiliyordu (`run_01` 20 adaya 5
sn'de ulaşıyor, Spark'ın ilk olayı ~7,5 sn'de). Pencerede ≥ 60 sn'lik
sağlık kaydı şartı eklendi, testli.

**Ses gerçekten duyulmadı:** otomatik denemede yalnız çalma fonksiyonunun
çağrıldığı ve `AudioContext`'in `running` olduğu görüldü.

**Gözlem (düzeltilmedi):** canlı izleme ekranı kameraların WS portunu
sayfa açılırken bir kez okuyor; görü sayfadan sonra başlarsa kutular
sayfa yenilenene kadar "Bağlantı Yok" kalıyor. 13.6'dan önce de böyleydi.

**Testler:** 473 geçti, 1 atlandı, 1 başarısız (eski `test_asama8_6`).
13.6'nın testleri 18 (API 12, panel 6).

**Kapsam dışı (kayıt):** panelde canlı "yerde: N sn" sayacı (14'e);
alarm akış kartlarında onay düğmesi (yalnız toast'ta).

---

## Aşama 13.7 — kalan küçükler (2026-11-26)

Sözleşme `docs/ASAMA13_7_PLAN.md`. 13.6'nın API imajı aşamanın başında
yeniden derlendi.

**Yazılan:**
- **B3 giriş deneme sınırı:** `LoginLimiter`, hesap başına 10, IP başına
  30 başarısız deneme / 15 dk (kayan pencere). Dolunca 429 +
  `Retry-After`; kilitliyken parola denetlenmez. Başarılı giriş hesap
  sayacını sıfırlar. Bellek içi, tek süreç (`ponytail:` notu). Gerekçe:
  NIST SP 800-63B §5.2.2'nin 100 tavanının çok altında.
- **B5 WS jeton iptali:** `active_user_for_token`. `/ws/alerts`
  bağlanırken ve açıkken her 60 sn veritabanına bakıyor. Görünün WS
  sunucusu `--settings-url` verilince `GET /api/auth/me` ile denetliyor
  (60 sn önbellek, açık bağlantı da 60 sn'de bir); API'ye ulaşamazsa yerel
  imzaya düşüyor (görü API'ye bağımlı değil).
- **E5 CSV:** `GET /api/events/export.csv`, liste ile aynı filtreler (ortak
  yardımcı), 50 000 satır tavanı (`X-Truncated`), Türkçe başlık, yerel
  saat, UTF-8 BOM, formül enjeksiyonu koruması (`csv_safe`). Olaylar
  ekranında "CSV indir" düğmesi.
- **Eski `test_asama8_6` hatası:** uç doğru, test yanlış (ilk kameranın
  kendi ayar satırı olduğunu varsayıyordu). Test "ad ve kimlik aynı sonucu
  verir" diye düzeltildi.

**Canlı doğrulama** (worktree API'si yerelde 8011'de; konteyner API'si
deneme boyunca durdu, sonra başlatıldı):

| deneme | sonuç |
|---|---|
| olmayan kullanıcıyla 12 yanlış giriş | 1–10: 401; 11 ve 12: **429, `Retry-After: 900`** |
| `GET /api/events/export.csv?camera_id=2` | `text/csv`, `olaylar_20261126_2204.csv`, BOM `ef bb bf`, 389 satır = veritabanındaki 389; saat `+03:00` |
| geçici test kullanıcısı `/ws/alerts` ve görünün `/ws/meta/fall_01`'ine bağlı, sonra pasifleştirildi | ikisi de `1008 "oturum gecersiz"` ile kapandı: **55,0 ve 55,5 sn** (hedef ≤ 60; önce 12 sa). Kullanıcı silindi. |

Kayıt `logs/revoke_13_7.log`. Test kullanıcısının parolası rastgele
üretildi, hiç kullanılmadı; jetonlar süreç içinde üretildi ve dosyaları
silindi.

**Yapılmadı:** "CSV indir" düğmesi tarayıcıda tıklanmadı (statik test ve
`node --check`; uç `curl` ile doğrulandı).

**Testler:** **499 geçti, 1 atlandı, 0 başarısız** (veritabanı açık).
Bilinen eski hata kapandı. 13.7'nin testleri 25 (API 15, görü WS 7,
panel 3).

**Aşama 13 tamamlandı** (13.0–13.7).

---

## Aşama 14A — çekim protokolü ve araçlar (2026-11-26)

Plan `docs/ASAMA14_PLAN.md`. Aşama 14 iki bölüme ayrıldı: 14A hazırlık
(kayıtlardan önce), 14B etiketleme / ölçüm / ince ayar (kayıtlardan
sonra). Kayıtları kullanıcı çeker.

**Yazılan:**
- **Çekim protokolü** (plan §1): 15 sahne, tekrar sayıları ve süreleri
  (~35 dk kayıt, kurulumla ~1,5 sa); kamera yerleşimi (3–5 m, yer
  görünür, kadraj sabit), güvenlik (minder), onay ve KVKK notu.
- **`scripts/record_session.py`:** `--list` sahne tablosu; `--source
  0|rtsp://... --scene <anahtar>` ile `data/field/<GGAAYY>/<sahne>_<NN>.mp4`
  (üzerine yazmaz), kareler olduğu gibi; bitince
  `eval/annotations/field/<sahne>_<NN>.json` etiket iskeleti (olay
  saniyeleri boş, FALL'da beklenen 13.4 sonucu). RTSP'nin bozuk FPS
  bildirimine karşı FPS ilk karelerden ölçülüyor.
- **`eval/field_eval.py`:** her klibi canlı hatla aynı `CameraPipeline`'dan
  geçirir (kural + hakem + RUN_ZONE + düşme sonrası izleyici); tip başına
  puan, ham ve Spark süzgeçli; düşme sonucu tablosu (beklenen × bulunan,
  karar süresi); JSON çıktısı. Saniyesi doldurulmamış olaylar atlanır.

**Doğrulama:**
- Pilot klipler (`--no-tcn`): FALL 1/0/0, RUN 1/5/1, ZONE_VIOLATION 1/1/0
  (TP/FP/FN) — `pilot_eval` kural moduyla **birebir**; tek fark, 13.5
  çevirisiyle `RUN_ZONE` olan 1 FP (`zone_01`'in bilinen sahte koşusu).
  Spark süzgeçli toplam F1 0,60 (Aşama 4 tablosuyla aynı).
- CASIA p02, TCN açık, geçici etiket (FALL 6,5–8,5 sn, `down`),
  `--postfall-sec 5`: sonuç `down → down`, karar 5,0 sn. (Aynı klipteki
  FALL yanlış pozitifleri yaklaşık çizilmiş geçici etiketin dar
  penceresinden; ölçüm değil.)
- Kayıt aracı gerçek kamerayla açılmadı; sahte kaynakla test edildi.
- Testler: **514 geçti, 1 atlandı, 0 başarısız**; 14A'nın testleri 21.

---

## Aşama 16 — hız (2026-11-30)

Plan ve ara kararlar `docs/ASAMA16_PLAN.md` (§7.0–7.2). Ham koşu
satırları `logs/perf16_s1.jsonl`, `_s2`, `_s2b`, `_s3`, `_s4`,
`logs/decode16.jsonl`, `logs/trt16_*.json` (git dışı).

**Ortam:** i7-12650H (16 mantıksal çekirdek), RTX 3050 Laptop 4 GB,
adaptör takılı. Oyun ve tarayıcı kapalı (`perf_probe preflight`).
Görü kodu: "önce" = ana dizin (`3687b48`), "sonra" = bu aşamanın kodu.

### Yazılanlar

- `eval/perf_probe.py` (yeni) — ölçüm aracı:
  - süreç grubu ve kapsayıcı başına CPU;
  - GPU sıcaklığı, saati ve gücü;
  - Windows "% Processor Performance" (PDH ile; `typeperf` Türkçe
    Windows'ta İngilizce sayaç adını kabul etmiyor);
  - nöbetçi koşu ve %10 kuralı; yakalama ayrıştırması (`decode`).
- `vision/run.py --perf-threads`: iş parçacığı başına CPU tablosu.
- `vision/source.py`:
  - `fit`: kare yakalamada bir kez küçültülür, kuyruk ve tampon aynı
    kareyi alır;
  - `hw_decode`: `--hw-decode`, d3d11.
- `vision/stages/preprocess.py`: `fit_size`; `letterbox` boyut aynıysa
  küçültmez. Bit eşdeğerliği testli (CLAHE kapalı).
- `vision/stages/pose_detector.py`: `.engine` desteği ve `max_batch`.
- `scripts/fetch_models.py --engine`: motor üretimi. TensorRT'nin ONNX
  ayrıştırıcısı "Masaüstü" yolunu açamıyor; motor ASCII geçici dizinde
  üretilip geri taşınıyor.
- `vision/settings_client.py`, `health_client.py`, `evidence.py`: tek
  kalıcı `httpx.Client`.
- `scripts/run_pilot_cameras.py`: motor dosyası varsa
  `--model models/yolo26s-pose.engine` geçer.
- `docker-compose.yml`: CPU tavanları — `spark` 2; `kafka`, `mongo`,
  `postgres`, `api`, `consumer` 1'er.

### 16a — CPU rekabeti

**S1 tanı serisi** (3 kamera `fall_01,zone_01,police_run`, 1500 kare,
gerçek zamanlı değil, bu aşamanın kodu):

| koşu | A1 | B1 | C1 | C01 | C02 | C2 | B2 | A2 |
|---|---|---|---|---|---|---|---|---|
| toplam FPS | 52,0 | 51,9 | 44,9 | 45,2 | 46,7 | 45,5 | 50,6 | 51,7 |
| makine CPU (çekirdek / 16) | 3,2 | 3,2 | 5,8 | 5,9 | 5,3 | 5,7 | 4,2 | 3,5 |

Koşullar: A yığın duraklatılmış, B yığın boşta, C tam yığın, C0 tam
yığın + nabız kapalı.

- Nöbetçi −%0,6, seri geçerli. **36 → 12–15 düşüşü tekrar etmedi.**
  Tam yığının bedeli ~%11.
- Makine CPU'su hiç doymadı. Ana iş parçacığı her koşulda 0,95–0,97
  çekirdekte: hat GIL'e bağlı.
- **Kök neden süreç içi.** C'de `health-client` 0,25–0,27 çekirdek,
  üç eşik iş parçacığı 0,13–0,17'şer çekirdek. `httpx.get/patch`
  modül çağrısı her seferinde yeni SSL bağlamı kuruyor (OpenSSL
  3.0.13): çağrı başına 206 ms CPU, kalıcı istemciyle 1,6 ms.
- Nabız: tek temiz çift C02 (kapalı) 46,7 / C2 (açık) 45,5; fark
  gürültü düzeyinde.
- **Yan bulgu:** `docker compose pause` Spark'ı düşürüyor. Unpause
  sonrası `RpcEndpointNotFoundException` ve kapsayıcı yeniden başladı;
  C1 ve C01 bu yükü taşıyor. Sonraki serilerde duraklatma yapılmadı.

**S2 doğrulama serisi** (yığın açık, nöbetçi B):

| koşu | B1 | C1 | L1 | F1 | G1 | G2 | F2 | L2 | C2* | B2* |
|---|---|---|---|---|---|---|---|---|---|---|
| toplam FPS | 47,7 | 42,5 | 44,2 | 47,2 | 45,7 | 59,1 | 47,7 | 46,6 | 46,8 | 50,3 |
| görü süreci CPU (çekirdek) | 1,22 | 2,01 | 1,98 | 1,19 | 1,22 | 1,27 | 1,20 | 1,86 | 1,81 | 1,20 |

- Koşular: C = önceki kod; L = C + Docker tavanı; F = yeni kod (TensorRT
  yok) + tavan; G = F + TensorRT.
- Nöbetçi +%5,5, seri geçerli (makine seri boyunca hızlandı).
- **Ölçüm hatası:** `docker update --cpus 0` tavanı kaldırmıyor, sessizce
  yok sayıyor (sonradan denendi). `*` ile işaretli C2 ve B2 aslında
  tavanlı koştu. Tavansız tek tam yığın koşusu C1. Tavanın etkisi
  gürültüden ayrılamadı (C1 42,5; tavanlı önceki kod 44,2 / 46,6 /
  46,8). Düşürmediği kesin, yararı gösterilemedi. Tavan 18 için kalır.
- Kalıcı istemcinin etkisi: görü süreci CPU'su 1,9 → 1,2 çekirdek;
  eşik ve kalp atışı iş parçacıkları tablodan kayboldu. FPS L ≈ 45,9 →
  F ≈ 47,5 (+%3–4).
- G1'de GPU düşük güç durumundaydı (SM ort. 1367 MHz, 17,8 W; G2 1746
  MHz). Bu yüzden ayrıca bir tekrar yapıldı.

**S2b tekrarı** (tavan açık, yeni kod): F3 50,6, G3 65,4, G4 65,5,
F4 50,4. TensorRT'nin tam yığındaki payı +%30; GPU ~1900 MHz.

**Tam yığın, 3 kamera, önce → sonra: 42,5–46,8 → 65,4–65,5 FPS.**
S2 ile S2b ayrı seriler; zincir tahmini (+%6 × +%30) ≈ +%37.

**Boştaki yığın:** Kafka 61 sn'de 8,2 sn CPU (0,13 çekirdek). Neredeyse
tamamı 10 sn'de bir `kafka-topics.sh` ile JVM başlatan sağlık denetimi
(denetim başına ~1,3 sn CPU); `docker stats` tek örnekte bunu %165–185
gösterebiliyor. Makine doymadığı için değiştirilmedi.

### 16b — 4K donanımla çözme

**S0 — yakalama işi tek başına** (`run_01`, 2160x3840, H.264, 30 FPS;
iki tur):

| iş | kare/sn | çekirdek |
|---|---|---|
| yazılım, yalnız çözme | 68,6 / 70,9 | 3,8 / 4,1 |
| yazılım + eski `INTER_AREA` tampon kopyası | 48,5 / 49,7 | 6,2 / 6,7 |
| yazılım + tek küçültme | 67,2 / 66,4 | 4,0 / 3,8 |
| d3d11 + tek küçültme | 33,5 / 33,1 | 1,6 / 1,5 |

- Darboğaz çözme değil, eski tampon kopyasıydı.
- Donanımla çözme küçük karede 3–7 kat yavaş (`fall_01`: 3968 → 573
  kare/sn).
- Donanımla çözülen kare yazılımla aynı değil: `run_01`'de 60 karenin
  hepsinde fark var, en büyük fark 16. **`--hw-decode` varsayılan
  kapalı**, dağıtıma eklenmedi.

**S4 — tam yığın, `run_01` tek başına, gerçek zamanlı, 2700 kare.**
Gecikme `latency_watch --report`'tan.

| koşu | hat FPS | `pace_lag` | tespit → alarm medyan (min–maks) | ilk kanıttan alarma medyan | olay (RUN / FALL) |
|---|---|---|---|---|---|
| önce 1 | 15,3 | **86,5 sn** | 7,28 (2,76–7,78) | 11,86 | 6 / 10 |
| sonra 1 | 29,5 | **0,11 sn** | 7,17 (4,64–7,76) | 14,94 | 6 / 7 |
| hw 1 | 29,5 | 0,16 sn | 7,36 (3,31–7,82) | 14,96 | 6 / 6 |
| hw 2 | 29,8 | 0,10 sn | 7,07 (2,63–7,83) | 14,93 | 6 / 6 |
| sonra 2 | 29,9 | **0,07 sn** | 7,03 (2,83–7,71) | 14,88 | 6 / 6 |
| önce 2 | 19,4 | **49,3 sn** | 7,47 (2,50–8,12) | 11,26 | 6 / 10 |

- "Sonra" = yeni kod, yazılımla çözme, TensorRT, tavan; "hw" = sonra +
  `--hw-decode`.
- **Kabul sağlandı:** `pace_lag` < 0,5 sn; 4K tespit → alarm 7,0–7,2 sn,
  fall_01'in 7,58'iyle aynı düzeyde.
- `hw`, "sonra"ya göre görü sürecinden ~0,3 çekirdek kazandırıyor;
  `pace_lag` ve gecikme farkı yok.
- **Önemli not:** "önce" koşularında gecikme 7,3–7,5 sn görünüyor ama
  yanıltıcı. 13.1'den beri olay zamanları duvar saati; `latency_watch`
  geride kalmayı göremiyor. Gerçek gecikme bu sayı + `pace_lag` (49–87
  sn'ye kadar). Gecikme ölçümünün geçerlilik göstergesi artık yalnız
  `pace_lag`.
- Bu koşularda GPU düşük güç durumunda kaldı (SM 810–1040 MHz, 8–10 W):
  tek kamera GPU'yu doldurmuyor. Çıkarım 12,6–15,1 ms; 30 FPS'e yine
  yetişiyor.
- **Açık gözlem:** `run_01` bir koşu klibi ama her döngüde ~1 FALL olayı
  üretiyor (önce 10, sonra 6–7). İlk hipotez döngü dikişiydi. 14.5
  ölçümü bunu çürüttü: olaylar klibin 3,2 ve 8,9. saniyesinde, dikiş
  15,6 sn'de. Sebep klibin içinde.

### 16c — TensorRT FP16

- Motor: TensorRT 10.16.1.11, girdi (1..6, 3, 544, 960). Üretim 308 sn,
  25,6 MB, bağlam VRAM'i +773 MiB. İki arka uçta girdi tensörü aynı
  (B, 3, 544, 960).
- **S3** (yığın açık, `--bare`):
  - `fall_01` çıkarım 15,8 / 14,2 → **8,0 / 8,0 ms**; FPS 46,3 / 51,8 →
    77,2 / 78,9.
  - 3 kamera çıkarım 11,7 / 11,5 → **7,1 / 6,9 ms/kare**; FPS 48,2 /
    49,4 → 64,0 / 65,8.
  - Tek kameralı nöbetçi %12 kaydı (P1 ilk koşu). Komşu farklar (+31 /
    −27 FPS) bunun çok üstünde.
- **Doğruluk** (`tcn_eval --modes rule,hybrid --limit 15 --fps 0`):
  - İki PyTorch koşusu birebir aynı.
  - TensorRT'de FALL değişmedi: holdout hibrit TP/FP/FN 10/0/4, kural
    4/0/10, pilot 1/0/0.
  - Tek fark holdout'ta bir fazla RUN yanlış pozitifi (5 → 6, iki modda).
    Holdout ham F1 hibrit 0,67 → 0,66, kural 0,37 → 0,36.
- Karar kuralının (plan §4.5) üç koşulu sağlandı; **benimsendi**.
  `requirements.txt`'e yorumlu kurulum satırı eklendi.

### Sınırlar

- Ölçümler dosya klipleriyle yapıldı; gerçek 4K IP kamera ve RTSP yolu
  ölçülmedi.
- Panel kapalıydı, JPEG kodlanmadı.
- Docker tavanının etkisi tek tavansız tam yığın koşusuyla ayrılamadı
  (yukarıda).
- Tek dizüstü: GPU güç durumu ve ısınma koşular arasında değişiyor. Her
  koşunun SM saati ve gücü JSON satırında.

### Çalıştırma

```bash
venv/Scripts/python.exe -m pip install tensorrt-cu12==10.16.1.11   # ~1-2 GB
venv/Scripts/python.exe scripts/fetch_models.py --engine            # ~5 dk
venv/Scripts/python.exe -m eval.perf_probe preflight
```

---

## Aşama 14.5 — Gemini ile olay doğrulaması (2026-11-30)

Plan `docs/ASAMA14_5_PLAN.md`. Ham sonuçlar `logs/verify145.json` ve
`logs/verify145.log` (git dışı).

### Yazılanlar

- `vision/verify_image.py` (yeni): letterbox → kare dönüşümü, baş
  bölgesi, mozaik, üç karelik şerit (en güçlü an −1 / 0 / +1 sn).
  - **Kırpım**: olayın kişilerinin üç karedeki birleşik kutusu + %25
    pay.
  - **Tam**: kare olduğu gibi.
  - Karedeki **tüm izlerin** başları mozaiklenir.
- `vision/evidence.py`: kanıt karesinin yanına `frames/<kök>_vk.jpg`
  (kırpım) ve `_vt.jpg` (tam). Pose belgesine `best_ts` eklendi.
- `api/llm.py`:
  - `check_model()`: açılışta model listesi; sabit model yoksa yedek.
  - `verify_event()`: görsel + JSON şeması, karar evet / hayir /
    belirsiz + güven + gerekçe. Asla istisna fırlatmaz; kota soğutması
    raporla ortak.
  - Doğrulanan tipler: FALL, FIGHT, RUN, RUN_ZONE. Bölge ve süre türleri
    bağlam ister, doğrulanmaz.
- `api/notify.py`: kur/bırak denetiminden sonra, rapordan önce doğrulama.
  - Görsel yoksa ≤ 5 sn bekler.
  - `onem` kipinde "hayır" ve "belirsiz" önemi bir basamak düşürür ve
    Telegram başlığına not ekler.
  - `iptal` kipinde güveni ≥ 0,8 "hayır" olayı `false_positive` yapar,
    `audit_log` kaydı yazar, Telegram göndermez.
- `events`'e `verify_verdict / verify_conf / verify_reason / verify_image`
  sütunları eklendi (göç, `init.sql`, model, `EventOut`, CSV).
- Ayarlar:
  - `GEMINI_MODEL` artık sabit `gemini-3.5-flash-lite`; önce
    `gemini-flash-lite-latest` takma adıydı.
  - `LLM_VERIFY_MODE=onem`, `LLM_VERIFY_IMAGE=kirp`,
    `LLM_VERIFY_MIN_CONF=0.8`, `LLM_VERIFY_WAIT_SEC=5`.
- `eval/verify_eval.py` (yeni): kanıtları açıklamalarla eşleyip doğrulayan
  ölçüm aracı. Klipteki konum `best_ts mod klip süresi`.
- Testler: `test_asama14_5_gorsel.py`, `_dogrulama.py`, `_olcum.py`.
- Canlı veritabanıyla koşan iki eski test düzeltildi:
  - CSV başlığı;
  - bildirim durumunda `skipped` (13.x'ten beri var olan "evde modu"
    kayıtları testi düşürüyordu).

### Gizlilik — kullanıcı onayladı (2026-12-28): yüzler bulanık, ücretsiz katman

- Bulanıklaştırma kaynakta (görü süreci) yapılır; Gemini'ye yalnız
  mozaikli görsel gider.
- Baş yarıçapı = en büyüğü:
  - baş noktalarının en büyük ikili uzaklığının 2 katı;
  - omuz aralığının 0,6 katı;
  - kutunun uzun kenarının 0,15 katı;
  - 8 px.

  Gerçek karelere bakılarak iki kez büyütüldü. `fall_01` düşme anında
  yalnız kulak güvenilirdi ve kişi kameraya yakındı: ilk formül (0,09 ×
  yükseklik) ve ikincisi (0,10 × uzun kenar) yüzü tam kapatmadı.
- Hiç iz almamış ya da o an kaçırılmış kişinin yüzü açık kalıyordu; 14B
  B7'de iki ek katmanla kapatıldı.
- Ücretli katman bir yapılandırma işi, kod değişmez.

### Pilot ön ölçüm

Ölçüm koşulları:
- Etiketli 5 klip `--loop`, yeni kod, TensorRT, ~4 dk; kanıt #4247–.
- `mixed_01` ve `normal_01` aday üretmedi.
- Model `gemini-3.5-flash-lite`; görsel başına bir istek.
- Referans: açıklamalı olay ±1 sn.

| görsel | GT | evet | hayır | belirsiz | görsel yok |
|---|---|---|---|---|---|
| kırpım | yanlış alarm (7) | 2 | **5** | 0 | 0 |
| kırpım | gerçek olay (12) | 7 | **0** | 0 | 5 |
| tam | yanlış alarm (7) | 2 | **5** | 0 | 0 |
| tam | gerçek olay (12) | 7 | **0** | 0 | 5 |

- "Hayır" diyenlerin tümü `run_01`'deki FALL'lar (koşucu; klipte 3,2 ve
  8,9 sn, döngü dikişi değil):
  güven 0,95–0,99. Gerekçe örneği: "kişi koşu yapmaktadır ve herhangi bir
  düşme hareketi sergilememektedir".
- `zone_01`'in yanlış RUN'ı (2/2) "evet 0,90–0,95": model hızlı ilerleyen
  kişiyi koşuyor sayıyor.
- Gerçek olaylar: `fall_01` FALL 6/6 "evet 0,95–1,0", `run_01` RUN 1/1
  "evet 1,0".
- **`iptal` kipi uygulansaydı:** elenen yanlış alarm 5/7, kaybedilen
  gerçek olay 0/12. **`onem` kipinde** önemi düşen gerçek olay 0/12.
- Kırpım ve tam birebir aynı sonuç verdi. §5.3 kuralı eşitlikte kırpımı
  seçer: daha küçük görsel, çevredeki kişileri dışarıda bırakır.
- **Bu sayılar zayıf kanıttır.** Epizotlar aynı kliplerin döngüleri;
  gerçekte 4 farklı sahne var (`fall_01` düşme, `run_01` koşu ve iki sahte düşme anı,
  `zone_01` yürüyüş). Kip `onem` kalır; `iptal` saha kayıtlarını bekler.
- "Görsel yok" (5): `run_01`'in uzun RUN epizotları. En güçlü an epizodun
  başında; epizot ~15 sn sonra kapanınca o anın iskelet örnekleri
  20 sn'lik tampondan / kare halkasından düşmüş oluyor. Bu durumda karar
  `yok`, olay değişmez.
- Bildirime eklenen süre: Gemini çağrısı 1,1–2,4 sn (n = 8, medyan
  ~1,4); görsel 61–69 KB. Paneldeki alarm (WS) Kafka'dan doğrudan
  geldiği için gecikmez.

### Veri bekliyor (14B'den sonra)

- Saha kayıtlarında iptal sonrası yanlış alarm azalması ve iptal
  yüzünden kaçırılan gerçek olay, ayrı ayrı. Kaçırma varsa `iptal` kapalı
  kalır.
- RUN'da hızlı yürüme / koşu ayrımı.

### Yapılmayanlar

- **Canlı tüketicide doğrulama koşmadı:** kameralar "evde" modunda,
  bildirim yolu kapalı. Kamerayı kurmak gerçek Telegram alıcılarına
  mesaj gönderirdi. Bildirim entegrasyonu birim testleriyle, Gemini
  çağrısı ölçüm aracıyla gerçek ağda sınandı.
- Panelde doğrulama sonucu gösterilmiyor (API ve CSV'de var).
- Konteynerler yeniden derlenmedi. Göç yerel veritabanına uygulandı;
  `api` ve `consumer` imajları commit sonrası `docker compose up -d
  --build api consumer` ile güncellenir.

---

## Aşama 15 — Yüz tanıma, bilinen kişi ve Kur/Bırak (2026-12-01)

Plan `docs/ASAMA15_PLAN.md`. Ham sonuçlar `logs/face15.json`,
`logs/face15.log`, `logs/perf15.jsonl`, `logs/face15_e2e.log` (git dışı).

### Kurallar (v1 `TEZ_KAPSAM.txt` Faz 2)

| Mod | Olaydaki kişiler | Sonuç |
|---|---|---|
| Evde | — | bildirim yok (12.3'ten beri) |
| Koruma | en az biri tanınmayan / belirsiz | bildirim |
| Koruma | **hepsi bilinen** | bildirim bastırılır ("bilinen kisi") |
| Koruma + kritik filtre | — | yalnız FALL / RUN_ZONE bildirilir ("kritik filtre") |

- **Kritik tipler (FALL, RUN_ZONE) bilinen kişide de bildirilir:**
  ailedeki birinin düşmesi tam bildirilmesi gereken olaydır.
- Kişi bilgisi gelmediyse (kanıt yok, yüz yok) bildirim gider: belirsizlikte
  gürültülü taraf seçildi.

### Yazılanlar

- **Model:** OpenCV YuNet (yüz bulma) + SFace (128 boyutlu gömme),
  Apache 2.0; yeni Python paketi yok, iki ONNX (0,2 + 38,7 MB).
  - InsightFace'in ağırlıkları ticari olmayan lisanslı; v1 planındaki Haar
    ise küçük ve profil yüzde zayıf.
  - **Tuzak:** OpenCV bu makinede ASCII olmayan yoldan ("Masaüstü") model
    açamıyor. Görü modelleri bayt olarak yüklüyor; API kapsayıcıda
    `/models`'ten okuyor.
- `vision/source.py`: `Frame.raw`. Yüz tanıma açıkken 0,5 sn'de bir
  küçültülmemiş kare taşınır (16'nın tek küçültmesi çözünürlüğü atıyordu);
  tamponda ham kare yok.
- `vision/face.py` (yeni):
  - `FaceEngine`, `FaceTracker`: iz başına en iyi 5 gömme, kalite = yüz px
    × keskinlik × cephe.
  - Ayrı iş parçacığı, sınırlı kuyruk.
  - Eşikler: `match` 0,40 ve üstü "bilinen", 0,30 ve üstü "belirsiz",
    altı "tanınmayan"; 40 px'ten küçük yüz tanınmayan sayılır.
- Görüde galeri 30 sn'de bir `GET /api/persons/embeddings`'ten çekilir.
  Kanıta `persons` yazılır; `--faces` bayrağı yüz modelleri varsa
  `run_pilot_cameras`'ta açılır.
- **API:**
  - Tablolar `known_persons` (rıza CHECK) ve `face_embeddings` (kişi
    silinince CASCADE).
  - `evidence.persons` ve `events.persons`.
  - `detection_settings.critical_only`.
  - `/api/persons` uçları: liste / kayıt (multipart, 1–5 fotoğraf, rıza
    zorunlu, tek yüz, ≥ 80 px) / silme / gömmeler.
  - Fotoğraf saklanmaz; kayıt ve silme `audit_log`'a.
- **Bildirim:** `suppress_reason`, Kur/Bırak'tan sonra ve 14.5
  doğrulamasından önce çalışır (bastırılacak olay için Gemini kotası
  harcanmaz). Kişi bilgisi bekleme döngüsü yalnız kayıtlı kişi varken
  çalışır; yoksa her bildirim 5 sn gecikirdi.
- **Panel:** "Kişiler" sayfası (KVKK notu, rıza kutusu); Ayarlar'da
  "Kritik filtre"; olay ayrıntısında "Kişiler" satırı (`textContent`).
  CSV'ye `kisiler` sütunu.
- **Testler:** `test_asama15_yuz.py` (26), `_kisi.py` (23), `_olcum.py`
  (5).

### Mevcut kliplerle ölçüm

**1. Yüz bulunabilirliği** (`eval/face_eval.py --every 5`, 5 karede bir):

| veri | klip | örneklenen kare | yüzlü kare | yüz px min / medyan / p90 |
|---|---|---|---|---|
| pilot | 6 | 716 | 140 | 10 / 55 / 157 |
| BIT-Interaction (640x480) | 60 | 779 | 144 | 9 / 11 / 16 |
| CASIA (320x240) | 10 | 397 | 0 | — |
| URFD | 10 | 376 | 42 | 11 / 14 / 17 |

**Tipik gözetim açısında yüz 9–17 px**, 40 px kapısının çok altında: yüz
tanıma yalnız yakın kamerada (kapı girişi gibi) işe yarar. Uzak kamerada
herkes "tanınmayan" olur ve bildirim gider. v1'in "uzak yüzde tanıma
düşer" sınırının sayısı budur.

**2. Doğal boyutta kosinüs** (yüz ≥ 40 px):
- Aynı kişi: 310 çift, medyan 0,435, p5 0,220.
- Farklı kişi: 300 çift, p95 0,142, p99 0,197, en yüksek 0,225.
- **Farklı kişi çiftleri yalnız 2–3 oyuncudan** (`fall_01`, `mixed_01`);
  BIT'te aynı karedeki iki kişi var ama yüzleri 16 px.

**3. Boyut taraması** (doğal yüz ≥ 60 px küçültülerek, 57 sorgu; yalnız
aynı kişi):

| yüz px | yüz bulma | 0,40'ta doğru tanıma | 0,30'da |
|---|---|---|---|
| 20 | 0,25 | 0,36 | 0,79 |
| 30 | 0,65 | 0,76 | 1,00 |
| 40 | 0,86 | 0,76 | 0,96 |
| 50 | 0,88 | 0,80 | 0,98 |
| 60 | 0,96 | 0,75 | 1,00 |
| 80 | 0,96 | 0,84 | 1,00 |

**Eşik değiştirilmedi** ("bilinen" 0,40, "belirsiz" 0,30):
- Plan kuralı "bilinen" için en büyük (p99, 0,40) = 0,40 veriyor.
- "Belirsiz" için kural p95 = 0,14 verirdi. Bu 2–3 kimlikten gelen bir
  yüzdelik; "belirsiz" bildirimde tanınmayan gibi işlediği için yalnız
  etiketi etkiler. 0,30'da bırakıldı (plandan sapma).
- Yabancıyı bilinen saymak (bildirim bastırılır) tanıyamamaktan (bildirim
  gider) pahalı; eşik bu yönde tutucu.

**4. Uçtan uca duman** (tam yığın, worktree API 8011'de, kayıt +
`fall_01, zone_01` görü):
- API canlı veritabanında beklendiği gibi:
  - rıza yok → 422;
  - yüzsüz fotoğraf → 422;
  - geçerli + yüzsüz → 201, 1 gömme;
  - gömme ucu 128 boyut;
  - silme → gömmeler 2 → 0;
  - audit kayıt / silme satırları var.
- Görü galeriyi çekti; 7 kanıtın 7'sinde `persons` yazıldı.
- **Kayıtlı `fall_01` kişisi tanınmadı:** iz yüzleri 52–55 px, kayıt
  fotoğrafıyla kosinüs 0,18–0,24, durum "tanınmayan".
  - Kayıt videodan, hareket hâlindeki tek kareyle (81 px) yapıldı. Aynı
    kişi dağılımının alt ucu (p5 0,22).
  - 2 kat büyütülmüş karede YuNet yüzü hiç bulmadı (API ve görü).
  - Sonuç: kayıt fotoğrafı iyi, cepheden ve büyük olmalı. Gerçek gönüllü
    kaydıyla ölçülecek.
- Duman bittikten sonra deneme kişileri silindi.

**5. FPS etkisi** (3 kamera, tam yığın, TensorRT, `K0` kapalı / `K1` açık):

| koşu | K0₁ | K1₁ | K1₂ | K0₂ |
|---|---|---|---|---|
| toplam FPS | 46,2 | 45,8 | 45,7 | 51,1 |
| görü süreci CPU (çekirdek) | 1,23 | 1,26 | 1,26 | 1,22 |
| dedektör ms | 9,5 | 9,6 | 9,5 | 8,5 |

- Nöbetçi +%10,6: seri sınırda geçersiz. K0₂'de GPU daha yüksek saatte
  (1665 MHz, diğerleri 1413–1560) ve dedektör 1 ms hızlı; dedektör yüz
  hattından etkilenmez.
- Temiz komşu çift K0₁ → K1₁: −0,4 FPS (−%0,9); CPU +0,03 çekirdek.
- Yüz işi kuyruktan düşmedi (0).
- Koşu başına ~360 deneme, %94'ünde yüz yok (`zone_01`, `police_run`).
- **Ölçülebilir etkisi yok;** ikinci çift makine kaymasıyla karıştı.

### Veri bekliyor (14B'den sonra)

- Gönüllülerle 1–10 m mesafe taraması: yüz px → doğru eşleşme.
- Yabancıyı bilinen sayma oranı ve gerçek eşik.
- ReID aynı / farklı kişi dağılımı gerçek kamerada (ham kare kırpımı o
  zaman eklenecek).

### Sınırlar

- Canlılık denetimi yok: basılı fotoğrafla "bilinen" görünmek mümkün.
- Arkadan / profil / maskeli yüz → tanınmayan → bildirim gider.
- Bastırma yolu canlıda koşmadı (kameralar "evde"); birim testleriyle
  sınandı.

---

## Aşama 17 — Kamera geometrisi (2026-12-01)

Plan `docs/ASAMA17_PLAN.md` (§0 ön inceleme). Ham sonuçlar
`logs/geo17.json`, `logs/geo17.log` (git dışı).

### Ön inceleme

`zone_01` otomatik takipli bir PTZ kamera kaydı:
- 0–22 sn: ev konumu.
- ~23–51 sn: kişiyi izleyerek dışarı döner.
- ~52 sn'de ev konumuna geri gelir.

Soru "kamera dönüyor mu" değil, "bölgelerin çizildiği görünümde mi".
Ardışık kare faz korelasyonu gece görüntüsünde ayırmadı: sabit kısım p95
0,124, hareketli 0,120 genişlik/sn. Referansa kişi maskeli NCC ayırdı.
Ayrıntı plan §0.

### Yazılanlar

- **`vision/stages/camera_guard.py`:**
  - 64x36 gri, kişi kutuları maskeli, referansa NCC, 0,5 sn'de bir.
  - Benzerlik < 0,5 kesintisiz 1 sn → "dışarıda"; ≥ 0,7 kesintisiz 1 sn →
    "evde".
  - Referans evdeyken yavaşça güncellenir (ışık kayması); bölgeler
    değişince yeniden alınır.
- **`RuleEngine.zones_suspended`:** dışarıdayken ZONE_VIOLATION,
  LOITERING ve WRONG_DIRECTION üretilmez, RUN → RUN_ZONE yükseltmesi
  yapılmaz. Geçişte oyalanma ve yön durumları sıfırlanır. FALL, RUN ve
  FIGHT etkilenmez.
- **Koruma yalnız `cameras.motion_guard` işaretli kamerada** (panelde
  "Hareketli kamera (PTZ)") ya da `--camera-guard` ile.
  - Sağlık belgesinde `konum` ve `konum_ncc`.
  - Panelde "BÖLGELER ASKIDA" rozeti.
- **`vision/stages/ground.py`:** 4 nokta homografi, ayak noktasının dünya
  konumu, `ground_speed` (1 sn pencere).
  - RUN'a üçüncü yol: son 1 sn'nin ≥ %60'ında ≥ 2,5 m/s.
  - Kalibrasyon yoksa davranış birebir aynı.
- **API:** `GET/PUT /api/cameras/{id}/geometry`. Doğrulama: 4 nokta,
  doğrusal olmayan üçlüler, sonlu sayılar. Değişiklik `audit_log`'a.
- **Panel:** Bölgeler sayfasında "Zemin kalibrasyonu" kipi (4 tıklama +
  metre) ve PTZ anahtarı. Tarayıcıda denenmedi; kaynak ve derleme
  testleri var.
- **Testler:** `test_asama17_guard.py` (6), `_ground.py` (5), `_api.py`
  (14), `_olcum.py` (7).
- **Ölçüm aracı:** `eval/geometry_eval.py`.

### Ölçüm (pilot klipler, TensorRT, TCN hakemli hat; koruma kapalı / açık)

**Koruma zaman çizelgesi:**

| klip | dışarıda (sn) | geçiş | en düşük NCC (saniye başına, kabaca) |
|---|---|---|---|
| `fall_01` (sabit) | 0 | 0 | 0,7 (düşme anı) |
| `normal_01` (sabit) | 0 | 0 | 0,8 |
| `police_run` (sabit) | 0 | 0 | 0,9 |
| `run_01` (elde, takip) | 0 | 0 | 0,7 (yol / ağaç arka planı benzer kalıyor) |
| `mixed_01` (takip + yakınlaşma) | 12,8 | 2 | 0,2 |
| `zone_01` (PTZ) | 27,6 | 1 | 23–51 sn arası 0,2 ve altı |

**`zone_01` bölümleri** (aday sayısı, koruma kapalı → açık):

| bölüm | ZONE_VIOLATION | RUN_ZONE | LOITERING | RUN | bölge tipi toplam |
|---|---|---|---|---|---|
| ev₁ 0–23 sn | 227 → 227 | 2 → 2 | 0 → 0 | 26 → 26 | **229 → 229** |
| dışarı 23–52 sn | 430 → 37 | 13 → 0 | 1 → 0 | 0 → 13 | **444 → 37** |
| ev₂ 52 sn–son | 49 → 49 | 0 → 0 | 0 → 0 | 0 → 0 | **49 → 49** |

- **Dışarıda kalan 37 aday 23,48–24,92 sn arasında:** hareketin ilk
  ~1,5 sn'si, yani korumanın tepki süresi (1 sn kararlılık + 0,5 sn
  örnekleme). 25 sn'den sonra bölge adayı 0.
  - Yol haritasının "0" kabulü harfiyen sağlanmadı.
  - Kararlılık şartı kısaltılmadı: kısa tutulursa sabit kamerada kişi
    geçişi gibi anlık düşüşler bölgeleri susturabilir (`fall_01` düşme
    anında 0,54'e iniyor).
- Ev konumundaki sayılar birebir aynı.
- Diğer kliplerde toplam aday birebir aynı. `mixed_01`'de bölge yok,
  koruma "dışarıda" olsa da aday değişmedi.
- **Dışarıdaki 13 RUN:** koruma kapalıyken RUN_ZONE'a yükseltiliyordu;
  aynı 13 aday. 34,8–37,2 sn: PTZ kişiyi takip ediyor, kişi yürüyor.
  Kameranın kendi hareketi görüntü hızını şişiriyor (açık soru).
- **Maliyet:** `CameraGuard.update` ölçüm yapılan çağrıda medyan
  0,46–1,09 ms, p95 ≤ 1,23 ms (saniyede 2 kez); diğer çağrılarda
  0,002 ms.

### Veri bekliyor

- Derinlik yönündeki koşuda RUN duyarlılığı. Çekimde zemin bantla
  işaretlenecek (`docs/ASAMA14_PLAN.md` §1.2 ek istekler).
- Gece / gündüz geçişinde koruma davranışı (24 sa koşu, 18). Bu yüzden
  koruma sabit kamerada kapalı.

---

## Aşama 14B — çekim yerine açık veri (2026-12-28)

Kullanıcı çekim yapamıyor. Bekleyen ölçümler açık veri kümeleriyle
yapılır. Klipler ve üretilen etiketler depo dışında, `D:/veri/anomali`
altında (OneDrive binlerce kareyi eşitlemesin); depoda yalnız dönüştürücü
var: `eval/open_data.py`.

| küme | klip | etiketli olay | ne ölçülür | lisans |
|---|---|---|---|---|
| CAVIAR koridor | 52 | 17 oyalanma | LOITERING duyarlılığı (ilk kez) | CC BY-SA |
| CAVIAR lobi | 27 | 2 kavga, 7 koşu, 3 oyalanma | yalnız tepeden bakış sınırı, ayrı raporlanır | CC BY-SA |
| BEHAVE | 8 | 6 kavga, 5 koşu | FIGHT, RUN; zemin kalibrasyonu (17) | araştırmaya serbest, atıf şart |
| GMDCSA-24 | 160 | 79 düşme, 81 günlük hareket | FALL; karanlık (46 klip); TCN ince ayarı | CC BY 4.0 |
| ChokePoint P1E_S1, S2 | 25 kişi | kimlik | yüz eşiği, yabancıyı bilinen sayma, ReID (15) | CC BY-NC 4.0 |

B0 ve B1'de bu kümelerin hiçbiri TCN eğitiminde kullanılmadı; B2'de
GMDCSA-24 kişi 1–2 ve koridorun yarısı eğitime girdi.

**Etiket kararları**
- LOITERING etiketi CAVIAR'ın elle çizilmiş kutularından türetilir; tanım
  kuralınkiyle aynıdır (kendi boyu kadar alanda ≥ 30 sn). Ölçülen, tespit
  ve takibin bunu yakalayıp yakalamadığıdır; 30 sn'nin doğruluğu değil.
- BEHAVE aynı olayı grup başına ayrı satırda yazıyor (18 kavga satırı);
  zamanda birleştirilince 6 kavga, 5 koşu kalıyor.
- BEHAVE'de uzun duran gruplar etiketsiz; LOITERING orada puanlanmaz
  (`score_types`).
- GMDCSA-24 etiketi klip düzeyinde: FALL olayı klibin tamamı.

**Eğitim / test ayrımı (sonuçlar görülmeden sabitlendi):** ince ayar
yalnız GMDCSA-24'ün 1. ve 2. kişileriyle; 3. ve 4. kişiler, CAVIAR ve
BEHAVE yalnız test. **B2'de değişti:** koridor senaryolarının yarısı
eğitime alındı (gerekçe B2'de).

**Karşılanmayanlar**
- 13.4 "kalkamadı" kararı (25 sn yerde kalma): CAVIAR'da en uzunu ~17 sn,
  GMDCSA-24 klipleri 2–14 sn. Açık.
- Gerçek kamera önünde alarm gecikmesi, gerçek ağda RTSP kopması.
- Yüz için metre cinsinden mesafe; rapor yüz piksel boyuna göre.
- CAVIAR lobi kamerası neredeyse tepeden bakıyor; gövde eğimine dayanan
  FALL kuralı orada anlamlı değil.

### B0 — bugünkü sistem (2026-12-28)

TCN açık, CLAHE açık, değişiklik yok. Çıktı `logs/open_gmdcsa_b0.json`,
`logs/open_koridor_b0.json`, `logs/open_behave_b0.json` (git dışı).

**Düşme (GMDCSA-24, klip düzeyi):**

| | yakalanan düşme | yanlış alarm veren günlük klip |
|---|---|---|
| hepsi | 58 / 79 (0,73) | 28 / 81 (0,35) |
| aydınlık | 37 / 45 (0,82) | 14 / 35 (0,40) |
| karanlık | 9 / 16 (0,56) | 11 / 30 (0,37) |

34 klipte ışık bilgisi yok. 12 günlük klipte RUN adayı çıktı.

**Oyalanma (CAVIAR koridor, 17 olay):** kural 4 / 17; Spark süzgecinden
sonra **0 / 17**.
- **Hata — LOITERING canlıda olaya dönüşemez.** Kural iz başına 10 sn'de
  bir aday üretir (`RETRIGGER_SEC`); Spark oturum boşluğu 3 sn, en az 2
  aday ve 2 sn ister. Her oturum tek adayla kapanır ve elenir. Elde
  olumlu örnek olmadığı için bugüne kadar görülmedi.
- Kuralın kaçırdığı 13 olayın nedeni (iz kopması?) incelenmedi.

**Kavga ve koşu (BEHAVE, etiketli 6 klip, 35,4 dk):** FIGHT 6 / 6, RUN
5 / 5 yakalandı. Bu duyarlılık olduğu gibi alınmamalı: yanlış FIGHT adayı
sürenin ~%24'ünde (514 sn) var, bir kısmı rastlantıyla örtüşür. Yanlış RUN
316 sn, yanlış FALL 221 sn. İki klip (24300, 67210) etiketsiz, puan dışı;
ötekilerde etiket karelerin %6–97'sini kapsıyor.

**Yanlış alarm — asıl sorun.** CAVIAR koridor sıradan alışveriş merkezi
görüntüsü (48,3 dk); süzgeçten önce 3 sn arayla ayrılan yanlış aday kümesi:
FALL 64, FIGHT 62, RUN 68. FIGHT adaylarının tamamı, FALL'ın %94'ü TCN'den;
RUN'ın çoğu kuraldan. Süzgeç bunların çoğunu elemiyor.

### B1 — oyalanma düzeltmesi ve hareket şartı (2026-12-28)

Bütün kliplerin izleri bir kez çıkarıldı (`D:/veri/anomali/izler`); kural ve
model GPU'da video işlemeden yeniden oynatılıyor. 5 koridor klibinde aday
sayıları B0 ile birebir aynı çıktı. Betikler ve ara çıktılar
`D:/veri/anomali/b1` (git dışı).

**Oyalanma (`vision/rules/loiter.py`).** Kural 30. saniyeden sonra
kesintisiz aday üretir. Koridorda süzgeçten sonra 0 / 17 → **3 / 17**
(süzgeçten önce 4 / 17). Diziyi olay başına kesen kısım B2'de ortak
sınırlayıcıya taşındı.

Kalan kaçırmaların başlıca nedeni tespit: 80–110 px boyundaki kişiler
karelerin çoğunda bulunamıyor (bazılarında hiç), 150 px üstündekiler
%96–100 bulunuyor. İkinci neden kimlik kopması: 30 sn'yi tek kimlikle
tamamlayan iz az. Kaynak 384×288; yüksek çözünürlüklü kamerada durum
ölçülmedi.

**Yanlış alarmın nedeni.** Kişi boyu değil: yanlış FIGHT ve RUN her boyda
benzer oranda, FALL 90–120 px'te biraz fazla. Model ayakta duran
insanlara ortanca 0,92 güvenle FALL, 0,96 ile FIGHT diyor; güven eşiği
ayırmaz. FALL için bir neden bulundu: CASIA düşme kliplerinin tamamı,
yürüyüş kısmı dahil, FALL etiketli. Yandan çekilen kliplerde kişi iz
boyunca hiç alçalmıyor, model yine de iz başlar başlamaz FALL diyor.

**Hareket şartı (`vision/rules/arbiter.py`, `moved`).** Model tek
başınaysa penceredeki hareket de aranır: FALL için aşağı hız ≥ 0,4 boy/sn,
RUN ve FIGHT için uzuv hızı (%90'lık) ≥ 0,4 boy/sn. Kural adaylarına
dokunulmaz. Eşikler eğitim izlerinde ve GMDCSA-24 kişi 1–2'de seçildi.

Spark süzgecinden sonra:

| | önce | sonra |
|---|---|---|
| düşme, kişi 3–4 (test) | 28 / 38 | 27 / 38 |
| günlük klipte yanlış FALL, kişi 3–4 (test) | 13 / 42 | 5 / 42 |
| düşme, kişi 1–2 (ayar) | 29 / 41 | 29 / 41 |
| günlük klipte yanlış FALL, kişi 1–2 (ayar) | 13 / 39 | 4 / 39 |
| ayrılmış klipler: FALL / RUN / FIGHT | 8/14, 13/29, 15/54 | 6/14, 13/29, 15/54 |
| koridor, 48 dk normal: yanlış FALL / RUN / FIGHT (sn) | 180 / 167 / 288 | 11 / 130 / 204 |
| BEHAVE: yakalanan RUN / FIGHT | 5/5, 6/6 | 5/5, 6/6 |
| BEHAVE, 35 dk: yanlış FALL / RUN / FIGHT (sn) | 212 / 290 / 487 | 35 / 246 / 195 |

- Kaybolan üç düşmenin her birinde yalnız 2 aday vardı ve aşağı hız yoktu
  (≤ 0,16). `s3_fall_16`'da kişi yatay görünüyor, yani bu gerçek bir kayıp.
- Test kümelerine tek kez bakılmadı: önce "gövde eğimi ≥ 55°" şartı
  denendi ve onlarda da ölçüldü; eğitim izlerinde açılı kameradaki
  düşmeleri elediği için bırakıldı. Son eşikler test kümelerine
  bakılmadan seçildi, ama ölçüt seçimi tümüyle kör değil.
- Yanlış FIGHT hâlâ yüksek ve kalan yanlış RUN'ın çoğu kuraldan geliyor:
  eğitim izlerindeki 480 NORMAL klibin 85'inde RUN çıkıyor (yürüyüş).

### B2 — geç alarm, koşu eşiği, yeniden eğitim (2026-12-28)

**Geç alarm (`vision/publish.py`, `EventLimiter`).** Spark oturumu append
kipinde ancak 3 sn sessizlikten sonra yayınlanır. Kesintisiz aday üreten
her olayda (bölgede duran kişi, uzun kavga) alarm olay bitince geliyordu.
Artık iz ve tip başına ilk 3 sn'lik aday Kafka'ya ve kanıta gider, olay
sürdükçe susulur, 60 sn'de bir yinelenir. Canlı panel etiketleri ve düşme
sonrası izleme kesilmemiş adayları görür.

- `zone_01`, gerçek görü hattı: bölge olayının oturumu 47,1 → **22,4 sn**'de
  kapanıyor (kişi 14,4. sn'de giriyor); öbür üç olay aynı.
- Kayda geçen süre uzun olayda en az süredir; rapor metni "en az" der.
- Panelden 3 sn'den büyük `spark_min_sec` girilirse 3 sn sayılır, yoksa
  hiçbir olay geçemezdi.
- **Canlı deneme** (2026-12-28; `zone_01` gerçek hızda, Kafka + Spark).
  Olayın yayınlandığı an, klip saniyesi:

  | olay | sınırlayıcı kapalı | sınırlayıcı açık |
  |---|---|---|
  | bölge ihlali (kişi 14,4–42,1 sn içeride) | 50,2 | **24,6** |
  | bölgede koşu (34,4–40,5 sn) | 48,2 | 45,1 |
  | koşu (11,6–12,8 sn) | 20,3 | 20,6 |
  | ikinci kişinin bölge ihlali | 62,8 | 62,1 |

  Alarm artık kişi içerideyken geliyor; girişten ~10 sn sonra (3 sn aday,
  3 sn oturum boşluğu, gerisi su işareti ve Spark tetiklemesi).
- Yığın yeni derlenmişken yapılan ilk koşuda 145 kare düştü; koşu 12,6.
  saniyede görüldü ve 1 sn'lik süre şartını doldurmadığı için olay olmadı.
  Makine sakinken (10–17 düşen kare) geldi. Yük altında kısa koşu kaçabilir.
- Göç API açılışında uygulandı: kayıtlı iki ayar satırı ve sütun
  varsayılanı 1,50.
- Aynı turda bulunan eski hata: `/api/health/cameras`, `ts` alanı sayı olan
  Ağustos'tan kalma bir `camera_health` belgesi yüzünden çöküyordu. TTL
  yalnız tarih alanını siler; kameralar 7 günden uzun kapalı kalınca en
  yeni belge o kalıyordu. Artık atlanıyor (`api/routers/health.py`).
- Testler, veritabanları açıkken: 700 geçti, 2 atlandı.

**Koşu eşiği.** `run_gait_speed` 1,20 → **1,50**. Eğitim tarafındaki 595
klipte yürüyüşte yanlış RUN 84 → 49 klip, yakalanan koşu 47 → 46. 1,80
yanlışı 14'e indiriyor ama `run_01`'i neredeyse kaçırıyor. Var olan
veritabanı API açılışında güncellenir (`api/db/migrate.py`).

**Yeniden eğitim (`eval/open_train.py`).** Kademeli; her satır 3 farklı
başlangıcın ortalaması, koşu eşiği 1,50, hareket şartı açık, Spark
süzgecinden sonra. Koridor sütunları yalnız test yarısı (13 senaryo).

| eğitim kümesi | düşme, kişi 3–4 | yanlış FALL, kişi 3–4 | koridor yanlış FALL / RUN / FIGHT (sn) | BEHAVE yanlış FALL / RUN / FIGHT (sn) |
|---|---|---|---|---|
| E0: eski küme | 26,3 / 38 | 7,7 / 42 | 11 / 40 / 71 | 38 / 126 / 207 |
| E1: etiket düzeltmesi | 29,0 / 38 | 9,7 / 42 | 16 / 41 / 84 | 9 / 134 / 245 |
| E2: + GMDCSA-24 kişi 1–2 | 29,3 / 38 | 8,3 / 42 | 26 / 44 / 72 | 15 / 131 / 243 |
| **E3: + koridorun yarısı** | **31,3 / 38** | 7,0 / 42 | **4 / 11 / 12** | 21 / 130 / 174 |

- E1: CASIA düşme kliplerinde düşme anı izden türetildi, öncesi NORMAL.
  Yandan kameradaki 11 klibin hiçbirinde kişi izde alçalmıyor.
- E2: E1 + GMDCSA-24 kişi 1–2. E3: E2 + koridor senaryolarının yarısı
  NORMAL. Etiket düzeltmesi tek başına yanlış kavgayı azaltmadı; azaltan
  sıradan kalabalık görüntüsü oldu.
- BEHAVE'de RUN 5 / 5; FIGHT ortalama 5,7 / 6 (E0 ve E3 aynı).
- Ayrılmış eski klipler (FALL 14, RUN 29, FIGHT 54): 6 / 13 / 14,3 →
  5,7 / 13 / 14,3.

**Ayrım değişikliği.** B0'dan önce "CAVIAR yalnız test" denmişti. Yanlış
FIGHT için ev içi olumsuz örnek yetmeyince koridor senaryoları ikiye
bölündü (ada göre bir atlayarak; aynı sahnenin iki kamerası aynı tarafta).
Koridor sonucu bu yüzden aynı kameranın başka sahneleri için geçerlidir;
görülmemiş kamera için BEHAVE'e bakılmalı. Orada yanlış FIGHT hâlâ yüksek
(35 dakikada ~200 sn).

**Son model:** E3 kümesi depodaki betikle baştan kuruldu, varsayılan başlangıçla
eğitildi (başlangıç test sonucuna bakılarak seçilmedi). Ağırlık git dışı;
yedeği `D:/veri/anomali/egitim`, önceki model oradaki `eski_model` klasöründe.

| | önceki model, eşik 1,20 | son model, eşik 1,50 |
|---|---|---|
| düşme, kişi 3–4 | 27 / 38 | 31 / 38 |
| yanlış FALL, kişi 3–4 | 5 / 42 | 8 / 42 |
| koridor yanlış FALL / RUN / FIGHT (sn) | 7 / 59 / 90 | 3 / 14 / 16 |
| BEHAVE yanlış FALL / RUN / FIGHT (sn) | 35 / 246 / 196 | 8 / 125 / 202 |
| BEHAVE yakalanan RUN / FIGHT | 5/5, 6/6 | 5/5, 6/6 |
| ayrılmış klipler FALL / RUN / FIGHT | 6/14, 13/29, 14/54 | 6/14, 13/29, 15/54 |

- Günlük harekette yanlış FALL 5'ten 8'e çıktı; önceki kümenin 3
  başlangıçlı ortalaması 7,7 olduğu için fark başlangıç şansı içinde.
- Görülmemiş kamerada (BEHAVE) yanlış FIGHT **azalmadı**. 3 başlangıçlı E3
  ortalaması 174, aralığı 141–214 sn. E3'ün tek başlangıcında incelenen
  168 sn'nin 55'i birlikte duran ya da yürüyen grupta, 97'si etiketsiz
  anda, 14'ü gerçek kavganın 10 sn yakınında.
- `run_01` (koşu) 2,2. sn'de, `fall_01` (düşme) 5,8. sn'de yakalanıyor;
  `normal_01` sessiz. `mixed_01`'deki koşu önceden de kaçıyordu, hâlâ
  kaçıyor.

### B3 — yanlış kavga alarmı (2026-12-28)

Model tek başına FIGHT derken artık penceredeki uzuv hızı (%90'lık) en az
**0,8** boy/sn olmalı; önce 0,4'tü (`vision/rules/arbiter.py`,
`MODEL_MIN_LIMB`). RUN 0,4'te kaldı. Kuralın kendi FIGHT adayları
etkilenmez.

| | eşik 0,4 | eşik 0,8 |
|---|---|---|
| BEHAVE yanlış FIGHT, son model (35 dakika) | 202 sn | **116 sn** |
| aynı, 3 başlangıcın ortalaması | 174 sn | 98 sn |
| BEHAVE yanlış FIGHT olayı (gerçek karar kodu) | 74 | **46** |
| koridor test yarısı yanlış FIGHT, son model | 16 sn | 7 sn |
| BEHAVE yakalanan kavga | 6 / 6 | 6 / 6 |
| ayrılmış klip, yakalanan kavga | 15 / 54 | 15 / 54 |

**Seçim.** BEHAVE'e bakılmadan yapıldı: yanlış alarm koridorun eğitim
yarısında, onu görmemiş E2 modeliyle; yakalama ayrılmış kliplerde ve
eğitimden tümüyle çıkarılan iki kümede (UT-Interaction, BIT-Interaction).
Dışarıda bırakılan kümede yakalanan kavga / koridorda yanlış saniye:

| koşul | UT, 60 kavga | BIT, 150 kavga | koridor A, E2 ort. (sn) |
|---|---|---|---|
| önceki (güven 0,60, uzuv 0,4) | 26 | 21 | 57 |
| güven 0,95 | 8 | 13 | 24 |
| **uzuv 0,8** | 26 | 13 | 25 |
| eşin de son 1 sn'de FIGHT olasılığı ≥ 0,35 | 10 | 10 | 25 |

- Güven eşiğini yükseltmek ayrılmış kliplerde bedelsiz görünüyordu
  (15 / 54 değişmedi); o klipler eğitimle aynı kümelerden geldiği için.
  Görülmemiş kümede (UT) yakalanan 26 kavgadan 18'ini düşürüyor. Bu yüzden elendi.
- Modelden bağımsız ölçüm: kavga kliplerinin UT'de %100'ü, BIT'te %93'ü
  0,8'i aşıyor; koridorda yakın duran pencerelerin %20'si.
- Bedel: BIT'te 21 → 13. Klipler ~2 sn; olay için gereken iki aday
  pencereye sığmıyor. BIT'te model kavgayı zaten tokalaşma ve sarılmadan
  ayırmıyor (21 / 150'ye karşı 19 / 166).

**Kalan sorun eşik değil, veri.** Görülmemiş kümede model yakın teması
kavga sanıyor (UT'de 26 / 60 kavga, 14 / 60 tokalaşma vb.). BEHAVE'de hâlâ
dakikada ~1,3 yanlış kavga olayı var. Kavga eğitim klipleri kurgu ve tek
sahneli; gerçek güvenlik kamerası kavgası gerekiyor. Aday: Surveillance
Camera Fight Dataset (300 klip, 84 MB, MIT; Aktı ve ark., 2019).

- Testler, veritabanları açıkken: 700 geçti, 2 atlandı.

### B4 — kavga için çift modeli (2026-12-28)

**Veri eklemek yetmedi.** Surveillance Camera Fight Dataset (300 klip, 45
kaynak video, MIT) indirildi (`D:/veri/anomali/survfight`). Bölme kaynak
videoya göre: 102 + 105 klip eğitim, 48 + 45 klip test. TCN'e eklenince
(3 başlangıç ortalaması) fark şans payında kaldı:

| | eklenmeden | eklenince |
|---|---|---|
| test klibi, kavga / yanlış | 12,7 / 48, 4,7 / 45 | 14,3 / 48, 4,3 / 45 |
| BEHAVE yanlış FIGHT | 98 sn | 119 sn |
| koridor test yarısı yanlış FIGHT | 3 sn | 9 sn |

TCN bu yüzden değiştirilmedi. B3'teki "kalan sorun veri" tahmini yanlıştı.

**Neden.** TCN tek kişinin iskeletini görüyor, karşısındakini görmüyor.
Ayrıca 2 sn kesintisiz iz istiyor; kavgada iz kopuyor (102 eğitim klibinin
81'inde yakın ve hareketli çift var, pencere yalnız 59'unda kuruluyor).

**Çözüm.** `models/pair.py`: yakın her çiftin son 1 sn'si 21 ortak
öznitelikle özetlenir (mesafe ve değişimi, bileğin karşıdakinin gövdesine
uzaklığı ve hızı, iki kişinin uzuv hızı...), 5 küçük ağın ortalaması
puanlar. Eğitim: `python -m eval.pair_train` (~1 dk). Ağırlık
(`models/pair.pt`, git dışı) varsa FIGHT kararı onundur ve aday iki izi de
taşır; yoksa karar TCN'de kalır. FALL ve RUN değişmedi.

Kümenin tamamı eğitimden çıkarılınca klip düzeyinde ayırma (AUC, 0,5 =
rastgele): UT 0,73 → **0,84**, BIT 0,52 → **0,74**, güvenlik kamerası
kümesi 0,59 → **0,67**.

Aynı durumda olay düzeyi, eşik 0,8 (25 kare/sn):

| dışarıda bırakılan | TCN: kavga / yanlış | çift modeli: kavga / yanlış |
|---|---|---|
| UT | 26 / 60, 14 / 60 | 55 / 60, 33 / 60 |
| BIT | 13 / 150, 14 / 166 | 59 / 150, 18 / 166 |
| koridor A | 25 sn (E2 ort.) | 24 sn |

Görülmemiş test (BEHAVE, 35 dakika, 6 kavga; gerçek karar kodu):

| | TCN | çift modeli |
|---|---|---|
| 25 kare/sn | 6 / 6, yanlış 46 olay (114 sn) | 6 / 6, **16 olay (41 sn)** |
| 12,5 kare/sn | 5 / 6, 40 olay (95 sn) | 6 / 6, **6 olay (19 sn)** |
| 5 kare/sn | 6 / 6, 39 olay (95 sn) | 5 / 6, **2 olay (9 sn)** |

- Eşik (0,8) dışarıda bırakılan kümelerde seçildi, BEHAVE'e göre
  değiştirilmedi. Düşük kare hızlı kopyalar BEHAVE'de 5 kare/sn'de 2 / 6
  görülünce eklendi; yani BEHAVE bu karar için kör değil.
- Yakın temas hâlâ zor: UT'de itme / yumruk dışındaki 60 klibin (tokalaşma,
  sarılma, işaret etme) 33'ünde yanlış alarm var, TCN'de 14'tü.
- Güvenlik kamerası kümesi tümüyle dışarıdayken 150 kavganın 27'si olay
  oluyor. Klipler 2 sn, olay şartı bunların çoğuna sığmıyor; gerçek
  kavgada oran ölçülmedi.
- Yük: model koşusu başına ortanca ~2 ms, kalabalıkta %95'lik ~15 ms;
  saniyede 5 koşu. Pilot kliplerde kare hızı 34–44.
- Testler, veritabanları açıkken: 713 geçti, 2 atlandı.

### B5 — kamera koruması hatası ve yanlış koşu alarmı (2026-12-28)

**Kamera koruması gerçek programda çalışmıyordu (17'den beri).** Bölgeleri
askıya alan kod bölge listesini yeniliyor, boru hattı bunu "bölgeler
değişti" sayıp referansı yeni görünümden alıyordu. Koruma her seferinde
bir kare sürüyordu: `zone_01`'de 27 sn yerine 8 tek kare. 17'deki ölçüm
bunu göremedi, çünkü `eval/geometry_eval.py` boru hattını değil kendi
döngüsünü koşuyor; o tablo korumanın kendisi için doğru. Düzeltildi
(`vision/rules/engine.py`), boru hattı adımını koşan test eklendi. Şimdi
25,0–52,5 sn kesintisiz "dışarıda".

**Kamera dönerken RUN üretilmiyor** (kullanıcı kararı; `settle_runs`,
`vision/camera.py`). `zone_01`'de 34–41 sn arasındaki 21 yanlış aday
kalktı. Bedeli: kamera başka yöne bakarken gerçek koşu da bildirilmez.
Yalnız "Hareketli kamera" anahtarı açık kameralarda geçerli.

**Yanlış koşunun nedeni.** 41 olayın 38'inde kanıt adım hızıydı. Bu
ölçü bileğin görüntüdeki hızı; gövdenin kendi ilerlemesini de içeriyor,
yandan hızlı yürüyen eşiği aşıyordu. Üç değişiklik:

- `run_gait_speed` 1,50 → **1,90** (var olan veritabanı API açılışında
  güncellenir).
- Kamera koşanı takip ederse gövde görüntüde durur ve adım 1,90'a varmaz
  (`run_01` 1,66). Bunu ayak bileğinin **gövdeye göre** hızı yakalar
  (≥ 1,5; `run_01` 2,00, takip edilen yürüyen `zone_01` 0,94).
- Zemin kalibrasyonu varsa 2,0 m/sn altında RUN yok; kural ve model için.

Eşik seçimi, yalnız kural, klip düzeyi (UCF-ARG + CASIA):

| | koşu klibi | yürüyüş vb. klibinde yanlış |
|---|---|---|
| 1,50 | 71 / 104 | 78 / 237 |
| **1,90** | 66 / 104 | **15 / 237** |

BEHAVE, 35 dakika, 5 etiketli koşu; gerçek karar kodu, Spark süzgecinden
sonra:

| | yakalanan | etiketsiz RUN olayı | bunun 2 m/sn altı |
|---|---|---|---|
| önce | 5 / 5 | 41 (105 sn) | 33 |
| sonra | 5 / 5 | 19 (42 sn) | 13 |
| sonra + zemin kalibrasyonu | 5 / 5 | **9 (20 sn)** | **0** |
| sonra, 5 kare/sn | 5 / 5 | 15 (32 sn) | 8 |
| sonra + zemin, 5 kare/sn | 5 / 5 | 8 (18 sn) | 0 |

- **Kalan 9 olay yanlış alarm değil:** hepsi 2,9–5,0 m/sn. Görüntüden
  bakıldı, koşan kişiler; veri kümesi bu anları etiketlememiş. 2,0–2,5
  m/sn arasında hiç olay yok. Etiketler ölçümde değiştirilmedi.
- Hız, BEHAVE sayfasındaki 8 zemin noktasından (ortalama hata ~0,35 m).
  Kalibrasyon bunların 4'ünü (B, C, D, F) kullanıyor; yani hakem ile ölçü
  aynı kaynaktan, bağımsız olan yalnız gözle bakış.
- 1,90 BEHAVE sonucu bilinerek seçildi; klip tablosu aynı yönü gösteriyor
  ama BEHAVE bu karar için kör değil.
- Koridorda yanlış RUN 7 → 4 olay.
- Modelin tek başına ürettiği RUN'a dokunulmadı (kalibrasyonsuz 6 olay):
  uzuv şartını 0,4 → 0,8 yapmak 3'ünü siliyor ama düşük kare hızında koşu
  kliplerinin %16'sını da eliyor.

**Canlı deneme (Kafka + Spark, veritabanı).** BEHAVE'den 30 sn'lik kesit
(koşu 10,2–13,0 sn, kavga 13,0–22,5 sn): RUN olayı 20,6. sn'de, iki FIGHT
olayı 25,8 ve 26,7. sn'de geldi (B4'ün çift modeli açık). Panelde deneme
olayları 3293–3295; Telegram'a gitmedi (3 skipped).

Testler, veritabanları açıkken: 718 geçti, 2 atlandı.

### B6 — yüz eşiği ve ReID (2026-12-28)

ChokePoint P1E: kapıdan giren 25 kişi, 3 kamera (800x600), aynı gün iki
geçiş. Gerçek hat koşuldu (poz, izleyici, baş kırpımı, yüz modeli; iz
başına 0,5 sn'de bir örnek, en iyi 5'in ortalaması); kişi kimliği kümenin
göz etiketlerinden. Kayıt birinci geçişten, sorgu ikinci geçişten.

**Yüz.** "Yabancı": galeride olmayan birinin kayıtlı biri sayılması; 4
kişilik ev galerisi (rastgele seçimlerle) için:

| kayıt, sorgu | tanınan 0,40 / 0,45 / 0,50 | yabancı 0,40 / 0,45 / 0,50 |
|---|---|---|
| 3 foto, bütün geçiş (75 iz) | 1,00 / 1,00 / 0,99 | %0,7 / %0,45 / 0 |
| 1 foto, bütün geçiş | 1,00 / 1,00 / 0,95 | 0 / 0 / 0 |
| 3 foto, yüz yalnız 40–60 px (57 iz) | **0,81** / 0,67 / 0,54 | %0,4 / 0 / 0 |
| 1 foto, yüz yalnız 40–60 px | **0,65** / 0,49 / 0,46 | 0 / 0 / 0 |
| 3 foto, yüz 20–40 px (15 iz) | 0,40 / 0,33 / 0,20 | 0 / 0 / 0 |

- **Eşikler değişmedi:** "bilinen" 0,40, "belirsiz" 0,30, en küçük yüz
  40 px. 0,45 uzakta tanımayı 14–16 puan düşürüyor, yabancıda kazancı
  0,25 puan. 25 kişilik galeride 0,40'ta yabancı 75 izin 3'ü.
- Hiçbir iz başka bir kayıtlı kişiyle karıştırılmadı (75 / 75).
- **Kayıtta en az 3 fotoğraf öneriliyor:** uzakta 0,65 → 0,81. Panel notu
  eklenmedi (B8).
- Yüzü küçültülmüş kareyle yapılan eski tarama iyimserdi: küçültülmüş 40
  px'te 0,99, gerçekten uzaktaki 40–50 px karede 0,79. Uzak yüz yalnız
  küçük değil, bulanık ve başka açıda.
- Sınır: aynı gün, aynı kapı, aynı ışık. Telefon fotoğrafıyla kayıt ya da
  aylar sonrası ölçülmedi; 15'te `fall_01` kişisi hareketli tek kareyle
  kaydedilince tanınmamıştı (0,18–0,24).

**Görünümle yeniden tanıma (ReID)**, `yolo26s-reid.onnx`, kosinüs:

| | aynı kişi, ortanca | farklı kişi, ortanca | ayırma (AUC) |
|---|---|---|---|
| aynı kamera, sonraki geçiş | 0,72 | 0,54 | 0,77 |
| farklı kamera, aynı geçiş | 0,41 | 0,31 | 0,68 |
| farklı kamera, sonraki geçiş | 0,41 | 0,31 | 0,68 |

- Aynı kamerada 25 kişi arasından doğru kişi ilk sırada: 40 / 75.
- 0,75 eşiği aynı kişinin %40'ını bağlıyor, farklı kişilerin %8'ini de.
- **Hatta bağlanmıyor** (11'in kararı sürüyor). 11'de neden olarak düşük
  çözünürlük gösterilmişti; burada kişi ~360 px yüksek ve kıyafet aynı,
  sonuç yine yetersiz. Kısıt modelin kendisi. Ham kare kırpımı bu yüzden
  eklenmedi (kaynak zaten 0,9 ölçekte kullanılıyor).
- Tekrar gelen kişiyi yüz tanıma bağlıyor; ReID yalnız ardışık karelerde
  izleyicinin işini görüyor.

Worktree'de koşarken `models/tcn.pt`, `models/tcn_meta.json` ve
`models/pair.pt` ana dizinden kopyalanmalı; yoksa hat sessizce yalnız kuralla koşar (yalnız bir
uyarı satırı basar).

### B7 — Gemini doğrulaması ve görseldeki açık yüzler (2026-12-28)

BEHAVE, GMDCSA-24 (kişi 3–4) ve eğitime girmeyen koridor kliplerinin
bütün FALL / FIGHT / RUN olayları: gerçek karar kodu + Spark süzgeci, 123
olay, olay başına bir kırpım görseli, `gemini-3.5-flash-lite`, ücretsiz
katman. Biri yanıtsız kaldı. "Gerçek": aynı türden etiketle ±1 sn örtüşen.

| | olay | evet | belirsiz | hayır (hepsi güven ≥ 0,8) |
|---|---|---|---|---|
| gerçek FALL | 31 | 27 | 1 | **3** |
| gerçek FIGHT | 28 | 27 | 1 | 0 |
| gerçek RUN | 7 | 7 | 0 | 0 |
| etiketsiz FALL | 16 | 1 | 5 | 10 |
| etiketsiz FIGHT | 18 | 10 | 5 | 3 |
| etiketsiz RUN | 22 | 6 | 2 | 14 |
| **gerçek, toplam** | 66 | 61 | 2 | **3** |
| **etiketsiz, toplam** | 56 | 17 | 12 | **27** |

- `iptal` kipi yanlış alarmın 27 / 56'sını silerdi, ama 66 gerçek olayın
  3'ünü de. Yol haritasındaki kural ("kaçırma varsa iptal kapalı")
  gereği **kip `onem` kalıyor**: yanlışın 39 / 56'sında, gerçeğin 5 /
  66'sında önem bir basamak düşüyor, hiçbir olay silinmiyor.
- Silinecek üç gerçek düşmenin üçü de yatağa düşme: en güçlü an düşüş
  bittikten sonraya denk gelmiş, üç karede yalnız yatan kişi görünüyor.
  GMDCSA-24 etiketi klibin tamamını düşme sayıyor.
- FIGHT ve RUN'da 35 gerçek olayın hiçbiri "hayır" almadı. Türe göre
  iptal düşünülebilir ama 35 olay azdır (gerçek kaçırma %8'e kadar
  olabilir); yapılmadı.
- FIGHT'ı ayıramıyor: etiketsiz 18 olayın 10'una "evet" diyor. "Evet"
  denen 6 RUN'ın bir bölümü gerçekten koşan, etiketlenmemiş kişi (B5).
- Yanıt süresi ortanca 2,4 sn, %95'i 4,8 sn. İlk geçişte 123 isteğin 16'sı
  yanıtsız kaldı (11 kez HTTP 503, 5 kez 8 sn zaman aşımı); bu durumda
  olay olduğu gibi bildirilir.

**Gizlilik hatası bulundu ve düzeltildi.** Doğrulama görselinde baş,
izleyicinin ±3 kare içindeki örneğiyle bulanıklaştırılıyordu. İzleyici
kişiyi o an kaçırdıysa yüz **açık** gidiyordu (123 görselin en az 8'inde;
14.5'ten beri canlı hatta da aynı kod, ama kameralar "evde" kipinde olduğu
için canlıdan hiç görsel gitmedi: 2914 olayın hiçbirinde doğrulama yok). Şimdi `vision/verify_image.py`:

- `_gap_heads`: boşluktan önceki ve sonraki baş konumunu birlikte örter.
  Yalnız bir yanda örnek varsa bölge genişler.
- `_cover_left_faces`: hiç iz almamış kişi (önü kapalı, yeni girmiş) için
  şerit 2 kat büyütülüp YuNet ile taranır, bulunan yüz mozaiklenir. Şerit
  başına ~80 ms, kanıt iş parçacığında. Model dosyası yoksa bu katman
  atlanır.
- Kalan: hiç izi olmayan ve yandan görünen birkaç kişinin 8–10 px'lik
  yüzü. YuNet bulamıyor; tanıma eşiği 40 px.
- Hata ölçümün ortasında görüldü. O ana kadarki 65 yanıt (yalnız açık veri
  kümesi görüntüsü, ev kamerası değil) atıldı, ölçüm düzeltilmiş
  görsellerle baştan yapıldı.
- Gerçek programda denendi: 30 sn'lik kavga kesitinde yazılan görsellerin
  bakılan 6'sında bütün başlar örtülü.

### B8 — panel ekranları tarayıcıda (2026-12-28)

Boş bir deneme veritabanıyla açılan ayrı bir panel kopyasında, görüntüsü
20. sn'de kayan bir kliple denendi. Canlı veritabanına ve Telegram'a
dokunulmadı.

- **Çalışan:** kişi kaydı (yüzsüz fotoğraf "yuz bulunamadi" ile
  reddediliyor, geçerli fotoğraf kaydoluyor, silince gömme de siliniyor),
  kritik filtre, bölge çizimi, zemin kalibrasyonu, hareketli kamera
  anahtarı, "BÖLGELER ASKIDA" rozetinin görünmesi ve kaybolması.
- **Yeni tasarım (Mercek) aynı gün geldi** ve aynı yolla bir kez daha
  denendi: 13 ekranın 12'si gezildi (giriş açık oturumla atlandı), panel
  testleri geçiyor (60 / 60). Eski tasarımda görülen dört kusur (menüde
  eksik "Kişiler", görünmeyen "BÖLGELER ASKIDA" rozeti, okunmayan
  kalibrasyon yazıları, Canlı İzleme'deki sahte değerler) giderilmiş.
- **Şablondan kalma dört sabit yazı düzeltildi** (2026-12-29):
  - Kamera Detay: model adı artık "YOLO26s-pose".
  - Analitik: sahte tarih kutusu yerine çalışan seçim (son 7 gün, son 30
    gün, tüm kayıtlar); adresteki `?gun=` ile açılır.
  - Olaylar: sayfa düğmeleri gerçek sayfa sayısından çizilir.
  - Kişiler: "en az 3 önerilir" notu eklendi (B6).
  - Deneme veritabanında (213 uydurma olay) tarayıcıda denendi: Analitik
    28 / 120 / 213 olay, Olaylar 11 sayfa; sayılar veritabanıyla aynı.
- **Görülen, değiştirilmeyen iki nokta:** Olaylar "Son 24 saat" yazıyor
  ama liste 24 saatle sınırlı değil; Analitik'teki "Dışa Aktar" düğmesinin
  işlevi yok.

### B9 — bitmiş sistemde kural / model / hibrit (2026-12-28)

Tezdeki karar tablosu ilk modele aitti. Son sistem, eğitimde görülmeyen
kliplerde gerçek karar kodu + olay sınırlayıcı + Spark süzgeciyle ölçüldü
(kayıtlı izler; betik `D:/veri/anomali/b1/uckip.py`, git dışı):

| | kural | model | hibrit |
|---|---|---|---|
| düşme, kişi 3–4 | 19 / 38 | 30 / 38 | **31 / 38** |
| koşu, BEHAVE | 5 / 5 | 1 / 5 | **5 / 5** |
| kavga, BEHAVE | 0 / 6 | 6 / 6 | **6 / 6** |
| günlük klipte yanlış düşme | 2 / 42 | 8 / 42 | 8 / 42 |
| etiketsiz olay, 64 dakika (BEHAVE + koridor) | 18 | 35 | 49 |

Hibrit sayıları B2, B4 ve B5 ile aynı. Tez belgeleri (`TEZ.md` §4.8–4.11,
`TEZ_METIN.md`, `TEZ_UYUM.md`) bitmiş sisteme göre güncellendi.

### 18 hazırlığı — oturum süresi hatası (2026-12-28)

**24 saatlik koşu 12. saatte bozulacaktı.** API jetonu 720 dakikada doluyor;
görü süreci ve `soak_test.py` yenilemiyordu. Dolunca eşik, bölge ve kalp
atışı istekleri 401 alır, kamera panelde çevrimdışı görünür, kanıt klipleri
olaylara bağlanmaz; ölçüm betiği `AttributeError` ile kapanırdı. 8 saatlik
koşu bu yüzden göremedi. Spark'taki aynı hata 12.2'de düzeltilmişti.

- `vision/api_auth.py`: 401 gelince bir kez yeniden giriş; üç istemci tek
  kimliği paylaşır. Giriş başarısızsa 15 dakika beklenir (API 10 hatada
  hesabı kilitliyor). Parola `ADMIN_PASSWORD` ortam değişkeninden; yoksa
  eski davranış.
- `soak_test.py` aynı kimliği kullanır, hata yanıtını ölçüm saymaz.
- Gerçek programda, süre 1 dakikaya indirilmiş yalıtılmış kopyada 4 dakika
  denendi: 49 kanıt ve 44 kalp atışının hepsi kabul edildi, ölçümde boşluk
  yok.
- **Disk:** C: sürücüsünde 12 GB boş, kanıt tavanı 20 GB idi; koşu diski
  doldurabilirdi. `run_pilot_cameras.py --storage-max-gb` eklendi.

Koşu (uyku kapalı, Windows Update ertelenmiş, yığın ayakta), iki ayrı
pencerede:

```bash
venv/Scripts/python.exe scripts/run_pilot_cameras.py --cameras webcam_01,zone_01,run_01,fall_01 --storage-max-gb 5
venv/Scripts/python.exe scripts/soak_test.py --hours 24 --csv logs/soak_24saat.csv
```

### 18 — ertelendi; yapılınca parçalı olacak (2026-12-29)

Koşu bu bilgisayarda çalışıyor, bilgisayar kapanınca durur; şu an uzun
süre açık bırakılamıyor. Kullanıcı erteledi. 3 dakikalık deneme sağlıklı
geçti: 4 kamera, toplam 42,6–45,1 FPS, hepsi olay üretti (kayıt
`logs/soak_deneme_3dk_20261229.csv`, 24 saatlik tabloya katılmaz).

Yapılacağı zaman kurallar:

- **Şart: en az bir parça 12 saatten uzun.** Jeton yenileme gerçek
  süresiyle yalnız orada sınanır, bellek artışı da uzun parçada görünür.
  Kalan saatler kısa parçalarla tamamlanır.
- Her parçada yukarıdaki iki komut aynen verilir; ölçüm aynı CSV'ye
  eklenir. Durdurmak: iki pencerede de Ctrl+C.
- `soak_test.py` özeti parçaları ayrı okur: süre ve olay artışları
  toplanır, FPS ve bellek değişimi yalnız en uzun parçada hesaplanır.
  Önceden parçaların ilk saatleri birbirine karışıyordu.
- Bilgisayar uyursa o süre koşuya sayılmaz, yeni parça açılır. En uzun
  ölçüm boşluğu da özete yazılır.
- Özet: `venv/Scripts/python.exe scripts/soak_test.py --report logs/soak_24saat.csv`
- **Teze "24 saat kesintisiz" yazılmaz**; "toplam 24 saat, N parça, en
  uzunu X saat" yazılır.

Başlangıç kontrolü: uyku kapalı, bekleyen Windows güncellemesi yok, C:
sürücüsünde 13 GB boş, bütün kameralar "evde" modunda (bildirim gitmez).
**Kapak kapanırsa bilgisayar uyuyor.** Boş bellek dar: dört kamera ve
yığın açıkken 16 GB'ın ~1,9 GB'ı boş kaldı.

---

## Bir sonraki adım

**Saha çekimi kalktı (2026-12-28): 14B açık veriyle yapılıyor.** Sıra:

1. 18 **ertelendi**: toplam 24 saatlik koşu, parçalı, bir parça 12 saatten
   uzun (komutlar "18 hazırlığı"nda, kurallar "18 — ertelendi"de).
2. ~~Panelde kalan dört küçük iş (B8)~~ tamam (2026-12-29).
3. 19: tez metni Word belgesine aktarıldı (2026-12-29, aşağıda). Kalan
   tek şey 18 yapılırsa Bölüm 4.7'ye eklenecek tablo.

### 19 — tez Word belgesinde güncellendi (2026-12-29)

Yeni belge aslının yanında, adı "- güncel" ile bitiyor (docx ve pdf);
eski belgeye dokunulmadı. 77 sayfa, 19 şekil, 41 tablo.

- Bölüm 4 sayıları bitmiş sistemden: açık veride 42 / 49 olay (kural 24),
  yanlış düşme 8 / 42 günlük klip, oyalanma 3 / 17.
- Yeni bölümler: 2.9 yüz tanıma, 4.9 bilinen kişi tanıma, 4.10 olay
  doğrulaması. 4.3 yanlış alarmların nedenleri ve azaltılması oldu.
- Panel ekran görüntüleri yeni tasarımla yenilendi. Olay detayında
  telemetri yok, sağlık ekranında Kafka ve Spark "ölçülmüyor" görünüyor:
  görüntüler ayrı bir deneme kopyasından alındı.
- **Pilot kliplerin üçünde filigran var:** `fall_01` (gettyimages),
  `mixed_01` (shutterstock), `police_run` (mforja.com). Bu kliplerin
  görüntüsü teze konmaz. Şekil 3.3 ve 4.1, sistem çalışırken GMDCSA-24,
  BEHAVE, CAVIAR ve `zone_01` ile yeniden alındı (düşme, kavga, koşma,
  bölge ihlali). Eski (2026-11-26) belgede filigranlı kare duruyor.
- Tablo, şekil, bölüm ve kaynak atıfları betikle denetlendi; karşılıksız
  atıf ya da metinde anılmayan kaynak yok.
- Tezde "24 saat" iddiası yok, ölçülen süre 8 saat.
- Elle bakılacaklar: benzerlik raporu (sınır %30) alınmadı; Schwickert
  2018'in yalnız özeti okundu; CAVIAR kaynağının yılı (2004) kesin değil.

Ayrıntı: "Aşama 14B". Aşağıdaki çekim adımları geçersiz, geçmiş için
duruyor.

**Sıra değişti (2026-11-30, kullanıcı kararı): saha çekimi (14B) en sona
alındı.** Önce kayıt gerektirmeyen işler: **16 → 14.5 → 15 → 17**, sonra
14B ve kayıt bekleyen ölçümler toplu, ardından 18 ve 19. Bu üç aşamada
kod, testler ve mevcut kliplerle yapılabilen ölçümler yapılır; saha kaydı
gerektiren kabul maddeleri "veri bekliyor" diye işaretlenir:

- 14.5: iptal ve kaçırma sayıları
- 15: yüz mesafe taraması, ReID aynı / farklı kişi dağılımı
- 17: derinlik yönündeki koşuda RUN duyarlılığı

Gerekçe ve ayrıntı: `docs/YOL_HARITASI.md` (tablonun altı).

**Aşama 16, 14.5, 15 ve 17 tamam. Kayıt gerektirmeyen işler bitti;
sıradaki 14B (kullanıcının saha çekimi).** Çekime 15 ve 17'nin ek
istekleri eklendi: işaretli zemin, gönüllü yüz fotoğrafları, yeniden
giriş sahneleri (`docs/ASAMA14_PLAN.md` §1.2). Çekimden sonra bekleyen
ölçümler toplu yapılır (14B + 14.5 + 15 + 17), sonra 18 ve 19.

Commit sonrası ana dizinde:
- Yüz modelleri `models/`'de hazır (indirildi). Yeni kurulumda
  `scripts/fetch_models.py` indirir.
- **Tüm yığın** yeniden derlenir: `docker compose up -d --build`, servis
  adı vermeden. `api` imajına `opencv-python-headless` girdi.
  - Yalnız `api consumer` vermek Kafka'yı yeniden kurar ama konuları
    oluşturan `kafka-init`'i koşmaz; Spark çöker (2026-12-01'de yaşandı).
  - Göçler API açılışında uygulanır; yerel veritabanında zaten uygulandı.

**Kullanıcının kararları (2026-12-28):**
- 14.5: ücretsiz Gemini katmanı, yüzler bulanık. Böyle kalıyor.
- Yüz tanıma yalnız tez için, yerelde; yayına çıkmayacak. Yayına çıkarsa
  rıza metni hukuki olarak yeniden bakılmalı.
- Kamera dönerken koşu alarmı kapalı (B5).

**Aşama 14B — kullanıcının çekim oturumu (en sona alındı).** Sahne listesi:
`python -m scripts.record_session --list` (ana dizinde, `venv`).
Her sahne için:

    venv\Scripts\python.exe -m scripts.record_session --source 0 --scene <anahtar>

Çekimden sonra: iskeletlerdeki olay saniyeleri videoya bakarak
doldurulur; yön ve bölge poligonları `eval/zones_field.json`'a yazılır;
sonra `eval.field_eval` ile B0 ölçümü ve plan §4'ün geri kalanı (TCN ince
ayarı, FIGHT iki kişi öznitelikleri, `conf_sweep`, pilot ablation).

Sonraki sıra, veri bekleyen işler ve yapılamayacaklar:
`docs/YOL_HARITASI.md`. Tez metni 19'da; **§3.5'in olay sayıları
teze aktarılmamalı** (24 saatlik koşu, 18).

### Sistemi açmak

```bash
docker compose up -d
venv/Scripts/python.exe scripts/run_pilot_cameras.py --cameras webcam_01,zone_01,run_01,fall_01
```

`--cameras` boş bırakma: varsayılan **3** kamera açar, 4 kameralık
ölçümlerle karşılaştırılamaz.

TensorRT motoru (Aşama 16) makineye bağlıdır, depoda yoktur. Bir kez
üretilir (~5 dk); `models/yolo26s-pose.engine` varsa `run_pilot_cameras`
onu kullanır, yoksa PyTorch FP16:

```bash
venv/Scripts/python.exe scripts/fetch_models.py --engine
```

`docker-compose.yml`'deki CPU tavanları yalnız `docker compose up -d` ile
kapsayıcılar yeniden kurulunca uygulanır (`docker update --cpus 0`
tavanı kaldırmaz).

`api/` değiştiyse imaj yeniden derlenir: `docker compose up -d --build api
consumer`. Pilot kamera satırları (`scripts/seed_pilot.py`) proje kökünden,
`.env` değişkenleri yüklü olarak modül şeklinde koşar
(`venv/Scripts/python.exe -m scripts.seed_pilot`); tekrar koşmak güvenli.

Yığın kontrolü konteyner sağlığıyla bitmez — ana makineden gerçek istek at:

```powershell
Invoke-WebRequest http://localhost:8000/health -UseBasicParsing
```

Panel `http://localhost:8000`, kullanıcı `admin`, şifre `.env`'deki
`ADMIN_PASSWORD`.

---

## Karar günlüğü

| Tarih | Karar | Gerekçe |
|---|---|---|
| 2026-08-24 | Sıfırdan v2 yazılacak, v1 yalnızca referans | v1'in 13 zayıf noktası mimari düzeyde; yamayla değil tasarımla çözülüyor |
| 2026-08-24 | Tek model: `yolov8s-pose` | v1'de detect + pose iki ayrı geçişti, yaklaşık %40 GPU israfı |
| 2026-08-24 | BoT-SORT, DeepSORT değil | ReID + kamera hareketi telafisi hazır gelir; v1'deki ~250 satır elle yama hiç doğmaz |
| 2026-08-24 | Eşikler bbox yüksekliğine normalize | İnsan boyu sabit; kamera açısı ve derinlikten bağımsız eşik |
| 2026-08-24 | Eşikler veritabanında, `.env`'de değil | v1'de 40+ eşik `.env`'deydi, değişiklik restart istiyordu |
| 2026-08-24 | Temiz kare + ayrı metadata, overlay istemcide | Katman aç-kapa, keskin ölçekleme, doğru ROI koordinatı |
| 2026-08-24 | `vision/` host'ta native, geri kalan Docker'da | Windows'ta Docker'a GPU geçirmek zaman kaybı |
| 2026-08-24 | Python 3.11 venv | Sistemde 3.13 varsayılan; CV yığını 3.11'de daha oturmuş |
| 2026-08-24 | LLM: Gemini Flash + şablon yedeği | Ücretsiz kota yeterli, Türkçesi akıcı; yedek sayesinde API çökünce alarm durmaz |
| 2026-08-24 | Bildirim: Telegram Bot (şimdilik) | Token + chat_id yeterli, mobil uygulama gerekmiyor |
| 2026-08-24 | `yolov8s-pose` kesinleşti | Ölçümde `n` ile aynı süreyi verdi (13.3 vs 13.2 ms); darboğaz GPU değil sabit çağrı yükü, yani `s` bedava |
| 2026-08-24 | FP16 için `quantize=16` | ultralytics 8.4'te `half=True` kullanımdan kalktı |
| 2026-08-24 | Kafka KRaft, Zookeeper yok | Bir servis eksilir, tek broker için Zookeeper'ın getirisi yok |
| 2026-08-24 | Kafka log'u kalıcı değil | Olaylar zaten PostgreSQL/MongoDB'ye yazılıyor; restart'ta yalnızca consumer offset'i kaybolur |
| 2026-08-24 | `spark` ve `api` compose'a Aşama 4-5'te girer | Kodları henüz yok; boş servis tanımı sağlığı yanlış raporlar |
| 2026-08-24 | Host portları 5433 / 27018 | v1 konteynerleri açılışta 5432/27017'yi tutuyor; v1 durdurulmadı |
| 2026-08-24 | Admin şifresi `pgcrypto` ile init.sql içinde hash'lenir | Depoda açık şifre yok, yerel bcrypt bağımlılığı da yok |
| 2026-08-24 | `.gitattributes` ile `eol=lf` | CRLF ile yazılan `topics.sh` Linux konteynerde çalışmıyor |
| 2026-08-24 | Docker AI (`EnableDockerAI`) kapatıldı | Docker Desktop 4.79.0 Inference manager soketi yüzünden açılışta çöküyordu |
| 2026-08-24 | `model.track()` değil doğrudan `BOTSORT` sarmalayıcı | ultralytics'in track yolu toplu çıkarımda tüm kareler için tek tracker kullanır; çoklu kamerada her kameranın kendi tracker'ı olmak zorunda |
| 2026-08-24 | ReID: `with_reid: True` + `model: auto` | Dedektörün kendi öznitelikleri kullanılıyor — ek model, ek VRAM, ek çıkarım maliyeti yok |
| 2026-08-24 | GMC varsayılan `none` | Altı klipte açık/kapalı ID sonuçları aynı; `sparseOptFlow` kare başına ~18 ms alıp FPS'i yarıya düşürüyor. Sabit kamerada telafi edilecek hareket yok |
| 2026-08-24 | CLAHE koşullu | Kare başına 8–9 ms; iyi ışıkta kazanç yok. 1/8 boyutta gri standart sapması kapısı ~0.1 ms |
| 2026-08-24 | Canlı kaynak en yeni kareyi tutar, dosya hiç kare atmaz | Canlıda gecikme birikmemeli; kayıtta değerlendirme tekrar edilebilir olmalı |
| 2026-08-24 | Canlı kaynakta okuma zaman aşımı akış sonu sayılmaz | Webcam açılışı bu makinede ~5 sn; ilk sürüm 2 sn'de pes edip "hiç kare okunamadı" diyordu |
| 2026-08-24 | FPS sayacı ilk karede başlar | Webcam/RTSP açılış süresi FPS'i yanlış düşük gösteriyordu |
| 2026-08-24 | `--cv-threads` ayarı eklendi ve kaldırıldı | 0/4/8/16 arasında ölçülebilir fark çıkmadı (~2 FPS gürültü) |
| 2026-08-25 | Dedektör `yolo26s-pose` | End2end (NMS yok): çift tespit ve kutu birleştirme sorunu mimari olarak doğamaz, ayarlanacak `iou` eşiği kalmaz. Bedeli çıkarımda +4 ms |
| 2026-08-25 | ReID: `yolo26s-reid.onnx` | YOLO26 end2end olduğu için dedektörün bedava öznitelikleri ReID'e bağlanamıyor (ultralytics bunu açıkça dışlıyor). Karşılığı amaca özel eğitilmiş ağ, kare başına ~7 ms |
| 2026-08-25 | `onnxruntime-gpu==1.22.0` sabit | 1.23+ CUDA 13 ister; bizde cu121 var. Sabitlenmezse hata vermeden CPU'ya düşüp FPS'i yarıya indiriyor |
| 2026-08-25 | Tracker cihazı `cuda:0` | Çıplak `"cuda"` ONNX Runtime'a `device_id=None` gidiyor, CUDA sağlayıcısı reddedilip CPU'ya düşülüyor |
| 2026-08-25 | Varsayılan `conf` 0.35 → 0.25 | End2end kafa aynı tespite daha düşük skor veriyor; `police_run` izli kare 132 → 191 (v8 @0.35: 193) |
| 2026-08-25 | ReID batch 2'nin katına yuvarlanır | ONNX şekil değişiminde ~50 ms yeniden ayarlama var ve ısıtma çözmüyor. Yuvarlama p95'i 50.4 → 13.4 ms indiriyor |
| 2026-08-25 | `yolo26m-pose` reddedildi | Çıkarım `s`'nin iki katı (60.9 ms); `n`/`s` eşitliği `m` ölçeğinde tutmuyor |
| 2026-08-25 | YOLO12 ve RTMPose/ViTPose reddedildi | YOLO12 dikkat tabanlı, FlashAttention'sız GPU'da riskli; RTMPose/ViTPose top-down iki aşamalı, v1 zayıf nokta 1'e geri dönüş olurdu |
| 2026-08-25 | Düşme ölçütü `body_tilt = max(iskelet açısı, bbox eğimi)` | İskelet omurga açısı tepesi `fall_01`'de 20.2 derece, eşik 45 — kamera eksenine doğru düşende kalça→omuz vektörü görüntüde dik kalıyor. bbox eğimi her karede var ve `aspect 1.0` tam 45 dereceye düşüyor, yani eşik birimi değişmiyor |
| 2026-08-25 | Eksik keypoint'te `spine_angle = -1.0` | Önceki `0.0` "dimdik" demekti; kalça kaybolunca düşme sessizce yanlış negatife dönüyordu |
| 2026-08-25 | `centroid` her zaman bbox merkezi, mid_hip değil | Kalça kaybolunca merkez kaynağı değişiyor ve iki nokta arası sabit fark tek karede hız gibi okunuyordu (`fall_01` 5.61 sn: 2.46 / -2.79) |
| 2026-08-25 | RUN'a ikinci kanıt: adım ritmi | Yatay görüntü hızı kamera ekseni boyunca harekette veya kamera özneyi takip ederken ölçülemiyor (run_01 tepe 0.41, mixed_01 1.04, sabit kamerada police_run 1.77 — eşik 1.80). Adım döngüsü kamera geometrisinden bağımsız |
| 2026-08-25 | Adım medyanı 50 kare, `run_gait_speed` 1.20 | 10 karelik pencerede ayrım yok (yürüyüş p95 1.28, koşu 1.45); 50 karede yürüyüş 1.00'a inerken koşu 1.46'da kalıyor. Bedeli 2 sn tespit gecikmesi |
| 2026-08-25 | `window_frames` 30 → 50 | Adım medyanı 2 saniyelik pencere istiyor; bedeli iz başına 50 `FrameFeatures` |
| 2026-08-25 | Türev, tampon dolmadan hesaplanmaz | Kısa pencerede `dt` tek kareye düşüp kutunun oturma titremesini hız yapıyordu: `normal_01` 0.4 sn'de 25 sahte RUN. Bedeli iz başına 0.2 sn sessizlik |
| 2026-08-25 | `zone_01` değerlendirmesi 28. saniyede kesiliyor | Klip kurgu: 28. sn'de kamera değişiyor, bölge poligonu kameraya bağlı olduğu için otopark sahnesindeki yayaların üstüne düşüyordu. 20 yanlış pozitif saniyenin tamamı buradandı |
| 2026-08-27 | Kayan pencere değil `session_window` | Kayan pencere `run_01`'in 11 sn'lik tek koşusu için 11 ayrı doğrulanmış olay yazardı; tekrarı Aşama 5'te ayıklamak yama yığını olurdu. Oturum penceresi episodu tek satır yapıyor: 333 aday → 1 olay |
| 2026-08-27 | Süzgeç iki ölçütlü ve tipe göre | Gerçek FALL 2 aday, sahte RUN 11 aday üretiyor. Tek `hits` eşiği ya FALL'ı eler ya gürültüyü geçirir. FALL darbe, RUN/ZONE durum |
| 2026-08-27 | `min_sec` süre cinsinden, kare cinsinden değil | `police_run` 15 FPS, diğerleri 25–30. Kare sayan eşik 15 FPS'lik kamerada iki katı süre talep eder |
| 2026-08-27 | `spark_min_hits` varsayılanı 5 → 2 | 5, `fall_01`'in 2 adaylık gerçek düşmesini elerdi |
| 2026-08-27 | `spark_min_sec` JSONB sütunu | Tip başına ayrı sütun yeni kural tipinde şema göçü ister; JSONB istemez |
| 2026-08-27 | Akış sonu işaretçisi `_EOS` | Dosya bitince damga ilerlemiyor ve klibin son oturumu hiç yazılmıyordu. Toplamadan önce elenmez, yoksa damgayı da ilerletmez |
| 2026-08-27 | Pencerelenen zaman sahne zamanı | 25 FPS'lik klip 35 FPS'te işlenirse duvar saatiyle 3 sn'lik pencere 4 sn'lik sahneyi kapsar; ölçüm tekrarlanabilir olmaz |
| 2026-08-27 | `confluent-kafka`, `kafka-python` değil | `produce()` kuyruğa atıp dönüyor; ölçülen maliyeti 0.0 ms. Saf Python istemci GPU döngüsünün içinde GIL altında protokol işi yapardı |
| 2026-08-27 | RUN `min_sec` 1.0 kaldı, 2.0 reddedildi | 2.0 toplam precision'ı 1.00'a çıkarıyor ama tek klipteki tek yanlış pozitife göre seçilmiş olur ve RUN gecikmesini 2 sn'den 4 sn'ye çıkarır |
| 2026-08-25 | Eşikler pilot kliplere uydurulmadı | `mixed_01`'in koşusu adım kanıtında normal yürüyüşle örtüşüyor (0.69 vs 0.66). Ayıracak eşik yok; zorlanırsa `zone_01`'in normal yürüyüşü de RUN olurdu. Beş klibe uydurmak test kümesini ezberlemektir |
| 2026-08-28 | Alembic kurulmadı, şema tek kaynak `init.sql` | Üzerinde veri olmayan bir veritabanında göç aracının getirisi yok; şema iki yerde tanımlanınca kaçınılmaz olarak ayrışıyor. Drift'i 46 satırlık bir test yakalıyor. Gerçek ihtiyaç Aşama 9'da (yeni sınıflar + birikmiş `telemetry`) doğacak |
| 2026-08-28 | Şifre doğrulaması `pgcrypto crypt()` ile veritabanında | Hash zaten `init.sql`'de bcrypt'lendi; Python'a `passlib`/`bcrypt` sokmak ikinci bir hash yolu ve ikinci bir hata kaynağı demek |
| 2026-08-28 | Senkron SQLAlchemy + `def` uçlar | 4 kameralık sistemde asenkron sürücünün ölçülebilir getirisi yok; tüketici aynı `sessionmaker`'ı paylaşınca ikinci bir veri katmanı yazılmıyor. WebSocket işleyicileri yine `async` kalabilir |
| 2026-08-28 | `camera_id` çözümü `id::text = :cid OR name = :cid` | Panel sayısal id ile, pilot değerlendirme klip adıyla yayın yapıyor; tek sorgu ikisini de karşılıyor. Bulunamayan kamerada satır yaratılmıyor, mesaj atlanıyor |
| 2026-08-28 | `idx_events_dedup` + `ON CONFLICT DO NOTHING`, offset elle commit | Kafka en-az-bir-kez teslim ediyor. Oturum penceresi bir episodu tek satır yazdığı için (camera, tip, başlangıç, izler) doğal anahtar. Offset DB yazımından sonra commit edilirse en kötü ihtimal tekrar, kayıp değil |
| 2026-08-28 | `IntegrityError` yeniden denenmez, atlanır | CHECK/FK ihlali yeniden denemeyle düzelmez; tüketiciyi arkasındaki tüm olaylarla kilitler. Tekrar kaydı zaten `ON CONFLICT` ile eleniyor |
| 2026-08-28 | `MongoClient` ilk kullanımda kurulur | Import anında kurulunca `consumer` modülü ortam değişkeni olmayan her yerde içe aktarılırken patlıyor; saf fonksiyon testi Mongo'ya bağlanmak zorunda kalıyordu |
| 2026-08-28 | Spark `failOnDataLoss=false` | Kafka log'u kalıcı değil ama checkpoint kalıcı; broker yeniden kurulunca sorgu "offset 12'den 0'a düştü" diye ölüyor. Kalıcı olmayan log'da veri kaybı zaten kabul edilmiş bir maliyet, olaylar PostgreSQL'de yaşıyor |
| 2026-08-28 | `PUT /api/settings` kısmi gövde kabul eder | Tek eşik için 13 alanın tamamını göndermek, formda dokunulmamış alanı eski değerine geri yazma (lost update) riski demek. Yeni kamera satırı global'den miras alır |
| 2026-08-28 | Sıcak yükleme yalnız kural eşiklerini kapsar | `pose_conf`/`track_conf` model ve tracker kurulumunda, `window_frames` öznitelik tamponunda donuyor. API yanıtı `restart_required` listesini taşıyor ki panel yalan söylemesin |
| 2026-08-28 | Şiddet (severity) tipten türetilir, skordan değil | Kural skorları tipler arasında karşılaştırılabilir bir ölçekte değil (her kural kendi eşiğine normalize ediyor); skoru şiddete çevirmek uydurma bir hassasiyet olurdu |
| 2026-08-28 | `api/requirements.txt` ayrı | Kök dosya torch + ultralytics + onnxruntime-gpu içeriyor; API imajının hiçbirine ihtiyacı yok. İkinci bir dosya 2 GB'lık gereksiz imajdan ucuz |
| 2026-09-09 | WS yayını yoklama değil olay güdümlü | 5 ms yoklama iki bağlantıda saniyede 400 uyanma demekti; CPU'su dolu görü döngüsüyle GIL yarışı teslimi 1 FPS'e düşürdü — daha sık yoklamak daha az kare teslim ediyordu |
| 2026-09-09 | Kalp atışı ucu ad **veya** id kabul eder | vision/ kamerayı adıyla tanır; int bekleyen uç her atımda 422 döndü ve cameras.status hiç güncellenmedi |
| 2026-09-09 | Bildirim tetiği `consumer.py`'de, kuyruk + tek worker thread | Olay kimliği ve kanıt yolu yalnız orada birlikte var; gönderim inline olsaydı 3–8 sn'lik LLM+Telegram turu offset commit'i ve arkadaki olayların yazımını geciktirirdi (ölçüldü: `enqueue` 2.90 µs) |
| 2026-09-09 | Eylem ifadesi kodda (`action_phrase`), üslup LLM'de | v1'de model, bölgeyle ilgisi olmayan RUN olayına "yasaklı alana giriş yaptı" yazdı — güvenlik sisteminde gerçeğe aykırı ihbar kabul edilemez |
| 2026-09-09 | Gemini/Telegram için yeni bağımlılık yok, ham REST | `httpx` zaten kurulu; iki servisin de tek uç noktası var, SDK bakım yükü getirirdi |
| 2026-09-09 | Ayrı `TELEGRAM_ENABLED`/`LLM_ENABLED` bayrağı yok | Token boşsa kanal kapalıdır; v1'de bayrak ile token ayrı ayrı yanlış ayarlanabiliyordu |
| 2026-09-09 | `consumer` container'ına `TZ: Europe/Istanbul` | Rapordaki saat operatörün yerel saatidir; container UTC doğduğu için 3 saat geri yazıyordu |
| 2026-09-09 | Sayı biçimleme `_sayi()` ile, tür denetimiyle değil | Ham SQL `NUMERIC` sütununu `Decimal` döndürüyor; `isinstance(..., float)` bunu eleyip metne "bilinmiyor" yazdı — düzeltme çağıranda değil ortak yerde |
| 2026-09-09 | Uçtan uca gecikme ve alarm gecikmesi yalnız canlı kaynakta ölçülür | Dosya kaynağında ikisi de hattın hızını değil, 64 karelik ileri okumayı ve oturumun akış sonuyla kapanmasını ölçüyor |
| 2026-09-09 | Kanıt satırı eşleşse de yazılır | events tablosunda clip_truncated kolonu yok; satır atlanırsa klibin kırpıldığı bilgisi tamamen kaybolur |
| 2026-09-09 | `login.html`de "2FA Aktif" rozeti ve "Oturumu 8 saat açık tut" onay kutusu pasif bırakılmadı, silindi | Sistemde iki adımlı doğrulama yok; jeton süresi sunucuda `JWT_EXPIRE_MINUTES` ile sabitlenir, istemci değiştiremez. İkisi de gerçek olmayan bir vaat -- diğer bağlanmayan öğelerin (Parolamı Unuttum, NODE/WSS/FPS altbilgisi) aksine "arayüzde var ama pasif" bırakmak burada yanıltıcı olurdu |
| 2026-09-09 | Panel React'siz, derleme adımı yok | Şablon düz HTML + Tailwind CDN geldi; React'e taşımak 11 ekranı elle yeniden yazmak, yani "tasarıma dokunulmaz" kuralını fiilen ihlal etmek demekti. Node/bundler zinciri de projeye girmiyor. PLAN.md'deki Recharts maddesi düştü: analitik grafikleri şablonda zaten `div` genişlikleriyle çizili, veriden hesaplanan tek şey yüzde |
| 2026-09-09 | Panel API ile aynı origin'den, `StaticFiles` ile sunuluyor | Ayrı nginx konteyneri CORS, ikinci port ve ikinci yapılandırma demekti; tek `app.mount` ile jeton, kanıt dosyaları ve göreli yollar tek origin'de kalıyor. Mount router'lardan sonra: `/` tüm yolları yakalar |
| 2026-09-09 | Şablon `frontend/`e elle değil `build_frontend.py` ile kopyalanıyor | Kullanıcı şablonu güncellerse 12 dosyadaki href ve betik satırı düzeltmesi elle tekrarlanamaz; betik idempotent ve testte "tasarım korunuyor" kanıtının kaynağı |
| 2026-09-09 | `require_admin` yazılmadı, mevcut `require_role("admin")` kullanıldı | `api/auth.py`'de Aşama 5'ten beri duruyordu, `cameras.py`/`zones.py`/`settings.py` zaten kullanıyor; ikinci bir rol bağımlılığı kod tekrarı olurdu |
| 2026-09-09 | `GET /api/health/cameras` kamera başına ayrı Mongo sorgusu değil, tek `aggregate` | N kamera için N round-trip yerine `$group` ile en son belgeyi tek seferde çeker; ham `camera_id` -> gerçek kamera id eşlemesi sonra `resolve_camera_id` ile bellek içinde yapılır, ikinci bir ad-veya-id sorgusu yazılmaz |
| 2026-09-09 | `/api/analytics/quality`'de recall/f1 hesaplanmadı, `null` + `note` | Ground-truth etiketi çalışma zamanında yok, kaçırılan olay bilinmiyor; uydurma bir sayı üretmek yerine gerçek sinyal (`events.status` geri bildirimi) üzerinden yalnız precision döner |
| 2026-09-09 | Kullanıcı `DELETE` gerçek silme değil `is_active=false` | `audit_log.user_id` ve `zones.created_by` FK'leri var; kullanıcı gerçekten silinirse "kim yaptı" denetim izi kopar |
| 2026-09-09 | Admin yetkisi kaybı tek yerde denetlenir (`_yetki_kaybi`) | Guard önce yalnız `is_active=false` yolunu koruyordu; `role: "viewer"` aynı sonucu doğuruyor ve sistemi admin'siz bırakıyordu. İki yolu ayrı ayrı korumak yerine "yetkiyi kaldıran değişiklik" tek predikatta toplandı |
| 2026-09-09 | Tekrar eden kullanıcı adı 409, 500 değil | `users.username` UNIQUE; yakalanmayan `IntegrityError` panele 500 olarak döner ve formda gösterilecek bir mesaj kalmaz |
| 2026-09-09 | Şablonun uzak görselleri yerel yer tutucuyla değiştirildi | `lh3.googleusercontent.com` bağlantıları 404 dönüyor; ayrıca "kamera görüntüsü" diye konmuş stok fotoğraflar sahte veridir. Tek `re.sub` ile `build_frontend.py`'de değiştiriliyor, yerleşim ve sınıflar aynı kalıyor |
| 2026-09-09 | Ölçülen Değerler tablosu sabit satır değil, telemetriden üretiliyor | Metrik kümesi kural tipine göre değişiyor (RUN'da hız, FALL'da eğim); sabit dört satır yazmak, olmayan metriği uydurmak ya da olanı gizlemek demekti. Eşleşen eşik yoksa durum `—` |
| 2026-09-09 | Sayfa betiği `build_frontend.py`'de dosya varsa eklenir | Sayfa listesini ikinci bir yerde tutmak, betiği ekleyip listeye yazmayı unutmak demekti; olmayan betiğe `<script>` koymak da konsola 404 dökerdi |
| 2026-09-09 | 8.3 iki paralel iş paketine bölündü, paylaşımlı dosyalar tek elde | `app.js`, `build_frontend.py` ve ortak test iki paketin de yolundaydı; birleştirme tek elde toplandı |
| 2026-09-10 | Canlı kutu "AKTİF"i `onopen`'da değil ilk karede yazar | `ws_server` jeton ve yol geçerliyse yayıncısı olmayan bir `camera_id`'ye de bağlanmayı kabul ediyor; açılışa güvenmek hiç yayın olmayan kamerayı yeşil gösteriyordu |
| 2026-09-10 | Görünürlük/gizlenme yönetimi `element.hidden` ile değil `style.display` ile | Tailwind'in `.flex` sınıfı tarayıcının `[hidden]` kuralını eziyor; `hidden = true` sessizce hiçbir şey yapmıyordu |
| 2026-09-10 | Ortak canlı akış mantığı `live.js`'te, sayfa betiklerinde değil | Canlı izleme ve kamera detay aynı WS + çizim işini yapıyor; iki kopya, ölçek dönüşümü gibi ince bir hatayı iki kez düzeltmek demekti. `build_frontend.py` canlı sayfalara ikinci betiği ekliyor |
| 2026-09-10 | Panel FPS'i hedefin altına düşerse önce görü döngüsüne bakılır | Ölçüm: tarayıcı FPS'i sunucu döngü FPS'iyle örtüşüyor (25.2 / 25.1). İstemci kare atlamıyor; düşüş her seferinde hattın kendisinde (CPU rekabeti) |
| 2026-09-10 | Postgres `connect_timeout=3`, Mongo `serverSelectionTimeoutMS=3000` | Docker kapalıyken test paketi 8 sn yerine 5+ dakika sürüyordu: her canlı-veritabanı testi işletim sisteminin varsayılan bağlantı zaman aşımını bekliyordu. Sağlık ucu da aynı sebeple asılı kalırdı |
| 2026-11-23 | Spark pencereleme saati adayın **işlendiği anın duvar saati**, sahne zamanı değil (2026-08-27 kararının yerine) | Su işareti bütün kameralar için ortak; sahne zamanında yavaş akan dosya kamerası geride kalıp adayları "geç veri" diye atılıyordu (A2). Süre ölçütü (`min_sec`) yine sahne zamanı `ts` ile, kuralların anlamı değişmedi |
| 2026-11-23 | Kamera başına saniyede bir `_TICK` nabzı, işleme döngüsünden | Su işareti yalnız veriyle ilerliyor; sessiz sahnede düşme oturumu hiç kapanmıyordu (A1). Ayrı zamanlayıcı değil döngü: hat donarsa nabız da durur, oturum yanlışlıkla kapanmaz |
| 2026-11-23 | İç tipler çıkıştan **toplama sütunuyla** (`internal`) elenir | Yalnız `anomaly_type`'a bakan `where`'i Catalyst toplamanın ve `withWatermark`'ın altına iter; iç tipler su işaretine ulaşmaz ve düzeltme sessizce çalışmaz |
| 2026-11-23 | `spark.sql.shuffle.partitions` 200 → 2 | `local[2]`'de 200 görevlik yığın 4–5 sn sürüyordu; nabızla Spark ~%290 CPU yaktı, gecikme 15,2 sn oldu. 2 bölümle yığın < 1 sn, gecikme 7,58 sn |
| 2026-11-23 | Gelecek tarihli aday `withWatermark`'tan önce reddedilir (30 sn pay) | Tek bir ileri tarihli mesaj su işaretini sıçratıp sistemi susturabiliyordu. 30 sn = `_EOS` önü (15 sn) + saat kayması payı; ölçülen kap/konteyner kayması 0,32 sn |
| 2026-11-23 | Değerlendirme ayrı Spark servisi (`spark-eval`, `--profile eval`) ve ayrı konular | `spark_eval.py` su işaretini ~1,4 saat ileri itiyordu ve checkpoint kalıcı olduğu için canlı hattı susturuyordu (A3). Eşik API'si bu servise bağlanmadı: değerlendirme eşikleri ortam değişkeniyle verilir |
| 2026-11-23 | Postgres / Mongo / Kafka portları yalnız geri dönüşe: `127.0.0.1` **ve** `[::1]` | Kimliksiz Kafka ve veritabanları yerel ağa açıktı. Yalnız `127.0.0.1` yetmedi: Windows `localhost`'u önce `::1`'e çözüyor, her yeni bağlantı 2–3 sn bekledi (Kafka gidiş-dönüş 2906 → 734 ms) |
| 2026-11-23 | Gemini anahtarı `x-goog-api-key` başlığında | URL vekil sunucu ve erişim kayıtlarına düşer |
| 2026-11-30 | Dedektör TensorRT FP16 motoru (varsa) | Çıkarım −%40–49, tam yığında +%30 FPS; FALL aynı, holdout'ta +1 RUN FP. Motor makineye bağlı, depoda değil |
| 2026-11-30 | Görüde kalıcı `httpx.Client` | Modül çağrısı her istekte SSL bağlamı kuruyor: 206 ms CPU (OpenSSL 3.0); kalıcı istemci 1,6 ms |
| 2026-11-30 | Kare yakalamada bir kez küçültülür | 4K'da eski `INTER_AREA` tampon kopyası yakalamayı 70 → 49 kare/sn'ye düşürüyordu; letterbox çıktısı bit düzeyinde aynı |
| 2026-11-30 | `--hw-decode` varsayılan kapalı | d3d11 4K'da ancak 29–34 kare/sn, küçük karede 3–7 kat yavaş, kare yazılımla aynı değil |
| 2026-11-30 | Docker servislerine CPU tavanı | FPS'e etkisi gürültü içinde; 24 sa koşuda ani tepelere karşı |
| 2026-11-30 | Gemini modeli sabit sürüm `gemini-3.5-flash-lite` | Takma ad (`-latest`) sağlayıcı değiştirince davranışı sessizce değiştirir; açılışta liste denetlenir, yoksa yedek |
| 2026-11-30 | Doğrulama görseli görü sürecinde, yüzler mozaikli | Bulanıksız kare dışarı çıkmaz; ücretsiz katmanda görüntüler sağlayıcıya kalır. Kullanıcı onayı bekliyor |
| 2026-11-30 | Doğrulama kipi varsayılan `onem` (iptal yok) | Yol haritası: kaçırma ölçülmeden iptal açılmaz; pilotta kaçırma 0 ama küme küçük ve tekrarlı |
| 2026-11-30 | Doğrulama görseli `kirp` | Pilotta `tam` ile aynı sonuç; kırpım küçük ve çevredeki kişileri dışarıda bırakır |
| 2026-12-01 | Yüz modeli OpenCV YuNet + SFace | Apache 2.0, yeni paket yok; InsightFace ağırlıkları ticari olmayan, Haar küçük yüzde zayıf |
| 2026-12-01 | Kritik tipler (FALL, RUN_ZONE) bilinen kişide de bildirilir | Ailedeki birinin düşmesi bildirilmesi gereken olay |
| 2026-12-01 | Kişi bilgisi yoksa / belirsizse bildirim gider | Yanlış bastırma sessiz kaçırmadır; gürültülü taraf güvenli taraf |
| 2026-12-01 | Yüz eşikleri 0,40 / 0,30 değişmedi | Farklı kişi çiftleri 2–3 oyuncudan; gerçek eşik gönüllü kaydını bekliyor |
| 2026-12-01 | Fotoğraf saklanmaz, yalnız gömme; rıza zorunlu | KVKK: biyometrik veri; kişi silinince gömme CASCADE |
| 2026-12-01 | Kamera koruması: referans görünüme kişi maskeli NCC | Ardışık kare faz korelasyonu gece PTZ görüntüsünde ayırmadı; maskesiz NCC büyük kişide düşüyordu |
| 2026-12-01 | Koruma yalnız "hareketli kamera" işaretlilerde | Sabit kamerada kazancı yok; gece/gündüz geçişinde bölge alarmlarını susturma riski var |
| 2026-12-01 | Koruma 1 sn kararlılık şartı kısaltılmadı | `zone_01`'de hareketin ilk 1,5 sn'sinde 37 bölge adayı kalıyor; eşik klibe uydurulmaz |
| 2026-12-28 | Saha çekimi yerine açık veri kümeleri | Kullanıcının çekim olanağı yok; kümeler eğitimde kullanılmadı, daha çok kişi ve sahne var. Bedeli: gerçek kamera ve 25 sn yerde kalma ölçülmüyor |
| 2026-12-29 | Güncel tez eski belgenin üstüne yazılmadı, yanına kaydedildi | Teslim edilen sürüm kaybolmasın |
| 2026-12-29 | 24 saatlik koşu ertelendi; yapılınca parçalı, en az bir parça 12 saatten uzun | Bilgisayar aralıksız açık kalamıyor. Bedeli: 24 saat boyunca bellek ve FPS değişimi ölçülmüyor, yalnız en uzun parça boyunca |
| 2026-12-28 | Görü istemcileri 401'de kendisi yeniden giriş yapar | Jeton 12 saatte doluyor, 24 saatlik koşu yarıda bozulurdu |
| 2026-12-28 | Gemini doğrulaması `onem` kipinde kalıyor, `iptal` açılmıyor | 122 olayda yanlışın 27 / 56'sını siliyor ama 66 gerçek olayın 3'ünü de; kural önceden yazılıydı (B7) |
| 2026-12-28 | Doğrulama görselinde iki ek örtme katmanı | İzleyici kişiyi kaçırınca yüz açık gidiyordu (B7) |
| 2026-12-28 | Yüz eşikleri 0,40 / 0,30 / 40 px kaldı; kayıtta en az 3 fotoğraf öneriliyor | 25 kişiyle ölçüldü: 0,45 uzakta tanımayı 0,81 → 0,67 düşürüyor. Bedeli: yabancıyı bilinen sayma %0,7 (4 kişilik ev) |
| 2026-12-28 | ReID olay kimliği için kullanılmıyor (kesin) | Yüksek çözünürlükte de 25 kişiden 40 / 75 doğru; neden çözünürlük değilmiş |
| 2026-12-28 | `run_gait_speed` 1,50 → 1,90; kamera takibi için ayrı ayak bileği yolu | Adım hızı gövdenin ilerlemesini de içeriyor. BEHAVE etiketsiz RUN 41 → 19 olay, 5 / 5 koşu. Bedeli: klip kümesinde koşu 71 → 66 / 104 |
| 2026-12-28 | Zemin kalibrasyonu varsa 2,0 m/sn altında RUN yok | Yalnız ek yol olarak yanlışı azaltmıyordu; eleyici olunca 19 → 9, kalanların hepsi ≥ 2,9 m/sn. Bedeli: yanlış girilen kalibrasyon koşuyu susturur |
| 2026-12-28 | Kamera "dışarıda" iken RUN yok | Kullanıcı kararı; takip edilen yürüyen koşuyor görünüyordu. Bedeli: o sırada gerçek koşu da bildirilmez |
| 2026-12-28 | Gemini ücretsiz katmanda, yüzler bulanık; yüz tanıma yalnız yerelde | Kullanıcı kararı; sistem yayına çıkmayacak, yalnız tez |
| 2026-12-28 | FIGHT kararı TCN'den çift modeline geçti (`models/pair.py`) | TCN karşıdaki kişiyi görmüyor; veri eklemek düzeltmedi. BEHAVE yanlış 46 → 16 olay, 6 / 6 kavga. Bedeli: ikinci bir ağırlık dosyası, UT'de yakın temasta daha çok yanlış |
| 2026-12-28 | Modelin FIGHT'ı için uzuv hızı 0,4 → 0,8; güven eşiği 0,60 kaldı | Güven 0,95 görülmemiş kümede kavgayı 26 → 8 düşürüyor, uzuv hızı 26'da tutuyor. BEHAVE yanlış 202 → 116 sn, 6 / 6 kavga |
| 2026-12-28 | Alarm kesme tek yerde (`EventLimiter`), kural başına değil | Geç alarm kesintisiz aday üreten her kuralda vardı. Bedeli: uzun olayın kayıtlı süresi alt sınır, dakikada bir yeni olay |
| 2026-12-28 | Koridor senaryolarının yarısı eğitime alındı | Yanlış FIGHT ev içi olumsuz örnekle azalmadı. Bedeli: koridor artık görülmemiş kamera sayılmaz; o rol BEHAVE'in |
| 2026-12-28 | `run_gait_speed` 1,20 → 1,50 | Eski değer birkaç kliple seçilmişti; 595 klipte yürüyüşte yanlış RUN 84 → 49, koşu 47 → 46 |
| 2026-12-28 | İnce ayar yalnız GMDCSA-24 1.–2. kişi; gerisi test (koridor için değişti, üst satır) | Ayrım B0 sonuçları görülmeden sabitlendi; kişi bazında ayrık |
| 2026-12-01 | Zemin hızı RUN'a üçüncü yol, 2,5 m/s | Hızlı yürüyüş ~1,5–2,0 m/s; kalibrasyon yoksa davranış aynı |
| 2026-11-23 | WebSocket istemci sayacı `(tür, kamera)` başına | Tek süreç çoklu kamerada bir kamerayı izleyen istemci bütün kameralara her karede JPEG kodlatıyordu |
| 2026-11-23 | Kamera kaynağı proje köküne göreli | Mutlak yol, proje taşınınca bütün dosya kameralarını açılmaz yaptı (13.1) |
| 2026-11-23 | Önbellek etiketi CRLF → LF normalleştirilmiş içerikten | Aynı içerik farklı satır sonuyla farklı etiket veriyor, test paketi her koşuda izlenen HTML'leri değiştiriyordu |
| 2026-11-24 | TCN penceresi 1,96 sn kalıyor; özgün hızdaki FIGHT gerilemesi (süzgeçli TP 6 → 2) kabul | Holdout FIGHT klipleri 1,2–2,9 sn, pencereden kısa: yapaylık. Canlıda bedeli ~0,3 sn. Holdout'a bakarak pencere seçmek sızıntı olurdu (13.3, B2) |

## Açık sorular

Her maddenin yanında kapatılacağı aşama (`docs/YOL_HARITASI.md`).

- ~~**`test_asama8_6` ayar testi canlı veritabanında düşüyor**~~ —
  **kapandı (13.7):** uç doğru, test yanlıştı; düzeltildi.
- **Kare hızı bağımlılığı** (→ 13.3): kural pencereleri, TCN girdisi ve
  izleyici tamponu kare sayısıyla tanımlı; canlı 5–10 FPS'te zaman ölçeği
  2,5–5 kat uzuyor. Çevrimdışı değerlendirme her kareyi işlediği için
  görmüyor (bkz. "Şu an neredeyiz")
- **Gerçek kamerada alarm gecikmesi** (→ 14): 13.1'de gerçek zamanlı
  akıtılan klipte 7,58 sn ölçüldü; kameranın önünde gerçek bir olayla hâlâ
  ölçülmedi (14'ün çekim oturumunda)
- **`zone_01`'in sahte RUN'ı** (→ 13.3): 35 vuruş, 1.80 sn, Spark'tan
  geçiyor. Süzgeç gürültüyü eler, kural hatasını düzeltmez — kök neden RUN
  kuralının kendisinde
- **`police_run` hiç aday üretmiyor** (→ 13.3, 17): 15 FPS, hız tepesi 1.77
  (eşik 1.80), adım medyanı 0.52. Düşük kare hızının adım kanıtını bastırıp
  bastırmadığı 13.3'ün FPS taramasında görülecek; derinlik yönündeki hız
  17'nin zemin kalibrasyonuyla. 13.1 yan gözlemi: aynı klip gerçek zamanlı
  döngüde (`--realtime --loop`) 41 aday üretti, hiçbiri olaya dönüşmedi —
  kaynağı (döngü sarımı mı, kare düşmesi mi) incelenmedi
- **Olay 1023 (RUN) çelişkisi** (→ 14): telemetride `norm_speed_max` 0.142,
  eşik 1.8 — panelde "EŞİK ALTINDA" görünen bir metrikle olay üretilmiş.
  Kuralın hangi kanıtla tetiklendiği (adım ritmi mi) telemetriden
  okunamıyor; tetikleyen kanıt telemetriye yazılmalı
- **Sabit kameralı, etiketli koşu klibi yok** (→ 14): iki etiketli koşu
  klibi de stok görüntü (birinde kamera koşucuyu takip ediyor, diğerinde
  kişi kameraya doğru koşuyor)
- **LOITERING duyarlılığı; FIGHT / LOITERING `min_sec`** (→ 14): geçerli
  olumlu oyalanma örneği yok (12.6); `min_sec` 0.5 / 2.0 ölçüme değil akıl
  yürütmeye dayanıyor
- **Uzun epizotta doğrulama görseli yok** (→ 14B): en güçlü an epizodun
  başındaysa ve epizot ~15 sn'den uzunsa o anın iskelet örnekleri
  tampondan düşmüş oluyor (`run_01` RUN 5/6). Karar `yok`, olay
  değişmez
- **`run_01`'de döngü başına bir FALL olayı** (→ 17 / 14B): koşu
  klibinde her döngüde ~1 FALL (16, S4). Klipteki konum 3,2 ve 8,9 sn
  (14.5 ölçümü); döngü dikişi (15,6 sn) değil, hipotez çürüdü. Sebep
  klibin içinde, kare kare bakılmadı. 14.5'in doğrulaması bu olayların
  5/5'ine güven 0,95–0,99 ile "hayır" diyor
- **Denetim kaydı ve bildirim sekmelerinin filtre kutuları bağlı değil**
  (→ 13.7): uçlar filtreleri destekliyor, bağlanmayan yalnız arayüz
- **Tek tüketici süreci** (→ 18): 4 kamerada yetip yetmediği ölçülmedi;
  Kafka tarafı ölçeklenebilir (aynı `group.id` ile ikinci konteyner),
  veritabanı tarafı ölçülmeli

Kapanan sorular:

- ~~CPU rekabeti: yığın açıkken FPS 36,5 → 12–15~~ — Aşama 16: tekrar
  etmedi (tam yığının bedeli ~%11). Kök neden süreç içi SSL bağlamıydı;
  makine CPU'su doymuyor

- ~~Sayfa betiklerinde kopyalanan yardımcılar~~ — `_fetchAuthedBlobUrl`,
  `ROLE_ADI`, `DECIDED_BY_ADI`, `CAMERA_STATUS_ADI`, `num()`,
  `FORBIDDEN_MSG` artık yalnız `frontend/js/app.js`'te (2026-11-23 denetimi)
- ~~`spark_min_sec` Spark'a ortam değişkeninden gidiyor~~ — Aşama 6 / 12.2:
  Spark açılışta `GET /api/settings` çağırıyor. Değer DAG'e açılışta
  gömülür; panelden değişiklik Spark yeniden başlayınca geçerli olur
  (bilinçli sınır)
- ~~ReID'in kare başına ~7 ms maliyeti çoklu kamerada~~ — Aşama 10.4: 4
  kamerada ReID kapalıyken kamera başına 11.7 → 15.2 FPS, pilot doğruluk
  değişmedi; varsayılan değiştirilmedi, bayrak olarak kaldı
- ~~Kadrajdan çıkıp giren kişiyi aynı kimliğe bağlama~~ — Aşama 11: olay
  galerisi ölçüldü, çalışmıyor (F1 0.15); 15'te ham kareden yeniden
  denenecek
- ~~Çoklu kamera toplu çıkarımı gerçek FPS'te~~ — Aşama 10.3: 4 kamera tek
  süreç, çıkarım kare başına 14.45 → 10.5 ms
- ~~Şablon ekranları API'yi karşılıyor mu~~ — Aşama 8.1–8.6: 11 ekran
  gerçek veriye bağlandı
- ~~FIGHT kuralının gerçek doğruluğu~~ — Aşama 9.5 / 11: holdout'ta FIGHT
  duyarlılığı 0.80 (15 klibin 12'si)
- ~~Bölge poligonu kameraya bağlı~~ — kapsam sınırı (12.6): bölge kuralları
  yalnız sabit kamerada anlamlı; hareketli kamera koruması 17'de
- ~~Host'tan API'ye ~600 ms sabit taban~~ — **Aşama 8.1'de ölçüldü, taban
  yok.** 25 istekle host'tan: `/health` medyan 13.8 ms, `/api/cameras` 13.8,
  `/api/events?limit=20` 11.1, `/api/analytics/summary` 18.0; konteyner
  içinden `/health` 1.8 ms. Port yönlendirmesinin maliyeti ~12 ms
- 4 GB VRAM'de `yolov8s-pose` sığıyor mu — evet, 49 MiB tepe kullanım
- Gerçek döngüde FPS ne olacak — YOLO26 + ReID ile 27–37 FPS (4K olmayan
  kliplerde), webcam 24.3
- BoT-SORT ReID çalışıyor mu — evet; YOLO26'da `yolo26s-reid.onnx` üzerinden
- YOLO26'nın daha az kişi bulması gerçek kaçırma mı — hayır, güven eşiği
  kalibrasyonuydu; `conf=0.25` v8 davranışını yakalıyor
- Host'ta çalışan `vision/` `localhost:9092`'ye yazabiliyor mu — evet,
  `scripts/check_kafka.py` gidiş-dönüş 781 ms
- Spark tek kare gürültüsünü eliyor mu — evet, ama tek eşikle değil: vuruş
  sayısı + tipe göre süre gerekti (`docs/DURUM_ARSIV.md`, Aşama 4)

---

## Test videoları

`data/pilot/` altında (v1 projesinden kopyalandı, `.gitignore`'da):
`normal_01`, `run_01`, `fall_01`, `zone_01`, `mixed_01`, `police_run`.

Kaynak:
`C:\Users\pc\OneDrive\Masaüstü\projeler\VideoAnomalySystem\datasets\pilot\videos`

Yeniden kopyalamak için:

```bash
mkdir -p data/pilot
cp "C:/Users/pc/OneDrive/Masaüstü/projeler/VideoAnomalySystem/datasets/pilot/videos/"*.mp4 data/pilot/
```
