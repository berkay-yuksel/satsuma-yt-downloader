# 🍊 Satsuma YouTube Downloader

YouTube'dan video, playlist ve altyazı indiren, modern arayüzlü masaüstü uygulaması.
Windows, macOS ve Linux'ta çalışır. Altyapıda **yt-dlp**, arayüzde **CustomTkinter** kullanır.

## Kurulum

### Windows — kurulum sihirbazı (önerilen)
**`Satsuma-Setup-0.3.0.exe`** dosyasına çift tıklayın, İleri › Kur › Son. Kurulum:
- Python ya da başka bir şey istemez; Python, paketler, FFmpeg ve Deno içinde gelir.
- Yönetici izni istemez; Satsuma'yı `%LOCALAPPDATA%\Programs\Satsuma` klasörüne kurar.
- Başlat menüsüne, isteğe bağlı olarak da masaüstüne mandalina simgeli kısayol ekler.
- **Ayarlar › Uygulamalar** listesine kaydolur; kaldırmak için oradan "Kaldır"a basmanız yeterli.
- Yeni sürümün Setup'ını çalıştırmak eskisinin üstüne kurar; ayarlarınız korunur.

> Kurulum dosyası dijital olarak imzalı değil. Windows "Bilgisayarınız korundu" uyarısı verirse
> **Ek bilgi › Yine de çalıştır**'a tıklayın.

### Setup.exe'yi yeniden derlemek
```bash
python installer/build_setup.py      # gerekenler: NSIS (makensis) ve Pillow
```
Bu komut Linux, macOS ya da Windows'ta çalışır ve `dist/Satsuma-Setup-<sürüm>.exe` dosyasını üretir.

### macOS / Linux
```bash
./install.sh
```
Uygulamalar menüsüne ve masaüstüne kısayol ekler. Kaldırmak için kurulum klasöründeki `uninstall.sh` dosyasını çalıştırın.

### Kaynak koddan (geliştiriciler için)
```bash
pip install -r requirements.txt
python Satsuma.pyw
```
Windows'ta `Kurulum.bat` aynı işi yapar ve kısayolları da oluşturur.

## Kullanım

1. Bağlantıyı yapıştırın: **Yapıştır** düğmesine basın ya da kutuya Ctrl+V yapın.
2. Satsuma bağlantıyı inceler ve **sadece o videoda gerçekten bulunan kaliteleri** listeler. Her kalitenin yanında fps ve tahmini dosya boyutu yazar; örneğin video 1080p ise 4K seçeneği hiç çıkmaz.
3. **Playlist** bağlantısında videolar bir tabloda listelenir:
   - Satıra tıklayarak tek tek seçebilir ya da *Tümünü seç / Hiçbiri / Tersine çevir* düğmelerini kullanabilirsiniz.
   - Her videonun boyutu arka planda hesaplanır, toplam boyut düğmede görünür.
   - Özel ya da silinmiş videolar otomatik olarak seçim dışı kalır.
4. Kaliteyi seçip **Kuyruğa ekle**'ye basın. Varsayılan kalite 720p; videoda yoksa en yakın alt kalite seçilir.
5. **Playlist'ler** kuyrukta tek bir kart olarak görünür; kartın içinde her video ayrı bir satırdadır ve o satırda durumu, ilerlemesi, hızı ve boyutu yazar. Satır seçip şu işlemleri yapabilirsiniz (Ctrl/Shift ile çoklu seçim):
   - **Duraklat / Devam et:** duraklatılan video kaldığı yerden devam eder.
   - **Atla:** videoyu indirmeden geçer.
   - **Tekrar dene:** hata veren ya da atlanan videoyu yeniden kuyruğa koyar.
   - **Öne al:** seçili videoyu sıranın başına taşır.
   - **Oynat:** inmiş videoyu açar.
   
   Her video bağımsız indiği için birinin hatası diğerlerini etkilemez.
6. Kuyruktaki her kartta şunlar var:
   - İndirme bitince **Oynat** ve **Klasörde göster** düğmeleri. Playlist'te Oynat bir .m3u oynatma listesi açar; karta çift tıklamak da oynatır.
   - Sol taraftaki kutularla **çoklu seçim** yapıp seçilenleri kaldırabilir ya da durdurabilirsiniz.
   - Sağ tık menüsünde: tarayıcıda aç, bağlantıyı kopyala, tekrar indir, kaldır.

Birden fazla bağlantıyı aynı anda yapıştırabilirsiniz (her satıra bir tane). Hepsi tek tabloda görünür; ortak bir kalite seçersiniz ve istemediğiniz bağlantıyı tablodan çıkarabilirsiniz.

## Ayarlar (sağ üstteki ⚙ düğmesi)

| Bölüm | Seçenekler |
|---|---|
| Çözünürlük | **Her indirmede sor** (hiçbir kalite seçili gelmez) · **Her zaman en yüksek** · **Varsayılan çözünürlük** (ilk açılışta 720p; videoda yoksa en yakın alt kalite seçilir) |
| İndirme | Klasör, mp4/mkv, ses biçimi (mp3/m4a/opus), **parçalı indirme** ve bağlantı sayısı (4/8/16), aynı anda kaç video ineceği, playlist numaralandırma |
| Altyazı | Varsayılan açık/kapalı, diller (`tr,en`, tüm diller için `all`), otomatik altyazı, videoya gömme ya da ayrı .srt |
| Pencere | Tema; kapat (✕) düğmesinin uygulamadan mı çıkacağı yoksa **tepsiye mi küçülteceği**; simge durumuna küçültünce tepsiye gönderme; bildirimler |
| Kısayollar | Masaüstü ve menü kısayolu oluşturma ya da kaldırma |
| Gelişmiş | Tarayıcı çerezleri (yaş kısıtlı videolar ve "bot olmadığınızı doğrulayın" hatası için), tek tıkla yt-dlp güncelleme |

Ayarlar değiştirildiği anda uygulanır ve `~/.satsuma/settings.json` dosyasına kaydedilir.

## Parçalı indirme nasıl çalışır?
Dosya küçük parçalara bölünür ve parçalar aynı anda 4, 8 ya da 16 bağlantıyla indirilir. Ardından tek dosyada birleştirilir; video ve ses ayrı geliyorsa FFmpeg onları da birleştirir. YouTube her bağlantının hızını ayrı ayrı sınırladığı için bu yöntem belirgin şekilde hızlıdır. Testte 8 bağlantı tek bağlantıya göre yaklaşık 8 kat hızlı indirdi. Sunucu parçalı indirmeyi desteklemezse uygulama otomatik olarak normal indirmeye geçer.

## Sistem tepsisi
- **Tepsiye küçült** düğmesi pencereyi gizler; indirmeler arka planda devam eder.
- Tepsideki mandalina simgesine tıklayınca pencere geri gelir. Sağ tık menüsünde *İndirme klasörünü aç*, *Tüm indirmeleri durdur* ve *Çıkış* seçenekleri var.
- Satsuma açıkken kısayola tekrar tıklarsanız yeni bir kopya açılmaz, mevcut pencere öne gelir.
- macOS'ta tepsi desteklenmez; orada normal simge durumuna küçültme kullanılır.

## Sürümler
Satsuma [Semantic Versioning](https://semver.org/lang/tr/) kullanır. Uygulama tam anlamıyla bitene kadar **0.x** sürümleri kullanılıyor; **1.0.0** son haline verilecek. Geçerli sürüm üç yerde görünür:
- Pencerenin başlığında
- Ayarlar › Hakkında bölümünde
- `python -m satsuma --version` komutunun çıktısında

Değişikliklerin listesi `CHANGELOG.md` dosyasında. Yeni bir sürüm çıkarmak için `satsuma/version.py` içindeki numarayı artırıp `CHANGELOG.md`'ye bir bölüm eklemek yeterli.

## Sorun giderme
| Sorun | Çözüm |
|---|---|
| Büyük videoda ortada "Erişim reddedildi (403)" | Satsuma bunu kendisi toparlar: bekler, bağlantıyı azaltır ve kaldığı yerden devam eder. Hiç indiremiyorsanız IP'niz geçici olarak işaretlenmiş olabilir: birkaç saat bekleyin, Ayarlar › Gelişmiş'ten çerezleri bir tarayıcıdan alın ya da bağlantı sayısını 4'e düşürün. Ayrıntı için Ayarlar › Gelişmiş › **Günlük dosyasını aç**. |
| "HTTP Error 403" alıyorum ya da bazı kaliteler görünmüyor | Ayarlar › Gelişmiş › **yt-dlp'yi güncelle**. Ayrıca Deno'nun kurulu olduğundan emin olun (kurulum programını yeniden çalıştırmak yeterli). |
| "Bot olmadığınızı doğrulayın" hatası ya da yaş kısıtlaması | Ayarlar › Gelişmiş › çerezleri bir tarayıcıdan alın. Firefox en sorunsuz çalışanı; Chrome açıkken çerezleri okuyamayabilir. |
| Sadece 360p iniyor | FFmpeg bulunamamış. `pip install imageio-ffmpeg` komutuyla kurun. |
| Tepsi simgesi görünmüyor (Linux) | `sudo apt install gir1.2-ayatanaappindicator3-0.1` paketini kurun. Tepsi bulunamazsa uygulama pencereyi normal şekilde küçültür. |

## Proje yapısı
```
Satsuma.pyw            başlatıcı (çift tıklanabilir)
satsuma/
  app.py               arayüz: önizleme paneli, kuyruk, ayarlar sayfası, tepsi, kapanış
  engine.py            bağlantı inceleme, kalite/boyut analizi, indirme işçisi
  parallel.py          parçalı (çok bağlantılı) indirici — yt-dlp'ye takılır
  common.py            ayarlar, renkler, yardımcılar
  logo.py              mandalina logosu (kodla çizilir; .ico/.png/.icns üretir)
  tray.py              sistem tepsisi
  shortcuts.py         masaüstü/menü kısayolları (Windows, macOS, Linux)
  single.py            tek örnek kontrolü
  version.py           sürüm numarası
installer/            setup.nsi (sihirbaz), launcher.nsi (Satsuma.exe), build_setup.py
Kurulum.bat, install.sh   kaynak koddan kurulum
```

## Yasal not
Yalnızca indirme hakkına sahip olduğunuz içerikleri indirin; örneğin kendi videolarınızı ya da Creative Commons lisanslı içerikleri. YouTube Hizmet Şartları izinsiz indirmeyi yasaklar.
