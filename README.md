# 🍊 Satsuma YouTube Downloader

YouTube'dan video, playlist ve altyazı indiren, modern arayüzlü masaüstü uygulaması.
Windows, macOS ve Linux'ta çalışır. Altyapıda **yt-dlp**, arayüzde **CustomTkinter** kullanır.

## Kurulum

### Windows
1. [Releases](https://github.com/berkay-yuksel/satsuma-yt-downloader/releases) sayfasından
   **`Satsuma-1.0.0-Windows-x64-Setup.exe`** dosyasını indirin.
2. Çalıştırın, dili seçin (English / Türkçe) ve sihirbazı izleyin.

Python ya da başka bir şey kurmanız gerekmez: FFmpeg ve YouTube için gereken Deno motoru kurulumun içindedir.
Kurulum için yönetici izni gerekmez; uygulama `%LOCALAPPDATA%\Programs\Satsuma` klasörüne kurulur, masaüstüne ve
Başlat menüsüne kısayol eklenir. Kaldırmak için **Ayarlar › Uygulamalar › Satsuma YouTube Downloader › Kaldır**.
Güncellemek için yeni sürümün Setup dosyasını çalıştırmanız yeterli; ayarlarınız korunur.

> Kurulum dosyası dijital olarak imzalı olmadığı için Windows SmartScreen "Windows bilgisayarınızı korudu" uyarısı
> gösterebilir. **Ek bilgi › Yine de çalıştır** ile devam edebilirsiniz.

### macOS / Linux
```bash
./install.sh
```
Uygulamalar menüsüne ve masaüstüne kısayol ekler. Kaldırmak için kurulum klasöründeki `uninstall.sh` dosyasını çalıştırın.
Tkinter eksikse betik hangi paketi kuracağınızı söyler (macOS: `brew install python-tk`, Ubuntu: `sudo apt install python3-tk python3-venv`).

### Kurmadan çalıştırmak
```bash
pip install -r requirements.txt
python Satsuma.pyw
```
Kısayolları sonradan **Ayarlar › Kısayollar** bölümünden ya da `python -m satsuma --install-shortcuts` komutuyla oluşturabilirsiniz.

## Dil / Language
Satsuma Türkçe ve İngilizce kullanılabilir. Dil kurulum sırasında sorulur; sonradan **Ayarlar › Dil / Language** bölümünden değiştirilebilir.

Satsuma is available in Turkish and English. The installer asks for the language; you can change it any time under **Settings › Dil / Language**.

Kaynak kod / Source: <https://github.com/berkay-yuksel/satsuma-yt-downloader> · Sürümler / Releases: <https://github.com/berkay-yuksel/satsuma-yt-downloader/releases>

## Kullanım

1. Bağlantıyı yapıştırın: **Yapıştır** düğmesine basın ya da kutuya Ctrl+V yapın.
2. Satsuma bağlantıyı inceler ve **sadece o videoda gerçekten bulunan kaliteleri** listeler. Her kalitenin yanında fps ve tahmini dosya boyutu yazar; örneğin video 1080p ise 4K seçeneği hiç çıkmaz.
3. **Playlist** bağlantısında videolar bir tabloda listelenir:
   - Satıra tıklayarak tek tek seçebilir ya da *Tümünü seç / Hiçbiri / Tersine çevir* düğmelerini kullanabilirsiniz.
   - Her videonun boyutu arka planda hesaplanır, toplam boyut düğmede görünür.
   - Özel ya da silinmiş videolar otomatik olarak seçim dışı kalır.
4. Kaliteyi seçip **Kuyruğa ekle**'ye basın.
5. Kuyruktaki her kartta şunlar var:
   - İndirme bitince **Oynat** ve **Klasörde göster** düğmeleri. Playlist'te Oynat bir .m3u oynatma listesi açar; karta çift tıklamak da oynatır.
   - Sol taraftaki kutularla **çoklu seçim** yapıp seçilenleri kaldırabilir ya da durdurabilirsiniz.
   - Sağ tık menüsünde: tarayıcıda aç, bağlantıyı kopyala, tekrar indir, kaldır.

Birden fazla bağlantıyı aynı anda yapıştırabilirsiniz (her satıra bir tane). Hepsi tek tabloda görünür; ortak bir kalite seçersiniz ve istemediğiniz bağlantıyı tablodan çıkarabilirsiniz.

## Ayarlar (sağ üstteki ⚙ düğmesi)

| Bölüm | Seçenekler |
|---|---|
| Çözünürlük | **Her indirmede sor** (hiçbir kalite seçili gelmez) · **Her zaman en yüksek** · **Varsayılan çözünürlük** (ilk açılışta 1080p; videoda yoksa en yakın alt kalite seçilir) |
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
Satsuma [Semantic Versioning](https://semver.org/lang/tr/) kullanır. Geçerli sürüm üç yerde görünür:
- Pencerenin başlığında
- Ayarlar › Hakkında bölümünde
- `python -m satsuma --version` komutunun çıktısında

Değişikliklerin listesi `CHANGELOG.md` dosyasında. Yeni bir sürüm çıkarmak için `satsuma/version.py` içindeki numarayı artırıp `CHANGELOG.md`'ye bir bölüm eklemek yeterli.

## Windows kurulum dosyasını derlemek
Kurulum dosyası GitHub Actions ile otomatik derlenir: `satsuma/version.py` içindeki sürümle aynı adlı bir etiket
(ör. `v1.0.0`) push'landığında `.github/workflows/windows-release.yml` çalışır, `Satsuma-<sürüm>-Windows-x64-Setup.exe`
dosyasını üretip o sürümün Release sayfasına ekler.

```bash
git tag v1.0.0
git push origin v1.0.0
```

Elle derlemek için (Windows, 64 bit Python 3.10+ ve [Inno Setup 7 ya da 6](https://jrsoftware.org/isdl.php) gerekir):
```powershell
powershell -ExecutionPolicy Bypass -File installer\build.ps1
```
Betik uygulamayı PyInstaller ile paketler, Deno'yu ekler, paketlenmiş uygulamayı açıp test eder ve
`dist\` klasörüne kurulum dosyasını yazar.

## Sorun giderme
| Sorun | Çözüm |
|---|---|
| "HTTP Error 403" alıyorum ya da bazı kaliteler görünmüyor | Ayarlar › Gelişmiş › **yt-dlp'yi güncelle**. Ayrıca Deno'nun kurulu olduğundan emin olun (Windows'ta kurulumun içinde gelir; macOS/Linux'ta install.sh'i yeniden çalıştırın). |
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
  i18n.py              Türkçe / İngilizce metinler
  winprops.py          Windows görev çubuğu kimliği (sabitlenen simge)
install.sh             macOS / Linux kurulumu
installer/
  Satsuma.iss          Windows kurulum sihirbazı (Inno Setup)
  build.ps1            Windows derlemesi: PyInstaller + Deno + Inno Setup
  uninstall.sh         macOS / Linux kaldırıcı
.github/workflows/     etiket push'lanınca Windows kurulum dosyasını derleyen iş akışı
```

## Yasal not
Yalnızca indirme hakkına sahip olduğunuz içerikleri indirin; örneğin kendi videolarınızı ya da Creative Commons lisanslı içerikleri. YouTube Hizmet Şartları izinsiz indirmeyi yasaklar.
