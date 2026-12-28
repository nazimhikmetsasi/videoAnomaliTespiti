# Tez Çıktıları — Ölçüm Tabloları ve Kaynakça

Bu belge tezin sayısal omurgasıdır: bütün tablolar tek yerde, her biri
hangi aşamada ve hangi koşulda ölçüldüğüyle birlikte. Ayrıntılı gerekçeler
`docs/DURUM.md`'de, mimari kararlar `docs/PLAN.md`'de.

**Donanım:** RTX 3050 Laptop 4 GB, Windows 11, Python 3.11, torch 2.5.1+cu121.
Görü süreci host'ta native çalışır; PostgreSQL, MongoDB, Kafka, Spark ve API
Docker'dadır.

**Kaynaklar:** IP/güvenlik kamerası donanımı yoktur ve kendi çekimimiz
yapılmamıştır. Hız ve gecikme ölçümleri dizüstünün kendi kamerası ile
`data/pilot/` altındaki altı klipte, doğruluk ölçümleri ayrıca beş açık veri
kümesinde (§4.8–4.11) alınmıştır. **Metinde "saha" denmez, "açık veri
kümeleri" denir.** RTSP yolu kodda mevcuttur (`vision/source.py`) ama hiç
denenmemiştir — bu, sonuçların açık bir sınırıdır.

---

## 1. v1 / v2 karşılaştırması

| Metrik | v1 | v2 hedefi | v2 ölçülen |
|---|---|---|---|
| Panel canlı FPS | 0.67 | ≥ 20 | **26.3** (4 kamera eşzamanlı, tek süreç) |
| GPU çıkarım / kare | 2 model geçişi | 1 geçiş | 1 geçiş |
| Eşik değişimi | `.env` + restart | panelden anında | panelden, ~1 sn |
| Kanıt | 1 JPEG | mp4 klip + JPEG | mp4 + JPEG |
| Anomali sınıfı sayısı | 4 | 7 | 7 tanımlı; açık veride düşme 31/38, koşu 5/5, kavga 6/6, oyalanma 3/17 (§4.8) |
| Eşik taşınabilirliği | piksel, kameraya bağımlı | ölçek-normalize | ölçek-normalize |
| 4 GB VRAM'de kamera | 1–2 | 3–4 | **4 eşzamanlı** |
| En büyük dosya | `pipeline.py` 435 satır | < 150 satır | tutmadı: `vision/camera.py` 542 satır |
| Karar kaynağı | yalnız kural | kural + model + hibrit | açık veride yakalanan olay: kural 24/49, hibrit **42/49** (§4.8) |

Tutmayan hedef dosya boyutudur ve olduğu gibi raporlanır. Oyalanma ilk kez
açık veride ölçülebildi ve düşük çıktı (3/17). Gerekçeler § 6'da.

---

## 2. Aşama süreleri (tek kamera, temiz koşu)

`data/pilot/run_01.mp4` (3840x2160), 200 kare, tam kural + TCN açık,
başka iş yokken.

| Aşama | Medyan ms | p95 ms |
|---|---|---|
| ön işleme | 19.0 | 24.1 |
| çıkarım | 17.0 | 22.5 |
| takip (BoT-SORT + ReID) | 8.4 | 10.0 |
| düzleme (One-Euro) | 0.0 | 0.1 |
| öznitelik + kural | 0.2 | 2.3 |
| ↑ içinde TCN çıkarımı | 1.6 | 2.5 |
| **döngü toplam** | **44.9** | **56.5** |

Gerçek FPS 20.9. TCN hakeminin bedeli döngünün **%3.6**'sı.

### Toplu çıkarımın etkisi (960x540 kare)

| Batch | Çıkarım, kare başına ms |
|---|---|
| 1 | 14.45 |
| 2 | 12.37 |
| **4** | **10.45** |
| 8 | 10.42 |

Batch 4'ten sonra kazanç yok. Çoklu kamerada tur başına tek çağrı yapılır.

### Sonraki hızlandırma (Aşama 16)

Yukarıdaki iki tablo 16'dan öncesine aittir. 16'da üç değişiklik yapıldı:
kare bir kez küçültülüyor, API istemcisi kalıcı, çıkarım TensorRT FP16.

| Ölçüt | önce | sonra |
|---|---|---|
| Çıkarım, tek kamera (`fall_01`) | 14,2–15,8 ms | **8,0 ms** |
| Tam yığın, 3 kamera, toplam FPS | 42,5–46,8 | **65,4–65,5** |
| 4K klip (`run_01`), hat FPS | 15,3–19,4 | **29,5–29,9** |
| 4K klip, gerçek zamandan geri kalma | 49–87 sn | **0,1 sn** |

TensorRT ile düşme sonuçları birebir aynı kaldı; holdout'ta tek fark bir
fazla yanlış koşu adayıdır. Tam yığının "önce" ve "sonra" değerleri ayrı
serilerde ölçüldü; makine kayması (%5,5) çıkarılınca kazanç kabaca %37'dir.

---

## 3. Çoklu kamera ölçeklenmesi

Dört pilot klip, `--loop --max-frames`, gerçek eşzamanlı koşu (kameralar
farklı anlarda biterse son kalan tek başına hızlanır ve toplam şişer).

| Kurulum | Kamera başına FPS | Toplam |
|---|---|---|
| Aşama 8.6 — 3 kamera, **ayrı süreç** | 9.3 / 13.7 / 15.1 | 38.1 |
| Aşama 10.3 — 4 kamera, **tek süreç** | 11.4 × 4 | 45.6 |
| Aşama 10.4 — 4 kamera, hızlı profil | **26.3 × 4** | **105.1** |

Hızlı profil: `--no-reid --no-clahe --imgsz 640`.

### Düğme tablosu — hız ve doğruluk birlikte

| Yapılandırma | FPS / kamera | FALL F1 | Toplam F1 |
|---|---|---|---|
| `yolo26s` + ReID + CLAHE (taban) | 11.7 | 1.00 | 0.50 |
| `s` + ReID kapalı | 15.2 | 1.00 | 0.50 |
| `s` + CLAHE kapalı | — | 1.00 | 0.50 |
| `s` + ReID/CLAHE kapalı | 17.6 | 1.00 | 0.50 |
| **`s` + ReID/CLAHE kapalı + `imgsz 640`** | **26.3** | **1.00** | **0.50** |
| `yolo26n` + ReID | 13.4 | **0.00** | 0.36 |
| `n` + ReID kapalı | 19.2 | **0.00** | — |
| `n` + ReID/CLAHE kapalı | 27.2 | **0.00** | 0.40 |

Doğruluk `eval/pilot_eval.py` ile, saniye bazlı gerçek referansa karşı.

**Bulgu:** `yolo26n-pose` hız kazandırır ama FALL sınıfını tamamen kaybeder.
Planın 1. riski "çoklu kamerada `n`'e düşülür" diyordu; ölçüm bunu
çürüttü. Hız küçük modelden değil ReID, CLAHE ve `imgsz`'den alınmalıdır.

`imgsz 640`'ın küçük/uzak insanı kaçırma riski ayrıca ölçüldü: CASIA
klipleri (kişi kare yüksekliğinin ~%24'ü) pozlu kare oranı %47.6 → %54.1,
yani kaçırmıyor.

---

## 3.5 Uzun koşu dayanıklılığı (8 saat, 4 kamera)

> **⚠ Aşama 13 bulgusu — olay sayıları düzeltilecek.** Görüntü hattının
> ölçümleri (FPS, bellek, GPU, kesintisizlik) geçerlidir. Ancak bu koşuda
> `fall_01` ve `run_01` ilk ~20 dakikadan sonra **7 saat boyunca sıfır olay**
> üretti: dosya kameralarının sahne saatleri ayrıştı ve Spark geride kalanın
> adaylarını geç veri diye attı (`docs/ASAMA13_PLAN.md` A2). Aşağıdaki
> "506 yeni olay" neredeyse tamamen tek kameradandır. Hata Aşama 13.1'de
> giderildi (ortak duvar saati; üç dosya kamerasıyla 280 sn'lik denemede geç
> aday 0, üç kamera da olay üretiyor). Düzeltilmiş olay sayıları 24 saatlik
> koşudan (Aşama 18) gelecek; **bu bölümün olay sayıları teze aktarılmamalı.**

`scripts/soak_test.py`, 60 saniyede bir ölçüm, 459 ölçüm, kesintisiz.
Kameralar: `webcam_01` (dizüstü kamerası), `zone_01`, `run_01`, `fall_01`.

| metrik | ilk saat | son saat | değişim |
|---|---|---|---|
| toplam FPS | 33.2 | 33.4 | +0.6% |
| en düşük kamera FPS | 8.2 | 8.3 | +0.7% |
| çıkarım süresi | 13.9 ms | 14.0 ms | +0.5% |
| görü süreci RSS | 5804 MB | 6005 MB | +3.5% |
| GPU belleği | 791 MB | 898 MB | +13.6% |
| depolama | 7382 MB | 17785 MB | +141% |

Olay sayısı 1216 → 1722 (8 saatte 506 yeni olay).

**FPS ve çıkarım süresi sekiz saat boyunca sapmadı** — %1'in altındaki
değişim ölçüm gürültüsüdür.

GPU belleğindeki %13.6, saatlik kırılıma bakınca sızıntı değil:

| saat | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| GPU MB | 791 | 864 | 899 | 898 | 898 | 898 | 898 | 898 |
| RSS MB | 5804 | 5694 | 5805 | 5866 | 5895 | 5994 | 5985 | 6005 |

GPU üçüncü saatte 898 MB'de oturur ve kalan beş saat oynamaz; artış CUDA
tahsis ön belleğinin ısınmasıdır. RSS'te saatte ~25 MB'lik salınımlı bir
sürüklenme vardır (8 saatte +201 MB). Sekiz saatte sızıntı *görülmedi*;
daha uzun koşu ölçülmediği için "sızıntı yok" iddia edilmez.

Ölçülen tek gerçek engel **disktir**: saatte 1.3 GB, günde ~31 GB. Kanıt
kliplerinin saklama politikası bu tezin kapsamı dışında bırakılmıştır.

---

## 3.6 Kanıt saklama politikası

Uzun koşunun ölçtüğü tek işletim engeli deponun sınırsız büyümesiydi:
saatte 1.3 GB, günde ~31 GB. `vision/retention.py` iki kuralı birlikte
uygular.

| kural | varsayılan | gerekçe |
|---|---|---|
| klip yaşı | 7 gün | öngörülebilir saklama süresi |
| kare yaşı | 90 gün | Mongo `pose_sequences` TTL indeksiyle aynı |
| toplam boyut tavanı | 20 GB | diski kesin sınırlar |

Tek başına yaş kuralı diski sınırlamaz (yoğun bir haftada 7 × 31 =
217 GB); tek başına boyut tavanı saklama süresini öngörülemez yapar.
Tavan aşıldığında yalnız klipler silinir (en eskiden başlayarak);
kareler deponun yalnızca %3'üdür ve silinmeleri tavanı kurtarmazken
panelin görsel geçmişini götürür.

Silinen yalnızca dosyadır: `events` satırı, `clip_path` alanı ve
`pose_sequences` belgeleri yerinde kalır, dolayısıyla bu tezde raporlanan
olay sayıları ve metrikler saklama politikasından etkilenmez.

**Ölçülen sınır:** tavan anlık değil ortalamadır. Budama 60 saniyede bir
koşar; arada yazılan klipler tavanın üstüne çıkar. Ölçülen büyüme hızıyla
aşım 60 saniyede ~22 MB'dır, 20 GB tavanın binde biri.

---

## 3.7 Uçtan uca alarm gecikmesi

Gecikme `events` tablosunun kendi damgalarından hesaplanır: `started_at`
(anomalinin başlangıcı), `ended_at` (bitişi) ve `created_at` (olay
satırının veritabanına yazılması). Üç sayı ayrı raporlanır; en anlamlısı
anomali bittikten sonra alarma kalan süredir.

`data/pilot/fall_01.mp4`, gerçek zamanlı akıtma, 11 olay (Aşama 13.1; klibin
11 döngüsündeki 11 düşmenin tamamı):

| ölçüt | medyan | en düşük | en yüksek |
|---|---|---|---|
| tespit → alarm | **7,58 sn** | 7,23 | 8,09 |
| toplam (ilk kanıttan) | 7,63 sn | 7,26 | 8,12 |

**Bu sürenin 5 saniyesi tasarım gereğidir:** Apache Spark oturum penceresi
3 saniyelik sessizlikten sonra kapanır ve su işareti (watermark) 2
saniyedir. Kalan ~2,6 saniye su işareti nabzının aralığı (en çok 1 sn),
1 saniyelik tetik aralığı ile yığın süresi ve tüketicidir.

**Önceki ölçüm 13,99 saniyeydi (Aşama 12.4) ve iki hatanın ürünüydü.** İkisi
de ayrı ayrı ölçülerek bulundu ve giderildi:

1. *Su işareti yalnız yeni veriyle ilerliyordu.* Düşme oturumu, döngüdeki
   klibin bir sonraki turunun adaylarını bekliyordu; gerçek bir sessiz
   sahnede hiç kapanmıyordu. Sessiz sahnede tek düşme deneyi: düzeltmeden
   önce 45 saniye boyunca olay yok; her kameranın saniyede bir su işareti
   nabzı basmasıyla olay 7,5–7,9 saniyede geldi (dört koşu).
2. *Spark'ın varsayılan 200 shuffle bölümü.* İki çekirdekli yerel modda her
   mikro-yığın 4–5 saniye sürüyordu; nabız eklenince gecikme 15,2 saniyeye
   çıktı ve Spark sürekli ~%290 CPU kullandı. Bölüm sayısı 2'ye
   indirildiğinde yığın süresi 1 saniyenin altına, CPU ~%70'e indi.

Nabzın kendi maliyeti: aday üretmeyen tek kamerada Spark CPU'su boştaki
~%0,5'ten ~%35–40'a çıkar.

**Operatörün gördüğü ilk uyarı bu değildir.** Panelin canlı görüntü katmanı
aday anomalileri (`pre_alarms`) her karede WebSocket üzerinden alır; aday
uyarısı operatörün ekranında saniyenin altında belirir. Yukarıdaki 7,58
saniye, **doğrulanmış olayın** veritabanına yazılıp bildirime dönüşme
süresidir. İki sayı farklı şeyleri ölçer ve karıştırılmamalıdır.

### Ölçümün geçerlilik şartı

Olay zaman damgası adayın **işlendiği anın** duvar saatidir; bütün
kameralar aynı saati paylaşır. Dosya diskin izin verdiği hızda okunursa
işlenme anı sahnedeki anı temsil etmez. Bu nedenle ölçüm yalnızca kaynağın
**kendi kare hızında** akıtıldığı koşularda geçerlidir; kaynak bu hızda
akıtılamazsa ölçüm otomatik olarak geçersiz işaretlenir (gecikmenin koşu
boyunca büyümesi sınanır).

3840x2160 kaynak ilk ölçümlerde kendi kare hızında işlenemiyordu. Aşama
16'dan sonra işlenebiliyor (geri kalma 0,1 sn) ve tespit → alarm medyanı
7,0–7,2 saniyedir.

**Uzun süren olaylar.** Spark oturumu ancak sessizlikten sonra kapandığı
için kesintisiz aday üreten olaylarda (yasak bölgede duran kişi, uzun kavga)
alarm olay bitince geliyordu. Artık iz ve tip başına ilk 3 saniyelik aday
gönderilip olay sürdükçe susuluyor. Canlı yığında, kişinin 14,4–42,1 sn
arasında içeride kaldığı klipte bölge alarmı 50,2. saniye yerine **24,6.**
saniyede geldi.

---

## 4. Karar katmanı — kural / model / hibrit ablation

Aşamanın onay kriteri. `eval/tcn_eval.py`, üç mod × iki küme. **Tek ortalama
verilmez**, çünkü alan farkı ancak iki tabloyu ayrı tutunca görünür.

> **Hangi tablo hangi sisteme ait?** §4.1–4.4 ilk modele, §4.5 kare hızından
> bağımsız ikinci modele aittir ve gelişimi gösterir. **Bitmiş sistemin
> doğruluğu §4.8'dedir**; tezin sonuç cümleleri oradan alınmalıdır.

### 4.1 Holdout klipler (eğitim dışı, klip bazlı)

| Mod | TP | FP | FN | Kesinlik | Duyarlılık | F1 |
|---|---|---|---|---|---|---|
| kural | 13 | 6 | 31 | 0.68 | 0.30 | 0.41 |
| model | 25 | 6 | 19 | **0.81** | 0.57 | **0.67** |
| hibrit | **28** | 12 | **16** | 0.70 | **0.64** | **0.67** |

Tip bazında F1:

| Tip | kural | model | hibrit |
|---|---|---|---|
| FALL | 0.53 | 0.67 | **0.78** |
| RUN | 0.50 | **0.55** | 0.48 |
| FIGHT | 0.12 | **0.75** | **0.75** |

FIGHT'taki sıçrama Aşama 11'de ölçülen bir kök nedenin düzeltilmesinden
geliyor. Kuralın "karşılıklı uzuv hızı" şartı kavgayı normal hareketten
**ayırmıyor** (0.5 ve üstü her eşikte NORMAL oranı daha yüksek), ve hakem
modelin FIGHT oyunu bu çalışmayan kuralın onayına bağladığı için model
FIGHT'ı hiç üretemiyordu. Yakınlık şartı ayrıldı: model artık iz yakın bir
çiftin parçasıysa tek başına FIGHT üretiyor. Duyarlılık **0.07 → 0.80**.

### 4.2 Pilot klipler (üretim alanı, 1080p ve 4K)

| Mod | TP | FP | FN | Kesinlik | Duyarlılık | F1 |
|---|---|---|---|---|---|---|
| kural | 3 | 24 | 1 | 0.11 | 0.75 | 0.19 |
| model | 1 | 15 | 3 | 0.06 | 0.25 | 0.10 |
| hibrit | 4 | 39 | 0 | 0.09 | **1.00** | 0.17 |

**Alan farkı:** holdout'ta kesinliği 0.93 olan model, pilot kliplerde 12
sahte FALL üretir. 320x240 güvenlik kaydıyla eğitilmiş model 1080p/4K
görüntüde yanılır.

Bu tablodaki FP'lerin çoğu ZONE_VIOLATION'dır ve bunlar **Spark öncesi ham
adaylardır**; üretimde `min_hits` + `min_sec` süzgeci bu gürültüyü eler.

### 4.3 TCN modeli

5 bloklu genişletilmiş nedensel Conv1d, **66 116 parametre**, alım alanı 63
kare. Girdi: iz başına 50 karelik pencere, kare başına 53 kanal (17 keypoint
bbox-normalize x/y, 17 güven, centroid hızı). Bölme klip bazlı %80/%20.

| Sınıf | Kesinlik | Duyarlılık | F1 | Doğrulama penceresi |
|---|---|---|---|---|
| NORMAL | 0.802 | 0.722 | 0.760 | 540 |
| FALL | 0.524 | 0.620 | 0.568 | 71 |
| RUN | 0.704 | 0.974 | 0.817 | 39 |
| FIGHT | 0.615 | 0.686 | 0.649 | 226 |
| **makro F1** | | | **0.698** | |

Pencere başına çıkarım **1.20 ms**.

**Son model (Aşama 14B, B2).** Aynı mimari; eğitim kümesi §5'te. Doğrulama
klipleri, özgün kare hızı:

| Sınıf | Kesinlik | Duyarlılık | F1 | Doğrulama penceresi |
|---|---|---|---|---|
| NORMAL | 0.934 | 0.895 | 0.914 | 1761 |
| FALL | 0.840 | 0.730 | 0.781 | 137 |
| RUN | 0.765 | 0.940 | 0.843 | 83 |
| FIGHT | 0.616 | 0.755 | 0.679 | 323 |
| **makro F1** | | | **0.804** | |

İki tablo doğrudan karşılaştırılamaz: doğrulama kümesine yeni kümelerin
klipleri girdi. Son sistemde kavga kararını bu model değil çift modeli verir.

Etiket düzeltmesinin ölçülen etkisi: URFD düşme klibinin ~%40'ı düşme öncesi
yürüyüştür ve başlangıçta bunlar da FALL etiketi alıyordu. Kaynağın kendi
kare bazlı etiketi kullanılınca FALL kesinliği **0.300 → 0.524**, makro F1
0.672 → 0.698.

---

## 4.4 Alan farkının kaynağı — ölçülmüş açıklama

§4.2'de görülen yanlış pozitiflerin "farklı çözünürlük" ile açıklanması
sınanmıştır, çünkü sınıflandırıcının girdisi zaten ölçek-normalizedir:
iskelet koordinatları sınır kutusuna, hız sınır kutusu yüksekliğine
bölünür. Çözünürlük tek başına bu kanalları değiştirmez.

**Girdi dağılımlarında anlamlı kayma yoktur.** Eğitim ve pilot pencereleri
kanal grubu bazında karşılaştırıldığında, girdinin %32'sini oluşturan
keypoint güveni dahil olmak üzere dağılımlar örtüşmektedir:

| kanal grubu | eğitim | pilot |
|---|---|---|
| iskelet x/y (normalize) | 0,503 | 0,535 |
| keypoint güveni | 0,770 | 0,738 |

**Yanlış pozitifler karar eşiğinin hemen üstünde yoğunlaşır.** Modelin
pilot pencerelerdeki NORMAL tahminlerinin ortalama olasılığı 0,853 iken,
NORMAL dışı tahminlerinki 0,586–0,697 aralığındadır; kullanılan eşik
0,60'tır. Eşik taraması (doğrulama kümesi klip bazında ayrılmıştır):

| eşik | duyarlılık | pilot yanlış alarm |
|---|---|---|
| 0,50 | 0,708 | 23 |
| **0,60** | **0,613** | **18** |
| 0,70 | 0,524 | 12 |
| 0,75 | 0,479 | 8 |
| 0,90 | 0,292 | 3 |

Eşiğin 0,60'tan 0,75'e çıkarılması pilot yanlış alarmlarını %56, buna
karşılık duyarlılığı %22 azaltmaktadır; takas oranı taranan bütün aralıkta
yaklaşık 2,4:1 düzeyinde sabit kalmaktadır.

Bu sabitlik belirleyicidir. Yanlış pozitifler yalnızca yanlış kalibre
edilmiş, eşiğin hemen üstüne yığılmış kararlar olsaydı, eşik yükseltildikçe
hızla yok olur ve duyarlılık büyük ölçüde korunurdu. Her iki büyüklüğün de
düzenli biçimde azalması, sınıf skorlarının pilot alanda **iç içe geçtiğini**
göstermektedir: model bu alanda sınıfları ayırt edememektedir. Dolayısıyla
eşik bir çalışma noktası tercihidir, çözüm değildir; çözüm pilot alandan
eğitim verisi eklemektir.

Bu çalışmada eşik 0,60'ta bırakılmıştır; raporlanan bütün tablolar bu
çalışma noktasında üretilmiştir.

---

## 4.5 Kare hızına bağımlılık (Aşama 13.3)

> Taslak (2026-11-24). Sayılar `docs/DURUM.md` B0, B1 ve B2
> bölümlerinden, ham çıktılar `logs/fps_b0|b1|b2.json`.

**Sorun.** Bu sistemde iki koşul ayrışıyordu:

- Çevrimdışı değerlendirme her kareyi işler (24–30 FPS).
- Canlı yığın kamera başına ~10 FPS'te çalışır.

Kural pencereleri, hareket öznitelikleri, izleyicinin kayıp iz tamponu ve
TCN girdisi kare sayısıyla tanımlıydı. Bu yüzden aynı pencere düşük kare
hızında zamanca uzuyordu. Örneğin 50 karelik TCN penceresi 25 FPS'te
2 sn, 5 FPS'te 10 sn'dir. Dolayısıyla §4.1'deki doğruluk canlı koşulu
temsil etmiyordu.

**Ölçüm.** Holdout (59 klip) ve pilot (6 klip) kümeleri 10 ve 5 FPS'e
seyreltildi. Kareler algılamadan önce, iki biçimde atıldı: düzenli adımla
ve düzensiz olarak (üç tohum). Doğruluk üç noktada ölçüldü:

- **B0:** değişiklikten önce
- **B1:** kural, öznitelik ve izleyici sabitleri saniyeye çevrildikten
  sonra
- **B2:** TCN girdisi 25 Hz'lik zaman ızgarasına (50 nokta, 1,96 sn)
  yeniden örneklendikten ve model kare düşürme artırımıyla (15 / 10 /
  5 FPS) yeniden eğitildikten sonra

Holdout, ham adaylar üzerinden F1. 10 ve 5 FPS sütunları düzensiz kaybın
üç tohum ortalamasıdır:

| Mod | Ölçüm | Özgün | 10 FPS | 5 FPS |
|---|---|---|---|---|
| kural | B0 | 0,41 | 0,16 | 0,00 |
| kural | B1 (= B2) | 0,37 | 0,32 | 0,13 |
| hibrit | B0 | 0,67 | 0,17 | 0,00 |
| hibrit | B2 | **0,67** | **0,59** | **0,47** |

Düzenli seyreltmede hibrit B2 10 FPS'te 0,62, 5 FPS'te 0,54 verir.
Spark süzgecinden sonra hibrit F1'i B0'da 0,57 / 0,10 / 0,00, B2'de
0,48 / 0,35 / 0,24'tür.

Hız başına ayrı tutulan eğitim doğrulamasında yeni modelin makro F1'i
özgün hızda 0,719, 15 FPS'te 0,702, 10 FPS'te 0,714, 5 FPS'te 0,707'dir.
Model girdisi kare hızından fiilen bağımsızdır.

**Bedeli.** Özgün hızda iki küçük gerileme ölçüldü. İkisi de aynı
mekanizmadan doğuyor: 30 FPS'lik kliplerde eski kare tabanlı pencereler
zamanca %17 kısaydı.

- Kural modunun F1'i 0,41'den 0,37'ye iniyor. Eşiğin hemen üstündeki iki
  aday kayboluyor.
- Süzgeçli hibrit F1'i 0,57'den 0,48'e iniyor; düşüşün tamamı FIGHT'tan
  geliyor. Holdout FIGHT klipleri BIT-Interaction'dan, 30 FPS ve
  1,2–2,9 sn uzunluğunda. Eski pencere (50 kare = 1,67 sn) bu kliplere
  sığıyordu; yeni pencere (1,96 sn) en kısalarına hiç sığmıyor, ötekilerde
  daha az model kararı bırakıyor.

Bu bir değerlendirme yapaylığı olarak kabul edildi. Canlı kamerada bedeli,
modelin kavga başladıktan ~0,3 sn daha geç karar vermesidir. Pencere
uzunluğu holdout sonucuna bakılarak yeniden seçilmedi; seçilseydi holdout
ayar kümesine dönüşürdü.

**Sınır.** Seyreltme çevrimdışıdır. Tam yığında 10 FPS'te canlı doğruluk
ölçümü yapılmamıştır. Eğitimde izleyici bütün kareleri görür,
değerlendirmede ise yalnız tutulan kareleri; bu fark B2'ye dahildir.

> Not: §4.1 ve §4.3'teki tablolar kare tabanlı eski modele aittir. Yeni
> modelin holdout hibrit sayıları B2'nin özgün hız satırıdır: TP 27,
> FP 10, FN 17; F1 0,67 (FALL 0,83, RUN 0,52, FIGHT 0,67).

## 4.6 Düşme sonrası izleme: "kalkamadı" (Aşama 13.4)

> Taslak (2026-11-26). Tasarım `docs/ASAMA13_4_PLAN.md`, ölçümler
> `docs/DURUM.md` "Aşama 13.4". Açık veri kümelerinde 25 sn yerde kalan
> kimse yok (en uzunu ~17 sn); karar yalnız deneme klipleriyle sınandı.

**Sorun.** FALL kuralı ve TCN anlık bir darbeyi yakalar; düşmeden sonra ne
olduğuna bakılmaz. Oysa yaşlı bakımında asıl tehlike düşmenin kendisi
değil, kişinin kalkamamasıdır. Sistem düşen kişiyi bir süre izler ve olaya
bir sonuç ekler: kalkamadı (`down`), kalktı (`recovered`) ya da belirsiz
(`unknown`). Kalkamadıysa ikinci bir bildirim gider, kalktıysa olayın
önemi bir kademe iner. İlk alarm bundan etkilenmez; aynı gecikmeyle
(~7,5 sn) gider.

**Karar süresi: 25 sn.** Gerçek düşmelerde bele takılı sensörle ölçülen
dinlenme süresi, ayağa kalkabilenlerde ortanca 10,5 sn, kalkamayanlarda
34,5 sn'dir; 24,5 sn'den uzun dinlenme kalkamamayı öngörür (AUC 0,796)
[Schwickert 2018]. Görüntü tabanlı sistemlerde kullanılan kısa süreler
(ör. >3 sn yatay + >2 sn düşük hareket [ElderFallGuard 2025]) düşmenin
olup olmadığını onaylamak içindir; kalkabilme sorusunu yanıtlamaz ve
kalkabilenlerin çoğunu "kalkamadı" sayardı.

**Karar duruşa bakar, harekete bakmaz.** Gerçek düşme videolarında düşme
sonrası evre çoğu kez hareketsizlik değildir [BMC Geriatr 2013]; kalkmayı
deneyip başaramayanlar kalkabilenlerden daha çok gövde hareketi yapar
[Schwickert 2018]. Hareketsizlik şartı tam da yerde çabalayan kişiyi
kaçırırdı. Hareket yalnız raporlanır.

**Duruş.** Yatay: gövde eğimi FALL eşiğinin (45°) üstünde. Ayakta: eğim
altında ve kutu yüksekliği düşmeden önceki ayakta yüksekliğin en az
0,88'i. Eşik vücut oranlarından seçildi: sandalyede oturan kişinin baş
tepesi yerden yaklaşık 0,76 boy, ayakta 1,0 [Winter 2009]. "Kalktı" için
kişinin kesintisiz 2 sn ayakta görülmesi gerekir.

**Hata iki yöne eşit değildir.** Yerde oturup kalkamayan biri "kalktı"
sayılırsa acil durum kaçar. Oturan biri "kalktı" sayılmazsa olay yalnızca
bugünkü gibi kritik kalır. Bu yüzden sandalyeye oturan kişi "kalktı" değil
"belirsiz" alır. Son görüldüğünde yerde olan ve kalktığı görülmeyen kişi,
bir daha hiç görülmese de "kalkamadı" alır.

**İz sürekliliği varsayılamaz.** Elde var olan iz dosyalarında düşen
kişinin izi URFD'de 30 klibin 16'sında, CASIA'da düşme anı bulunan 8
klibin 4'ünde düşmeden hemen sonra kayboluyor. Bir kısmında yerde yatan
kişi birkaç saniye sonra aynı yerde yeni bir iz kimliğiyle yeniden
algılanıyor. İzleyici bu yüzden kaybolan izin yerine, düşme yerinde ilk
kez görülen yeni izi devralır.

**Model adayı inişten önce gelir.** Duman testinde TCN, bayılma
kliplerinde FALL adayını kişi henüz ayaktayken üretti; kişi bir klipte
4,8 sn sonra yere indi. İzleme ilk adayda başlasaydı kişi ayakta görülüp
yanlışlıkla "kalktı" sayılacaktı. Bu yüzden aday izlemeyi yalnız
silahlar; süre ilk yatay karede başlar. Spark oturum boşluğu (3 sn) içinde
iniş görülmezse sonuç verilmez.

**Uçtan uca.** Canlı yığında (`fall_01`, 10 sn'lik kısa karar süresiyle)
olay 7,3 sn'de yazıldı, sonuç 10 sn sonra olaya işlendi ve Telegram'a iki
mesaj gitti. Sonucun olaydan önce geldiği yarış durumu sentetik
mesajlarla denendi: sonuç bekletildi, olay yazılınca uygulandı.

**Sınırlar.**
- Sabitler sensör çalışmasından ve vücut oranlarından alındı; kameraya
  özgü doğrulama yapılamadı (uygun açık veri bulunamadı).
- Eğik ve tepeden görünümde yatan kişinin kutusu geniş görünmeyebilir;
  CASIA'nın eğik görünüm kliplerinin birinde kişi yatay sınıflanmadı ve
  sonuç verilmedi.
- Yerde dik oturan ve kalkamayan kişi "belirsiz" alır.
- İz kaybolunca düşme yerinde beliren bir yardımcı devralınıp ayakta
  görülürse sonuç "kalktı" olur.

## 4.7 Yön ihlali ve bölgede koşma (Aşama 13.5)

> Taslak (2026-11-26). Tasarım `docs/ASAMA13_5_PLAN.md`, ölçümler
> `docs/DURUM.md` "Aşama 13.5". Yalnız pilot kliplerle sınandı.

**Yön ihlali.** Panelde bir bölge ve o bölgede izin verilen yön (ok)
çizilir. Ayağı bölgede olan kişinin son 1 sn'deki net yer değiştirmesi,
okun tersi yönünde en az 0,25 boy/sn ise ve hareket okun tersinden en
fazla 60° sapıyorsa olay üretilir. Seçimlerin gerekçesi:

- 1 sn: yaklaşık bir adım döngüsü; net yer değiştirme adım içindeki
  salınımı götürür.
- 0,25 boy/sn: yavaş yürüyüşün (~0,4 boy/sn) altında. Yürüyen herkes
  geçer, yerinde duran ve ayak noktası titreyen kişi geçmez. Hız boy
  cinsinden olduğu için kameradan uzaklık etkisizdir.
- Karşılaştırma piksel uzayında yapılır: koordinatlar 0–1 normalize
  tutulduğu için 16:9 karede açılar bozulur (normalize uzayda 45° görünen
  bir hareket pikselde 60,6°'dir).

**Bölgede koşma.** Koşu adayı veren kişinin ayağı yasak bölgedeyse aday
"bölgede koşma" olur (önem orta yerine yüksek). Çeviri hakemden sonra
yapılır; böylece modelin koşu kararı da kapsanır. Değerlendirme betikleri
çeviriyi görmez, koşu ölçümleri önceki aşamalarla karşılaştırılabilir
kalır.

**Okurken bulunan eksik.** Panelde çizilen bölgeler görü hattına hiç
ulaşmıyordu; görü yalnız başlangıçta verilen dosyayı okuyordu. Pilot
bölgeler aynı dosyadan veritabanına tohumlandığı için fark edilmemişti.
Görü artık bölgeleri eşiklerle birlikte 5 sn'de bir API'den çeker.

**Duman testi** (pilot klipler, tam kareyi kaplayan yön bölgesi, ok bir
kez sağa bir kez sola). Tek yönde yürüyen kişi (`normal_01`) yalnız bir
yönde olay üretti: ters hız ortancası 0,38 boy/sn. Yön değiştiren
kişiler iki koşuda da farklı anlarda olay üretti. Uçtan uca koşuda panel
API'sinden eklenen yön bölgesi görüye ulaştı ve `WRONG_DIRECTION` olayı
yazıldı.

**Sınırlar.**
- Hareketli kamerada görüntü kayar ve yön ihlali üretir (`zone_01`'in 28.
  saniyeden sonrası). Koruma §4.10'da.
- Sabitler yürüme biyomekaniğinden; etiketli yön ihlali verisiyle
  doğrulanmadı.
- Koşarak yasak bölgeye giren kişi hem bölge ihlali hem bölgede koşma
  olayı üretir; olay birleştirme yapılmadı.

---

## 4.8 Açık veri kümeleriyle değerlendirme (Aşama 14B) — bitmiş sistem

Kendi çekimimiz yerine, önceden etiketlenmiş ve başka araştırmacıların
çektiği kümeler kullanıldı. Üstünlüğü: etiketi biz koymadık ve ölçüm
yinelenebilir. Eksiği: kullanıcının kendi kamerasını temsil etmez.

| küme | görüntü | bu çalışmadaki görevi |
|---|---|---|
| GMDCSA-24 | 160 klip (79 düşme, 81 günlük hareket), ev içi | kişi 1–2 eğitim, **kişi 3–4 test** |
| BEHAVE | 8 klip, açık alan, 5 koşu + 6 kavga etiketi | **yalnız test** (etiketli 6 klip, 35,4 dk) |
| CAVIAR koridor | 52 klip, alışveriş merkezi | yarısı eğitim (NORMAL), **yarısı test** (28,9 dk) |
| Surveillance Camera Fight | 300 klip, güvenlik kamerası | çift modeli eğitimi ve küme dışı sınama |
| ChokePoint P1E | 25 kişi, 3 kamera | yüz tanıma ve ReID (§4.9) |

**Kural / model / hibrit, eğitimde görülmeyen klipler.** Olay düzeyi:
gerçek karar kodu ve Spark süzgecinden sonra. "Etiketsiz": aynı türden bir
etiketle (±1 sn) örtüşmeyen olay.

| | kural | model | hibrit |
|---|---|---|---|
| düşme, GMDCSA-24 (38 klip) | 19 | 30 | **31** |
| koşu, BEHAVE (5 olay) | **5** | 1 | **5** |
| kavga, BEHAVE (6 olay) | 0 | **6** | **6** |
| **yakalanan, toplam (49)** | 24 (0,49) | 37 (0,76) | **42 (0,86)** |
| günlük klipte yanlış düşme (42 klip) | **2** | 8 | 8 |
| BEHAVE, 35,4 dk: etiketsiz düşme / koşu / kavga | 0 / 13 / 1 | 5 / 10 / 15 | 5 / 19 / 16 |
| koridor, 28,9 dk: etiketsiz düşme / koşu / kavga | 3 / 1 / 0 | 0 / 2 / 3 | 3 / 3 / 3 |

- İki yol birbirini tamamlıyor: kural kavgayı hiç, model koşuyu neredeyse
  hiç yakalamıyor. Hibritin gerekçesi budur.
- Bedeli yanlış alarm: 64 dakikalık yürüyüş ve kalabalık görüntüsünde
  etiketsiz olay kuralda 18, modelde 35, hibritte 49. Yanlış alarm **çözülmüş
  değildir**.
- BEHAVE'deki etiketsiz koşuların bir bölümü gerçekten koşan, etiketlenmemiş
  kişilerdir: zemin kalibrasyonu açılınca 19 olay 9'a iniyor, kalan 9'un hızı
  2,9–5,0 m/sn. Etiketler değiştirilmedi.
- Kesinlik ve F1 verilmiyor: uzun bir kavga birden çok doğru olay ürettiği
  için olay düzeyi kesinlik olduğundan iyi görünür.
- 5 koşu ve 6 kavga azdır; "5/5" ve "6/6" kusursuzluk değil, örneğin
  küçüklüğü olarak okunmalıdır.

**Oyalanma.** İlk kez ölçüldü (CAVIAR koridor, 17 olay): **3 / 17**. Ölçüm,
kuralın canlıda hiçbir zaman olaya dönüşemediğini de gösterdi: aday 10
saniyede bir üretiliyor, Spark 3 saniyelik oturumda en az iki aday istiyordu
(0 / 17). Düzeltmeden sonra kalan kaçırmaların başlıca nedeni tespit:
80–110 px boyundaki kişiler karelerin çoğunda bulunamıyor, 150 px
üstündekiler %96–100 bulunuyor (kaynak 384x288).

**Doğruluğu değiştiren üç bulgu**

1. *Etiket hatası.* CASIA düşme kliplerinde yürüyüş kısmı da düşme
   etiketliydi. Model ayakta duran insana ortanca 0,92 güvenle "düşme"
   diyordu; güven eşiği bunu ayırmaz. Penceredeki hareket şartı ve etiket
   düzeltmesi eklendi.
2. *Sıradan görüntü eksikliği.* Yanlış alarmı azaltan, düzeltilmiş etiket
   değil, eğitime eklenen sıradan kalabalık görüntüsü oldu. Üç başlangıcın
   ortalaması, koridor test yarısı: yanlış kavga 71 → 12 sn, yanlış koşu
   40 → 11 sn. Ama görülmemiş kamerada (BEHAVE) aynı kazanç yok.
3. *Tek kişiye bakan model kavgayı ayıramaz.* TCN karşıdaki kişiyi görmez.
   Yakın her çifti 21 ortak öznitelikle puanlayan küçük bir model eklendi.
   Kümenin tamamı eğitimden çıkarıldığında ayırma (AUC): UT-Interaction
   0,73 → 0,84, BIT-Interaction 0,52 → 0,74, güvenlik kamerası 0,59 → 0,67.
   BEHAVE'de yanlış kavga 46 → 16 olay, yakalanan 6 / 6.

**Sınırlar**
- Test kümelerine tümüyle kör kalınmadı: hareket şartının ölçütü, koşu
  eşiği (1,90) ve düşük kare hızlı eğitim kopyaları BEHAVE ya da GMDCSA-24
  sonucu görüldükten sonra seçildi. Kavga eşikleri (uzuv hızı, çift
  modeli) BEHAVE'e bakılmadan, dışarıda bırakılan kümelerde seçildi.
- Koridor sonucu aynı kameranın başka sahneleri içindir; görülmemiş kamera
  için BEHAVE'e bakılmalıdır.
- Yakın temas hâlâ zor: UT-Interaction'da kavga olmayan 60 klibin
  (tokalaşma, sarılma, işaret etme) 33'ünde yanlış alarm var.
- Karanlıkta düşme ilk sistemde 9 / 16 idi (aydınlıkta 37 / 45); son
  modelle ışığa göre ayrı ölçülmedi.

## 4.9 Yüz tanıma ve yeniden tanıma (Aşama 15 ve 14B)

Bilinen kişiler için bildirim bastırılır; düşme ve bölgede koşma bunun
dışındadır.
ChokePoint'te kapıdan geçen 25 kişi, gerçek hat, kayıt birinci geçişten,
sorgu ikinci geçişten. 4 kişilik galeri, eşik 0,40:

| kayıt, sorgu | tanınan | yabancının bilinen sayılması |
|---|---|---|
| 3 fotoğraf, bütün geçiş (75 iz) | 1,00 | %0,7 |
| 3 fotoğraf, yüz 40–60 px (57 iz) | 0,81 | %0,4 |
| 1 fotoğraf, yüz 40–60 px | 0,65 | 0 |
| 3 fotoğraf, yüz 20–40 px (15 iz) | 0,40 | 0 |

- Tipik gözetim açısında yüz 9–17 px'tir; yüz tanıma yalnız kapı girişi gibi
  yakın kamerada işe yarar. En küçük yüz 40 px'e sabitlendi.
- Hiçbir iz başka bir kayıtlı kişiyle karıştırılmadı (75 / 75).
- **Görünümle yeniden tanıma yetersiz:** aynı kamerada AUC 0,77, farklı
  kamerada 0,68; 25 kişi arasından doğru kişi ilk sırada 40 / 75. Kişi
  ~360 px yüksek ve kıyafet aynı olduğu için kısıt çözünürlük değil modeldir.
  Hatta bağlanmadı.
- Sınır: aynı gün, aynı kapı, aynı ışık; canlılık denetimi yok.

## 4.10 Kamera geometrisi (Aşama 17)

- **Hareketli kamera koruması.** Kamera bölgelerin çizildiği görünümden
  ayrılınca bölge kuralları askıya alınır. PTZ klibinde (`zone_01`) kamera
  başka yöne bakarken bölge adayı 444 → 37; kalan 37 aday ilk 1,5
  saniyede (tepki süresi). Ev konumundaki adaylar birebir aynı. Maliyeti
  ölçüm başına ~1 ms, saniyede iki kez.
- **Zemin kalibrasyonu.** Dört nokta ile görüntü metreye çevrilir ve 2,0
  m/sn altında koşu üretilmez: BEHAVE'de etiketsiz koşu 19 → 9 olay,
  yakalanan 5 / 5. Kalibrasyon ile hız ölçüsü aynı noktalardan geldiği için
  bu bağımsız bir doğrulama değildir.
- Gerçek PTZ kamera ve ön ayara göre bölge seçimi denenmedi.

## 4.11 Büyük dil modeliyle olay doğrulaması (Aşama 14.5 ve 14B)

Olayın üç karesi, yüzler mozaiklenerek, `gemini-3.5-flash-lite` modeline
gönderilir ve olayın gerçekten görülüp görülmediği sorulur. §4.8'in test
kliplerindeki 123 olaydan 122'si yanıtlandı:

| | olay | evet | belirsiz | hayır |
|---|---|---|---|---|
| etiketle örtüşen | 66 | 61 | 2 | **3** |
| etiketsiz | 56 | 17 | 12 | **27** |

- "Hayır" denen olayı silmek yanlışın 27 / 56'sını, ama gerçeğin de 3 /
  66'sını silerdi. Kural ölçümden önce yazılmıştı: gerçek olay kaçırılıyorsa
  silme açılmaz. Bu yüzden yanıt yalnız **önemi bir basamak düşürür**.
- Silinecek üç gerçek düşme de yatağa düşmedir.
- Model kavgayı ayırmada zayıf: etiketsiz 18 kavga olayının 10'una "evet".
- Yanıt ortanca 2,4 sn. Ücretsiz katmanda ilk geçişte 123 isteğin 16'sı
  yanıtsız kaldı; bu durumda olay olduğu gibi bildirilir.
- **Gizlilik:** izleyicinin o an kaçırdığı kişinin yüzü ilk sürümde açık
  kalıyordu (123 görselin en az 8'i). İki ek örtme katmanıyla düzeltildi ve
  ölçüm baştan yapıldı. Açık veri kümesi dışında görüntü gönderilmemişti.
  Kalan: izi olmayan, yandan görünen kişinin 8–10 px'lik yüzü.

---

## 5. Eğitim veri kümesi

1080 klip, 193 MB. `scripts/fetch_datasets.py` ile yeniden üretilebilir.
Son model buna ek olarak GMDCSA-24 kişi 1–2 ve CAVIAR koridorun yarısıyla
eğitildi (`eval/open_train.py`); doğrulama makro F1'i 0,80. Bu sayı aşağıdaki
§4.3 tablosuyla karşılaştırılmaz: doğrulama kümesi değişti.

| Sınıf | Klip | Pencere | Kaynak dağılımı |
|---|---|---|---|
| NORMAL | 600 | 2726 | casia, bitint, utint, ucarg (yer kamerası), URFD adl |
| FALL | 66 | 262 | casia 36 + URFD fall 30 |
| RUN | 144 | 195 | casia `run` 48 + ucarg ground 96 |
| FIGHT | 270 | 1236 | bitint 150 + utint 60 + casia 12 + ucarg ground 48 |

Kaynak seçimi klipler **açılıp bakılarak** yapıldı; elenenler ölçümle elendi:
`virat` (64x64 piksel kırpma, kişi görünmüyor), `uccrime` (kesilmemiş, süre
medyanı 92.7 sn), `okutama`/`ucaerial`/`ucarg _aerial_` ve `_rooftop_` (kuş
bakışı), SPHAR içindeki `caviar`/`livevid` (kesilmemiş), `casia _jump_` (eylem zıplama).

38 klip kaynağında bozuktur (`moov atom not found`); yerel dosya boyutları
depodakiyle birebir aynıdır, yani indirme kesintisi değildir.

---

## 6. Tutmayan hedefler ve açık sorular

Bunlar gizlenmez; tezin dürüstlüğü buradadır.

| Konu | Durum |
|---|---|
| **FIGHT** | Holdout'ta 0.07 → 0.80 (Aşama 11), görülmemiş kümede 6 / 6 (§4.8). Kavgayı kural değil çift modeli tespit eder. Yanlış alarm açık: BEHAVE'de 35 dakikada 16 olay; tokalaşma ve sarılma zor |
| **LOITERING duyarlılığı** | Ölçüldü ve düşük: 3 / 17 (§4.8). Başlıca neden küçük (80–110 px) kişilerin bulunamaması; yüksek çözünürlüklü kamerada ölçülmedi |
| **Yanlış düşme** | İlk model pilot alanda 12 sahte FALL veriyordu (§4.4). Son sistem 42 günlük klibin 8'inde hâlâ yanlış düşme veriyor (§4.8) |
| **Uçtan uca alarm gecikmesi** | Ölçüldü (§3.7): medyan 7,58 sn. Dizüstü kamerasıyla değil, gerçek zamanlı akıtılan pilot klibiyle |
| **ReID kalitesi** | Yeniden tanıma ölçüldü, yetersiz (§4.9). Kalabalıkta kimlik değişimi sayısı ölçülmedi |
| **En büyük dosya < 150 satır** | Tutmadı: `vision/camera.py` 542 satır. Aşama dosyaları hedefte, kamera hattının kendisi değil |
| **RTSP** | Kod yolu var, donanım yok, hiç denenmedi |
| **Hareketli / PTZ kamera** | Koruma eklendi (§4.10): kamera dönünce bölge kuralları ve koşu susar. Bedeli: o sırada gerçek koşu da bildirilmez. Gerçek PTZ kamerayla denenmedi |
| **Doğruluğun kare hızına bağımlılığı** | Düzeltildi (§4.5, Aşama 13.3): hibrit holdout F1 10 FPS'te 0,17 → 0,59, 5 FPS'te 0 → 0,47. Bedeli özgün hızda kısa FIGHT kliplerinde süzgeçli F1 0,57 → 0,48. Tam yığında canlı doğruluk ölçülmedi |
| **"Kalkamadı" kararı** | 25 sn yerde kalan kimse açık verilerde yok; doğrulanmadı (§4.6) |
| **8 saat kesintisiz koşu** | Yapıldı (§3.5): 8.0 saat, 4 kamera, FPS sapması +0.6%. Diskin sınırsız büyümesi saklama politikasıyla kapatıldı (§3.6) |

---

## 7. Kaynakça

### Veri kümeleri

Eğitim verisi SPHAR üzerinden toplanmıştır; SPHAR kendisi on bir ayrı
kümenin derlemesidir. Bu projede kullanılan alt kaynaklar ve lisansları:

- **SPHAR** — Melde, A. (2020). *Surveillance Perspective Human Action
  Recognition Dataset.* github.com/AlexanderMelde/SPHAR-Dataset. Derleme ve
  betikler GNU GPL v3; videolar özgün kaynaklarının lisansına tabidir.
- **CASIA Action Database** — Institute of Automation, Chinese Academy of
  Sciences. Yazar izniyle kullanım.
- **BIT-Interaction** — Kong, Y., Jia, Y., Fu, Y. (2012). *Learning Human
  Interaction by Interactive Phrases.* ECCV. Ticari olmayan kullanım.
- **UT-Interaction** — Ryoo, M. S., Aggarwal, J. K. (2010). *UT-Interaction
  Dataset*, ICPR contest on Semantic Description of Human Activities (SDHA).
  MIT lisansı.
- **UCF-ARG** — UCF Center for Research in Computer Vision. Yalnızca
  araştırma amaçlı kullanım. Bu projede yalnız **yer kamerası** görüntüleri
  kullanılmıştır.
- **UR Fall Detection (URFD)** — Kwolek, B., Kepski, M. (2014). *Human fall
  detection on embedded platform using depth maps and wireless
  accelerometer.* Computer Methods and Programs in Biomedicine, 117(3).
  Ticari olmayan akademik kullanım. Kare bazlı düşme etiketleri bu kümenin
  kendi CSV dosyalarından alınmıştır. Sayfa 489–501,
  doi:10.1016/j.cmpb.2014.09.005.
- **GMDCSA-24** — Alam, E., Sufian, A., Dutta, P., Leo, M., Hameed, I. A.
  (2024). *GMDCSA-24: A dataset for human fall detection in videos.* Data in
  Brief, 57, 110892. doi:10.1016/j.dib.2024.110892. Veri:
  doi:10.5281/zenodo.13354453. CC BY 4.0. (İndirilen sürümde 79 düşme, 81
  günlük klip var; makalenin özetinde 81 / 79 yazıyor olabilir, teze
  girmeden bakılmalı.)
- **CAVIAR** — CAVIAR Test Case Scenarios, EC Funded CAVIAR project / IST
  2001 37540. homepages.inf.ed.ac.uk/rbf/CAVIAR/. CC BY-SA. (Küme, bu
  teşekkür cümlesiyle anılmasını istiyor.)
- **BEHAVE** — Blunsden, S., Fisher, R. B. (2010). *The BEHAVE video dataset:
  ground truthed video for multi-person behavior classification.* Annals of
  the BMVA, 2010(4), 1–12. (Makalenin PDF başlığında 2009, s. 1–13 yazıyor;
  Edinburgh kaydı esas alındı.) Araştırmaya serbest, atıf şart.
- **Surveillance Camera Fight Dataset** — Aktı, Ş., Tataroğlu, G. A., Ekenel,
  H. K. (2019). *Vision-based Fight Detection from Surveillance Cameras.*
  IPTA 2019, İstanbul. doi:10.1109/IPTA.2019.8936070. MIT.
- **ChokePoint** — Wong, Y., Chen, S., Mau, S., Sanderson, C., Lovell, B. C.
  (2011). *Patch-based Probabilistic Image Quality Assessment for Face
  Selection and Improved Video-based Face Recognition.* CVPR Workshops.
  doi:10.1109/CVPRW.2011.5981881. CC BY-NC 4.0. (Sayfa: kümenin sayfası
  81–88, IEEE kaydı 74–81; IEEE Xplore'dan bakılmalı.)

### Yöntem ve kütüphaneler

- **[Schwickert 2018]** Schwickert, L., Klenk, J., Zijlstra, W., ve ark.
  (2018). Reading from the Black Box: What Sensors Tell Us about Resting
  and Recovery after Real-World Falls. *Gerontology*, 64(1), 90–95.
  doi:10.1159/000478092. (Yalnız özet okundu; tam metin okunmalı.)
- **[BMC Geriatr 2013]** Vlaeyen, E., Deschodt, M., Debard, G., Dejaeger,
  E., Boonen, S., Goedemé, T., Vanrumste, B., Milisen, K. (2013). Fall
  incidents unraveled: a series of 26 video-based real-life fall events in
  three frail older persons. *BMC Geriatrics*, 13, 103.
  doi:10.1186/1471-2318-13-103. (Tam metin okunmalı.)
- **[ElderFallGuard 2025]** Riahi, T., Bappy, M. A. H., Islam, M. M.
  ElderFallGuard: Real-Time IoT and Computer Vision-Based Fall Detection
  System for Elderly Safety. arXiv:2505.11845.
- **[Winter 2009]** Winter, D. A. (2009). *Biomechanics and Motor Control
  of Human Movement* (4. baskı). Wiley. (Vücut parçası oranları; sayfa
  numarası doğrulanmalı.)
- **YOLO26-pose / Ultralytics** — tek geçişli kutu + iskelet çıkarımı.
- **BoT-SORT** — Aharon, N., Orfaig, R., Bobrovsky, B. (2022). *BoT-SORT:
  Robust Associations Multi-Pedestrian Tracking.*
- **TCN** — Bai, S., Kolter, J. Z., Koltun, V. (2018). *An Empirical
  Evaluation of Generic Convolutional and Recurrent Networks for Sequence
  Modeling.*
- **YuNet** (yüz bulma) — Wu, W., Peng, H., Yu, S. (2023). *YuNet: A Tiny
  Millisecond-level Face Detector.* Machine Intelligence Research, 20(5),
  656–665. doi:10.1007/s11633-023-1423-y.
- **SFace** (yüz tanıma) — Zhong, Y., Deng, W., Hu, J., Zhao, D., Li, X.,
  Wen, D. (2021). *SFace: Sigmoid-Constrained Hypersphere Loss for Robust
  Face Recognition.* IEEE Transactions on Image Processing, 30, 2587–2598.
  doi:10.1109/TIP.2020.3048632.
- **One-Euro filtresi** — Casiez, G., Roussel, N., Vogel, D. (2012). *1€
  Filter: A Simple Speed-based Low-pass Filter for Noisy Input in
  Interactive Systems.* CHI.
- **Apache Kafka**, **Apache Spark Structured Streaming**, **FastAPI**,
  **PostgreSQL**, **MongoDB**, **OpenCV**, **PyTorch**.

> Künye ayrıntıları (cilt, sayfa, DOI) teze girmeden önce özgün yayından
> doğrulanmalıdır; buradaki liste hangi çalışmanın atfedileceğini gösterir,
> biçimlendirilmiş kaynakça değildir.
