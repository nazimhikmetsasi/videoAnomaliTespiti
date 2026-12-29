# Tez Metni — Değiştirilecek Bölümler

Bu belge, `tez final raporu son hal.docx` içinde **doğrudan yerine
konacak** hazır metindir. İki iş var:

1. **§4.1'in değişmesi.** Mevcut metin dört regresyon istatistiği
   (MAE 0.1245, MSE 0.0467, RMSE 0.2161, R² 0.9412) "elde edilen bulgular"
   diye sunuyor. Bu sayılar üretilemez ve üretilmemiştir; yerlerine ölçülmüş
   sınıflandırma metrikleri geçiyor.
2. **Yeni bir alt bölüm.** "Yöntem Değişiklikleri ve Gerekçeleri" — tez
   metninde seçilen teknolojilerle kurulan sistemin farklarını ölçümle
   açıklar.

Bütün sayılar `docs/TEZ.md`'den gelir ve orada hangi koşulda ölçüldükleri
yazılıdır. 2026-12-28'de bitmiş sistemin sayılarıyla güncellendi; yalnız
24 saatlik koşunun (§4.1.5) sayıları eksik.

---

## Neden §4.1 değişmek zorunda

Mevcut metin şunu söylüyor:

> Ortalama Mutlak Hata (MAE): 0.1245. Bu değer, modelin tahmin ettiği eklem
> koordinatları ile gerçek koordinat matrisleri arasındaki mutlak sapmanın
> oldukça düşük olduğunu göstermektedir.

Üç ayrı sorun var:

**Birincisi, ölçülemez.** MAE/MSE/RMSE hesaplamak için kare bazında
**gerçek referans eklem koordinatı** gerekir. Elimizdeki hiçbir veri
kümesinde bu yok: pilot klipler saniye bazlı *olay* etiketlidir, URFD kare
bazlı *sınıf* etiketlidir. İkisi de keypoint koordinatı vermez.

**İkincisi, R² yanlış metrik ailesinden.** Belirlilik katsayısı bir
regresyon modelinin açıkladığı varyans oranıdır. Bu sistemde regresyon
modeli yoktur; TCN bir **sınıflandırıcıdır** ve dört sınıf üzerinde softmax
üretir. "Davranış değişimlerini %94.12 oranında açıklamak" cümlesinin
karşılığı olan bir hesap yoktur.

**Üçüncüsü, rapor bu sayıların ölçüm olmadığını kendi içinde söylüyor.**
§4.4 aynı raporda "gelecek dönem fiziksel olarak kodlanacak" diyor; §4.1'in
girişi de bulguların "simülasyona dayalı ön bulgular" olduğunu belirtiyor.
Dolayısıyla dört sayı literatür/simülasyon tahminidir. Sorun sayıların
kendisi değil, **ölçülmüş gibi sunulmalarıdır.**

Jüri "bu MAE'yi hangi referans koordinat kümesine karşı hesapladınız"
diye sorarsa savunulabilir cevap yoktur. Bu yüzden değiştirilmelidir —
üstelik yerine konacak sayılar daha güçlüdür, çünkü gerçekten ölçülmüştür.

---

## YERİNE KONACAK METİN — § 4.1

> **4.1. Uygulanan Sistemin Ölçülen Başarım Bulguları**
>
> "Profesyonel Yazılım Geliştirme I" döneminde bu bölümde raporlanan
> değerler, sistem henüz kodlanmadığı için literatür taramasına ve
> simülasyona dayalı ön kestirimlerdi. Bu dönemde sistem uçtan uca
> gerçeklendiğinden, söz konusu kestirimler yerini uygulamadan doğrudan
> alınan ölçümlere bırakmıştır.
>
> Ön kestirimlerde kullanılan regresyon hata metrikleri (MAE, MSE, RMSE ve
> belirlilik katsayısı R²) gerçeklenen sistem için **uygun metrik ailesi
> değildir** ve bilinçli olarak terk edilmiştir. Bunun iki nedeni vardır.
> Birincisi, bu metrikler kare bazında gerçek referans eklem koordinatı
> gerektirir; çalışmada kullanılan veri kümelerinin hiçbiri keypoint
> koordinatı etiketi içermez (pilot klipler saniye bazlı olay etiketli, UR
> Fall Detection kümesi kare bazlı sınıf etiketlidir). İkincisi, R² bir
> regresyon modelinin açıkladığı varyans oranıdır; gerçeklenen sistemde
> regresyon modeli bulunmamakta, zamansal evrişimli sinir ağı dört sınıf
> üzerinde **sınıflandırma** yapmaktadır. Bu nedenle başarım, sınıflandırma
> problemine uygun olan kesinlik (precision), duyarlılık (recall) ve F1
> ölçütleriyle raporlanmıştır.
>
> **Ölçüm ortamı.** Bütün ölçümler NVIDIA RTX 3050 Laptop (4 GB) ekran
> kartı, Windows 11 ve Python 3.11 ortamında alınmıştır. Görü süreci ana
> makinede yerel olarak, PostgreSQL, MongoDB, Apache Kafka, Apache Spark ve
> FastAPI servisleri Docker konteynerlerinde çalıştırılmıştır. Çalışmada IP
> tabanlı güvenlik kamerası donanımı kullanılmamış ve özgün çekim
> yapılmamıştır. Hız ve gecikme ölçümleri dizüstü bilgisayarın tümleşik
> kamerası ile altı pilot video klibinde; doğruluk ölçümleri ise araştırmaya
> açık beş veri kümesinde (GMDCSA-24, BEHAVE, CAVIAR, Surveillance Camera
> Fight, ChokePoint) alınmıştır. Etiketlerin başka araştırmacılarca önceden
> konmuş olması, ölçümün yinelenebilmesini sağlar. RTSP akış desteği kod
> düzeyinde mevcut olmakla birlikte donanım bulunmadığından sınanmamıştır ve
> bu, sonuçların açıkça belirtilen bir sınırıdır.
>
> **4.1.1. Davranış sınıflandırma başarımı**
>
> Zamansal evrişimli sinir ağı (TCN), iz başına 50 karelik pencerelerle
> beslenmiş; her kare 53 kanalla temsil edilmiştir (17 eklem noktasının
> sınır kutusuna göre normalize edilmiş x/y koordinatları, 17 güven değeri
> ve ağırlık merkezi hızı). Model 66 116 parametreye sahiptir ve eğitim ile
> doğrulama ayrımı **klip bazında** yapılmıştır; aynı klibin pencereleri
> her iki kümeye birden düşmemiştir.
>
> | Sınıf | Kesinlik | Duyarlılık | F1 | Doğrulama penceresi |
> |---|---|---|---|---|
> | NORMAL | 0,934 | 0,895 | 0,914 | 1761 |
> | FALL | 0,840 | 0,730 | 0,781 | 137 |
> | RUN | 0,765 | 0,940 | 0,843 | 83 |
> | FIGHT | 0,616 | 0,755 | 0,679 | 323 |
> | **Makro F1** | | | **0,804** | |
>
> Pencere başına çıkarım süresi 1,20 milisaniyedir.
>
> Etiket kalitesinin başarıma etkisi iki kez doğrudan ölçülmüştür. UR Fall
> Detection kümesindeki düşme kliplerinin yaklaşık %40'ı düşme öncesi normal
> yürüyüşten oluşmakta, buna rağmen klip düzeyinde tamamı FALL etiketi
> almaktadır. Kümenin kendi **kare bazlı** etiketleri kullanıldığında ilk
> modelde FALL sınıfının kesinliği 0,300'den 0,524'e yükselmiştir. Aynı sorun
> daha sonra CASIA kümesinde de saptanmıştır: ilk model, ayakta duran insanlara
> ortanca 0,92 güvenle düşme kararı vermekteydi. Bu bulgu, veri kümesi
> kalitesinin model mimarisi kadar belirleyici olduğunu göstermektedir.
>
> **4.1.2. Karar katmanı: kural, model ve hibrit karşılaştırması**
>
> Sistemin karar katmanı üç ayrı kipte ölçülmüştür: yalnızca eşik tabanlı
> kural motoru, yalnızca öğrenilmiş modeller ve ikisini birleştiren hibrit
> hakem. Ölçüm, eğitimde kullanılmamış kliplerde ve sistemin gerçek karar
> kodu ile Spark süzgecinden sonra, olay düzeyinde yapılmıştır.
>
> | Ölçüt | Kural | Model | Hibrit |
> |---|---|---|---|
> | Yakalanan düşme (GMDCSA-24, 38 klip) | 19 | 30 | **31** |
> | Yakalanan koşu (BEHAVE, 5 olay) | **5** | 1 | **5** |
> | Yakalanan kavga (BEHAVE, 6 olay) | 0 | **6** | **6** |
> | **Toplam duyarlılık (49 olay)** | 0,49 | 0,76 | **0,86** |
> | Yanlış düşme veren günlük klip (42 klip) | **2** | 8 | 8 |
> | Etiketsiz olay, 64 dakikalık yürüyüş ve kalabalık görüntüsü | **18** | 35 | 49 |
>
> İki yaklaşım birbirini tamamlamaktadır. Kural motoru kavgayı hiç
> yakalayamamakta, öğrenilmiş model ise beş koşunun yalnız birini
> yakalamaktadır; hibrit hakem her iki açığı da kapatmaktadır. Bunun bedeli
> yanlış alarmdır. Güvenlik gözetiminde kaçırılan bir olayın maliyeti gereksiz
> bir uyarınınkinden yüksek kabul edildiğinden hibrit kip varsayılan olarak
> seçilmiştir. Yanlış alarm sorunu bu çalışmada **azaltılmış, ancak
> çözülmemiştir.**
>
> Tablodaki etiketsiz olayların tamamı yanlış alarm değildir: BEHAVE
> kümesindeki etiketsiz koşu olaylarının bir bölümünde kişilerin gerçekten
> koştuğu, zemin kalibrasyonuyla hesaplanan hızdan (2,9–5,0 m/sn) ve
> görüntüden anlaşılmıştır. Etiketler ölçüm lehine değiştirilmemiştir. Koşu ve
> kavga örneklerinin azlığı (5 ve 6) nedeniyle bu sınıflardaki tam yakalama,
> kusursuzluk olarak yorumlanmamalıdır.
>
> Kavga tespiti, ölçümle saptanan iki tasarım hatasının düzeltilmesiyle
> çalışır duruma gelmiştir. İlkinde, kural motorunun "karşılıklı uzuv hızı"
> ölçütünün kavgayı normal hareketten ayırt edemediği görülmüş ve model kararı
> bu ölçütten ayrıştırılmıştır. İkincisinde, tek kişinin iskeletini
> değerlendiren modelin karşıdaki kişiyi görmediği için tokalaşma ile kavgayı
> karıştırdığı anlaşılmıştır. Yakın her çifti 21 ortak öznitelikle (mesafe,
> bileğin karşıdakinin gövdesine uzaklığı ve hızı gibi) değerlendiren küçük bir
> model eklenmiş; görülmemiş kümede yanlış kavga olayı 46'dan 16'ya inmiş,
> yakalanan kavga sayısı değişmemiştir.
>
> **4.1.3. Sınırlar**
>
> *Eğitim ortamına bağımlılık.* Sıradan kalabalık görüntüsünün eğitime
> eklenmesi, aynı kameranın başka sahnelerinde yanlış kavga süresini 71
> saniyeden 12 saniyeye indirmiş; hiç görülmemiş kamerada aynı kazanç
> sağlanmamıştır. Yeni bir kameranın kendi görüntüsüyle uyarlanması gerekir.
>
> *Oyalanma (LOITERING).* Sınıfın duyarlılığı CAVIAR kümesinin alışveriş
> merkezi görüntülerinde ölçülmüş ve düşük bulunmuştur: 17 olayın 3'ü.
> Kaçırmaların başlıca nedeni kural değil tespittir; 80–110 piksel boyundaki
> kişiler karelerin çoğunda bulunamamakta, 150 piksel üstündekiler ise
> %96–100 oranında bulunmaktadır.
>
> *Yakın temas.* Tokalaşma ve sarılma gibi kavga olmayan yakın temaslarda
> yanlış alarm sürmektedir (UT-Interaction, 60 klibin 33'ü).
>
> *Yöntem.* Test kümelerine tümüyle kör kalınmamıştır; bazı ölçütler (hareket
> şartı, koşu eşiği) ilk test sonuçları görüldükten sonra seçilmiştir.
>
> **4.1.4. Gerçek zamanlılık ve kaynak kullanımı**
>
> Sistemin gerçek zamanlı kısıtları karşılayıp karşılamadığı, aşama bazında
> ölçülmüştür (3840x2160 çözünürlüklü klip, 200 kare, tüm katmanlar etkin):
>
> | Aşama | Medyan (ms) | %95'lik dilim (ms) |
> |---|---|---|
> | Ön işleme | 19,0 | 24,1 |
> | Çıkarım | 17,0 | 22,5 |
> | Takip (BoT-SORT + ReID) | 8,4 | 10,0 |
> | Düzleme (One-Euro) | 0,0 | 0,1 |
> | Öznitelik + kural | 0,2 | 2,3 |
> | *— bunun içinde TCN çıkarımı* | *1,6* | *2,5* |
> | **Döngü toplamı** | **44,9** | **56,5** |
>
> Öğrenilmiş karar katmanının maliyeti, toplam döngü süresinin yalnızca
> %3,6'sıdır. Toplu çıkarım (batch inference) kullanımı kare başına çıkarım
> süresini 14,45 ms'den 10,45 ms'ye düşürmüştür (4'lü grup).
>
> Bu tablo ilk gerçeklemeye aittir. Sonraki hızlandırmada çıkarım TensorRT
> ile FP16 duyarlığa alınmış, kare yalnız bir kez küçültülmüş ve API
> bağlantısı kalıcı yapılmıştır. Tek kamerada çıkarım 14–16 ms'den 8,0 ms'ye
> inmiş, bütün servisler açıkken üç kameranın toplam hızı 42–47 FPS'ten 65
> FPS'e çıkmıştır. Düşme sonuçları değişmemiştir. 4K çözünürlüklü klip de
> artık kendi hızında (30 FPS) işlenebilmektedir.
>
> Tespitten alarma kadar geçen süre ortanca 7,6 saniyedir; bunun 5 saniyesi,
> tek karelik gürültüyü eleyen oturum penceresinin tasarım gereği
> beklemesidir.
>
> Dört kameranın tek süreçte eşzamanlı işlenmesiyle panel canlı görüntü
> hızı 26,3 FPS ölçülmüştür. Karşılaştırma amacıyla, aynı işlevi iki ayrı
> model geçişiyle gerçekleyen önceki sürüm 0,67 FPS'te kalmaktadır.
>
> **4.1.5. Uzun süreli çalışma kararlılığı**
>
> Sistem dört kamerayla sekiz saat kesintisiz çalıştırılmış, 60 saniyede bir
> olmak üzere 459 ölçüm alınmıştır.
>
> | Ölçüt | İlk saat | Son saat | Değişim |
> |---|---|---|---|
> | Toplam FPS | 33,2 | 33,4 | +%0,6 |
> | Çıkarım süresi | 13,9 ms | 14,0 ms | +%0,5 |
> | Bellek kullanımı (RSS) | 5804 MB | 6005 MB | +%3,5 |
> | GPU belleği | 791 MB | 898 MB | +%13,6 |
>
> İşleme hızında ve çıkarım süresinde sekiz saat boyunca sapma
> gözlenmemiştir; %1'in altındaki değişim ölçüm gürültüsü düzeyindedir. GPU
> belleğindeki %13,6'lık artış saatlik kırılımda incelendiğinde bellek
> sızıntısı olmadığı görülmektedir: değer üçüncü saatte 898 MB'de
> sabitlenmekte ve kalan beş saat boyunca değişmemektedir; artış CUDA bellek
> ön belleğinin ısınmasından kaynaklanmaktadır. Ana bellekte saatte yaklaşık
> 25 MB'lik salınımlı bir sürüklenme gözlenmiştir. Sekiz saatlik pencerede
> sızıntı **görülmemiştir**; daha uzun süreli ölçüm yapılmadığından kesin
> bir sızıntısızlık iddiasında bulunulmamaktadır.
>
> Uzun koşunun ortaya çıkardığı tek işletimsel engel, kanıt kliplerinin
> saatte 1,3 GB (günde yaklaşık 31 GB) disk tüketmesi olmuştur. Bu sorun,
> klip yaşı, kare yaşı ve toplam boyut tavanını birlikte uygulayan bir
> saklama politikasıyla giderilmiştir.
>
> *(Toplam 24 saatlik parçalı koşunun tablosu ve kamera başına olay sayıları
> buraya eklenecek; parça sayısı ve en uzun parça yazılacak, "kesintisiz"
> denmeyecek. 8 saatlik koşunun olay sayıları kullanılmaz.)*
>
> **4.1.6. Bilinen kişi tanıma**
>
> Kayıtlı kişiler için bildirim bastırılmaktadır; düşme ve bölgede koşma bu
> kuralın dışındadır. ChokePoint kümesinde, bir kapıdan iki kez geçen 25 kişi
> ile ölçülmüştür. Üç fotoğrafla kayıtta kapıdan geçenlerin tamamı, yüzün
> yalnız 40–60 piksel göründüğü uzak karelerde %81'i tanınmış; kayıtsız bir
> kişinin kayıtlı sanılma oranı dört kişilik galeride %1'in altında
> kalmıştır. Tipik gözetim açısında yüz 9–17 piksel olduğundan yüz tanıma
> yalnız kapı girişi gibi yakın kameralarda anlamlıdır. Kayıt ve sorgu aynı
> gün alınmıştır; aylar arası değişim ölçülmemiştir.
>
> **4.1.7. Büyük dil modeliyle olay doğrulaması**
>
> Olayın üç karesi, yüzler bulanıklaştırılarak görüntü anlayan bir dil
> modeline gönderilmekte ve olayın görülüp görülmediği sorulmaktadır. 122
> olayda model, etiketsiz 56 olayın 27'sini reddetmiş; ancak gerçek 66 olayın
> 3'ünü de (üçü de yatağa düşme) reddetmiştir. Ölçümden önce konan kural
> gereği, gerçek olay kaçırıldığı için ret kararı olayı **silmemekte, yalnız
> önemini bir basamak düşürmektedir.**

---

## EKLENECEK YENİ ALT BÖLÜM — § 4.5

> **4.5. Yöntem Değişiklikleri ve Gerekçeleri**
>
> Önceki dönem raporunda belirlenen teknoloji seçimlerinin bir bölümü,
> gerçekleme sürecinde alınan ölçümler doğrultusunda değiştirilmiştir. Bu
> değişiklikler plandan sapma değil, planın **ölçümle sınanmasının** sonucudur;
> her biri aşağıda gerekçesi ve gerekçeyi doğrulayan ölçümle birlikte
> verilmiştir.
>
> **4.5.1. İskelet çıkarımı: MediaPipe Pose yerine tek geçişli poz modeli**
>
> Planlanan mimaride nesne tespiti (YOLO) ve iskelet çıkarımı (MediaPipe
> Pose) iki ayrı model olarak kurgulanmıştı. Bu tasarım her kare için iki
> ayrı ileri besleme geçişi gerektirir. Aynı yaklaşımla gerçeklenen önceki
> sürümde panel canlı görüntü hızı **0,67 FPS**'te kalmıştır; bu değer
> gerçek zamanlı gözetim için kullanılamaz.
>
> Poz tahmini yapabilen tek bir model kullanıldığında sınır kutusu ve eklem
> noktaları **aynı geçişte** üretilmektedir. Ölçülen fark belirleyicidir:
> dört kamera tek süreçte 26,3 FPS ile işlenebilmektedir. Eklem sayısı
> 33'ten COCO standardındaki 17'ye inmiştir; ancak çalışmada kullanılan
> özniteliklerin tamamı (gövde eğimi, omurga açısı, diz açısı, uzuv hızı,
> ağırlık merkezi hızı) 17 noktadan hesaplanabilmektedir. Kaybedilen
> noktalar ağırlıklı olarak el ve yüz ayrıntılarıdır ve hedef anomali
> sınıflarında kullanılmamaktadır.
>
> **4.5.2. Nesne takibi: DeepSORT yerine BoT-SORT**
>
> Planda DeepSORT, Kalman filtresine derin öznitelik eşleştirmesi eklediği
> için seçilmişti. Gerçeklemede BoT-SORT kullanılmıştır; bu algoritma aynı
> derin öznitelik eşleştirmesini içermekte, ek olarak **kamera hareketi
> telafisi** (global motion compensation) uygulamaktadır. Seçim, planlanan
> yaklaşımın terk edilmesi değil, aynı yaklaşımın daha güncel bir
> gerçeklemesidir.
>
> **4.5.3. Panel: React yerine derleme adımsız HTML**
>
> Planda React tabanlı bir arayüz öngörülmüştü. Gerçeklemede, kurum
> tarafından sağlanan hazır HTML şablonu esas alınmış ve panel derleme adımı
> gerektirmeyen düz HTML ile Tailwind CSS üzerine kurulmuştur. Gerekçe
> işlevsel değil, maliyet temellidir: hazır şablonun on bir ekranını React
> bileşenlerine dönüştürmek, sistemin ölçülen başarımına hiçbir katkı
> sağlamayacak bir yeniden yazım anlamına gelmekteydi. Panelin gerçek zamanlı
> güncellemesi WebSocket üzerinden sağlanmakta olup bu yetenek arayüz
> kütüphanesinden bağımsızdır.
>
> **4.5.4. Kafka'nın taşıdığı veri: ham kare yerine olay meta verisi**
>
> Planda Kafka üzerinden Base64 kodlanmış ham video karelerinin taşınması
> öngörülmüştü. Gerçeklemede Kafka yalnızca **aday olay meta verisini**
> taşımaktadır: kamera kimliği, iz kimlikleri, anomali tipi, skor, zaman
> damgası ve eşik değerleri. Ham kare taşımak, mesaj başına megabaytlar
> düzeyinde veri üretir ve ağ bant genişliğini, Kafka disk alanını ve
> tüketici işlem gücünü hiçbir analitik karşılığı olmadan tüketir. Görüntü
> verisi, olay anında yerel halka tampondan mp4 klip olarak yazılmakta ve
> dosya yolu olay kaydına iliştirilmektedir; böylece kanıt korunurken akış
> hattı hafif kalmaktadır.
>
> **4.5.5. Zamansal model: TCN tercihi**
>
> Zaman serisi davranış sınıflandırması için yinelemeli ağlar (LSTM/GRU)
> yaygın bir seçimdir. Bu çalışmada genişletilmiş nedensel evrişim (dilated
> causal convolution) tabanlı bir TCN kullanılmıştır. Gerekçe gerçek zamanlı
> kısıttır: TCN'in bir pencereyi değerlendirmesi 1,20 ms sürmekte, bu da
> toplam işleme döngüsünün %3,6'sına karşılık gelmektedir. Model 66 116
> parametre ile 4 GB'lık ekran kartı belleğinde nesne tespiti modeliyle
> birlikte sorunsuz çalışmaktadır.
>
> **4.5.6. Kimlik eşleştirme: ölçülerek terk edilen modül**
>
> Kadrajdan çıkıp geri giren kişinin yeni bir takip kimliği alması, takip
> algoritmalarının bilinen bir sınırıdır. Bu sorunu çözmek üzere, olay
> tetiklendiğinde kişinin görsel imzasını çıkaran ve bir galeride kosinüs
> benzerliğiyle arayan bir yeniden tanımlama (ReID) modülü geliştirilmiş ve
> değerlendirilmiştir.
>
> Değerlendirme olumsuz sonuç vermiştir: pilot kliplerde tekrar giriş
> senaryosunda elde edilen en iyi F1 değeri 0,15'tir. Kısıtın görüntü
> çözünürlüğü olup olmadığı ChokePoint kümesinde yeniden sınanmıştır. Kişilerin
> yaklaşık 360 piksel yüksek ve kıyafetlerinin aynı olduğu bu görüntülerde bile
> 25 kişi arasından doğru kişi 75 sorgunun yalnız 40'ında ilk sırada
> bulunmuştur. Kısıt çözünürlük değil modeldir ve modül **bilinçli olarak
> üretim hattına dahil edilmemiştir.** Tekrar gelen kişiyi tanıma görevi yüz
> tanımaya verilmiştir. Çalışmayan bir bileşeni sisteme dahil edip başarım
> iddiasında bulunmak yerine, ölçüm sonucunun olduğu gibi raporlanması tercih
> edilmiştir.
>
> **4.5.7. Vektör veritabanı: ayrı servis yerine matris araması**
>
> Görsel imza aramasının bir vektör veritabanı (Qdrant) üzerinde yapılması
> düşünülmüştür. Çalışmanın ölçeğinde galeri birkaç yüz vektörden
> oluşmaktadır; bu boyutta arama tek bir matris çarpımıyla yapılabilmekte,
> ayrı bir veritabanı servisi mevcut dört konteynerin üzerine beşincisini
> eklemekte ve ölçülen sonucu değiştirmemektedir. Vektör veritabanına geçiş,
> galeri büyüklüğü artarsa izlenecek yükseltme yolu olarak belgelenmiştir.

---

## Güncellenmesi gereken diğer noktalar

Bunlar kısa düzeltmelerdir, ayrı metin gerektirmez:

| Yer | Mevcut | Olması gereken |
|---|---|---|
| Tablo 3.1 / 4.1 | MediaPipe Pose, 33 eklem | Tek geçişli poz modeli, COCO-17 |
| Tablo 4.1 | DeepSORT | BoT-SORT (kamera hareketi telafili) |
| Tablo 3.2 | `video-stream` topic'i, ham kare | `anomaly-candidates`, olay meta verisi |
| Metin geneli | YOLOv8 | Kullanılan sürüm |
| Kare boyutu | 640x480 | 960x540 (letterbox) |
| EK D.1 veri sözlüğü | `detected_person_id`, `confidence_score`, `ai_generated_report`, `timestamp` | `track_ids`, `confidence`, `llm_report_tr`, `started_at` / `ended_at` |
| §4.3 | "RTSP paket kayıpları ... aşılmıştır" | RTSP donanımı bulunmadığından sınanmamıştır |
| Hedef: yanlış alarm < %10 | Tutmuş gibi | Tutmamıştır: süzgeçten sonra günlük hareket kliplerinin %19'unda (8 / 42) yanlış düşme vardır |
| Metin geneli | "saha testi" | "açık veri kümeleriyle değerlendirme"; özgün çekim yapılmamıştır |
| Yüz tanıma | Kapsam dışı ya da yok | Yapıldı ve ölçüldü (§4.1.6) |

**EK D.1 için not:** sütun adlarını tezdeki adlara çekmek de bir
seçenektir ve veritabanı şeması küçük olduğu için maliyeti düşüktür.
Hangisinin tercih edileceği biçimsel bir karardır.
