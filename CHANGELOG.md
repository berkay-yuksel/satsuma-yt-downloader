# Sürüm notları

Bu proje [Semantic Versioning](https://semver.org/lang/tr/) kullanır: `ANA.KÜÇÜK.YAMA`.
Sürüm numarası `satsuma/version.py` içindedir. Yeni sürüm yayınlama adımları: [docs/RELEASING.md](docs/RELEASING.md).

## [1.1.0] — 2026-12-18
### Yeni
- **İngilizce dil desteği.** Satsuma artık Türkçe ve İngilizce. Ayarlar › Pencere ve görünüm › **Dil**:
  *Otomatik / Türkçe / English* (değişiklik için uygulama yeniden başlar). *Otomatik*, kurulumda seçilen dili,
  o yoksa bilgisayarın dilini kullanır.
- **Kurulum sihirbazında dil seçimi.** Setup açılışta dil sorar (bilgisayarın dili önceden seçili gelir); sihirbaz,
  kaldırıcı ve Satsuma'nın ilk açılışı seçilen dilde olur.

### Düzeltmeler
- **Büyük videolarda ortada "Erişim reddedildi (403)" hatası.** YouTube bir parçayı reddettiğinde Satsuma artık
  8 bağlantıyla üstüne gitmiyor (bu IP'nin geçici olarak engellenmesine yol açabiliyordu). İlk 403'te tüm
  bağlantılar durur, inmiş parçalar korunur; birkaç saniye beklenip taze bir indirme adresi alınır ve bağlantı
  sayısı yarıya indirilerek (8 → 4 → 2 → 1) **kaldığı yerden** devam edilir. Kartta geri sayım görünür.
- Hata ve yeniden denemeler `~/.satsuma/satsuma.log` dosyasına yazılır (Ayarlar › Gelişmiş › Günlük dosyasını aç).
- Bildirim yokken ana pencerenin üstünde kalan büyük boşluk kaldırıldı.
- Kurulumla en güncel yt-dlp (2026.12.12) gelir; YouTube'un Aralık'taki oynatıcı değişikliğine uyumludur.

## [1.0.1] — 2026-12-18
### Düzeltmeler
- **Görev çubuğuna sabitleyince Python simgesi çıkması düzeltildi.** Satsuma penceresi artık Windows'a kendi
  uygulama kimliğini (AppUserModelID) ve "yeniden başlatma" bilgilerini bildiriyor: sabitlenen simge mandalina,
  tıklanınca açılan program Satsuma.exe. Başlat menüsü ve masaüstü kısayollarına da aynı kimlik yazılıyor; böylece
  kısayol, açık pencere ve sabitlenmiş simge görev çubuğunda tek düğmede toplanıyor.
  *Daha önce Python simgesiyle sabitlediyseniz: o simgeyi sağ tık › Görev çubuğundan kaldır, Satsuma'yı açıp
  yeniden sabitleyin.*

## [1.0.0] — 2026-12-18
İlk kararlı sürüm 🍊 — GitHub'da yayınlanan ilk sürüm.

### Yeni
- **Hakkında** bölümü: geliştirici bilgisi, GitHub sayfası, *Sorun bildir* ve *Sürüm notları* bağlantıları.
- **Güncelleme denetimi:** açılışta (günde en fazla bir kez) GitHub Releases'taki son sürüme bakılır;
  yeni sürüm varsa üstte bildirim çıkar ve tek tıkla indirilebilir. Ayarlar › Hakkında'dan elle de
  denetlenebilir ya da kapatılabilir.
- Kurulum sihirbazı: yayıncı bilgisi, son sayfada GitHub bağlantısı; Windows *Uygulamalar* listesinde
  destek ve güncelleme bağlantıları.
- Kurulum dosyası için SHA-256 doğrulama dosyası.
- Açık kaynak: MIT lisansı, üçüncü taraf lisans bildirimi, GitHub Actions ile otomatik Release derlemesi.

## [0.3.0] — 2026-11-29
### Yeni
- **Playlist videoları ayrı ayrı:** playlist kartında her video kendi satırında durumu, ilerlemesi, hızı ve
  boyutuyla görünür. Satır seçip **Duraklat / Devam et / Atla / Tekrar dene / Öne al / Oynat** yapılabilir
  (Ctrl/Shift ile çoklu seçim, sağ tık menüsü, çift tıkla oynat). Her video bağımsız indiği için birinin
  hatası diğerlerini etkilemez.
- **Duraklat / devam:** tek videolar ve playlist'ler duraklatılabilir; parçalı indirmede **kaldığı yerden**
  devam edilir (inmiş parçalar korunur).
- **Kurulum sihirbazı (Setup.exe):** Türkçe, grafik kurulum. Python ya da başka bir şey kurmanıza gerek yok;
  her şey (Python, paketler, FFmpeg, Deno) içinde gelir. Başlat menüsü + isteğe bağlı masaüstü kısayolu,
  Windows “Uygulamalar” listesine kayıt ve kaldırıcı.
- Yeni logo: mandalinanın sağ kenarını takip ederek aşağı inen kıvrımlı ok.

### Değişiklikler
- Varsayılan çözünürlük **720p** (eski ayarlarda 1080p ise 720p'ye çekilir).
- Sürümleme 0.x'e taşındı (2.0.0 → 0.2.0, 1.0.0 → 0.1.0).
- Kurulumla birlikte mandalina simgeli `Satsuma.exe` başlatıcısı gelir.

## [0.2.0] — 2026-11-29
### Yeni
- **Satsuma** adı ve mandalina logosu; turuncu tema.
- **Önizleme paneli:** bağlantı yapıştırılınca video incelenir; yalnızca o videoda **gerçekten bulunan**
  kaliteler, fps ve **tahmini dosya boyutları** gösterilir. Kalite seçip kuyruğa eklersiniz.
- **Playlist seçim ekranı:** listedeki videolar tabloda; tek tek ya da toplu seçim, her videonun ve
  toplamın boyutu (arka planda hesaplanır). Özel/silinmiş videolar otomatik ayıklanır.
- Birden fazla bağlantıda ortak kalite seçimi ve bağlantı bazında dahil et/çıkar.
- **Parçalı indirme:** dosya parçalara bölünüp 4/8/16 bağlantıyla aynı anda indirilir ve birleştirilir.
- **Sistem tepsisi:** “Tepsiye küçült” düğmesi, isteğe bağlı olarak kapat/küçült düğmesiyle tepsiye gitme,
  indirme bitince bildirim.
- Kuyrukta **çoklu seçim** (seçilenleri kaldır/durdur), **Oynat** düğmesi (playlist için .m3u),
  çift tıkla oynat, sağ tık menüsü.
- **Kurulum programı** (Windows: Kurulum.bat; macOS/Linux: install.sh): masaüstü + Başlat/uygulamalar
  menüsü kısayolu, Windows “Uygulamalar” listesine kayıt ve kaldırıcı.
- Tek örnek: Satsuma zaten açıksa yeniden açmak mevcut pencereyi öne getirir.
- Sürümleme: sürüm numarası, sürüm notları, `--version`.

### Düzeltmeler
- Kapat düğmesine basıldığında uygulamanın görev çubuğunda kalması düzeltildi (yt-dlp'nin arka plan
  iş parçacıkları ve ffmpeg süreci artık kapanışta sonlandırılıyor).
- Ayarlar artık ayrı bir pencere değil, ana pencere içinde bir sayfa: küçük ya da ölçekli ekranlarda
  kaybolmuyor, arkada kalmıyor. Değişiklikler anında uygulanıp kaydediliyor.

## [0.1.0] — 2026-11-29
- İlk sürüm (YT İndirici): tekli/çoklu indirme, kuyruk, playlist klasörleme, altyazı, çözünürlük seçimi, ayarlar.
