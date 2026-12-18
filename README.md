<p align="center">
  <img src="assets/satsuma.png" width="128" alt="Satsuma">
</p>

<h1 align="center">Satsuma YouTube Downloader</h1>

<p align="center">
  A modern desktop app for downloading YouTube videos, playlists and subtitles.<br>
  YouTube videolarını, playlist'leri ve altyazıları indiren modern bir masaüstü uygulaması.
</p>

<p align="center">
  <a href="https://github.com/berkay-yuksel/satsuma-yt-downloader/releases/latest"><b>⬇ Download / İndir</b></a>
  &nbsp;·&nbsp; <a href="#english">English</a> &nbsp;·&nbsp; <a href="#türkçe">Türkçe</a>
</p>

---

## English

### Features
- **See before you download.** Paste a link and Satsuma checks it first: you only see the qualities that video
  really has, with fps and an estimated file size for each. No 4K button on a 1080p video.
- **Single videos, many links, whole playlists.** Paste one link or many (one per line); everything goes into a
  download queue.
- **Playlists your way.** Choose which videos to download from a list, with each video's size. Playlists are saved
  into their own folder, numbered in order. While a playlist downloads you can follow every video separately and
  step in.
- **Subtitles** in the languages you pick, embedded in the video or saved as separate `.srt` files.
- **Quality settings:** ask every time, always the highest, or a default resolution (1080p out of the box).
- **Fast segmented downloads:** files are split into parts, downloaded over 4, 8 or 16 connections at once and
  joined back together.
- **Queue control:** select several items to remove or stop, play a finished download straight from the queue,
  or show it in its folder.
- **Runs in the background:** minimize to the system tray and get a notification when a download finishes.
- **Turkish and English interface**, switchable at any time.
- **Proper Windows installer:** no Python needed, Start menu and desktop shortcuts, a clean uninstaller, and the
  tangerine icon on the taskbar when pinned.
- Dark, light or system theme; choose your download folder.

### Installation
**Windows 10 / 11 (64-bit)**
1. Download **`Satsuma-1.0.0-Windows-x64-Setup.exe`** from the
   [Releases](https://github.com/berkay-yuksel/satsuma-yt-downloader/releases/latest) page.
2. Run it, pick your language and follow the wizard.

No administrator rights are needed. FFmpeg and the Deno engine YouTube requires are included.
To update, run the new version's setup; your settings are kept.
To uninstall: **Settings › Apps › Satsuma YouTube Downloader › Uninstall**.

> The installer is not digitally signed yet, so Windows SmartScreen may say "Windows protected your PC".
> Click **More info › Run anyway** to continue.

**macOS / Linux**
```bash
./install.sh
```
Adds Satsuma to the applications menu and the desktop. To uninstall, run `uninstall.sh` in the install folder.
If tkinter is missing the script tells you what to install (macOS: `brew install python-tk`,
Ubuntu: `sudo apt install python3-tk python3-venv`).

**From source**
```bash
pip install -r requirements.txt
python Satsuma.pyw
```

### Usage
1. Paste a link with the **Paste** button or Ctrl+V.
2. Satsuma shows the title, the available qualities and their sizes. For a playlist, tick the videos you want.
3. Pick a quality, optionally turn on subtitles, and click **Add to queue**.
4. When a download finishes, use **Play** or **Show in folder** on its card. Right-click a card for more options.

### Settings
| Section | Options |
|---|---|
| Language | Türkçe / English |
| Resolution | Ask every time · Always the highest · Default resolution (1080p unless you change it). If a video doesn't have that quality, the closest lower one is used. |
| Download | Folder, mp4/mkv, audio format (mp3/m4a/opus), segmented download and connection count, videos downloaded at once, playlist numbering |
| Subtitles | On by default or not, languages (`tr,en`; `all` for every language), auto-generated subtitles, embed or separate .srt |
| Window | Theme, what the close (✕) button does, minimize to tray, notifications |
| Advanced | Browser cookies (for age-restricted videos or "confirm you're not a bot"), one-click yt-dlp update |

Settings are applied immediately and saved to `~/.satsuma/settings.json`.

### Troubleshooting
| Problem | Fix |
|---|---|
| "HTTP Error 403" or some qualities are missing | Settings › Advanced › **Update**. On the installed Windows version, install the latest release. |
| "Confirm you're not a bot" or an age restriction | Settings › Advanced › take cookies from a browser. Firefox works best; Chrome may not share cookies while it's open. |
| The pinned taskbar icon shows Python (older versions) | Unpin it, open Satsuma and pin it again. |
| No tray icon on Linux | `sudo apt install gir1.2-ayatanaappindicator3-0.1`. Without a tray the window minimizes normally. |

### Building the Windows installer
Requires Windows, 64-bit Python 3.10+ and [Inno Setup 7 or 6](https://jrsoftware.org/isdl.php). In the project folder:
```powershell
powershell -ExecutionPolicy Bypass -File installer\build.ps1
```
The script packages the app with PyInstaller, adds Deno, launches the packaged app as a test and writes
`dist\Satsuma-<version>-Windows-x64-Setup.exe`.

### Versions
Satsuma follows [Semantic Versioning](https://semver.org/). The version is in `satsuma/version.py` and shows in
the window title, Settings › About and `python -m satsuma --version`. See [CHANGELOG.md](CHANGELOG.md).

### Legal
Only download content you have the right to download, such as your own videos or Creative Commons content.
YouTube's Terms of Service prohibit unauthorized downloading.

---

## Türkçe

### Özellikler
- **İndirmeden önce gör.** Bağlantıyı yapıştırınca Satsuma önce inceler: yalnızca o videoda gerçekten bulunan
  kaliteler, fps ve tahmini dosya boyutlarıyla listelenir. 1080p bir videoda 4K seçeneği çıkmaz.
- **Tek video, çoklu bağlantı, tüm playlist.** Bir ya da birden fazla bağlantı yapıştırın (her satıra bir tane);
  hepsi indirme kuyruğuna eklenir.
- **İstediğiniz gibi playlist.** Listedeki videolardan hangilerinin ineceğini her birinin boyutunu görerek seçin.
  Playlist kendi adıyla bir klasöre, sıra numaralı olarak iner. İndirme sırasında her videoyu ayrı ayrı takip edip
  müdahale edebilirsiniz.
- **Altyazı:** seçtiğiniz dillerde, videoya gömülü ya da ayrı `.srt` dosyası olarak.
- **Kalite ayarları:** her indirmede sor, her zaman en yüksek ya da varsayılan çözünürlük (başlangıçta 1080p).
- **Hızlı parçalı indirme:** dosya parçalara bölünür, aynı anda 4, 8 ya da 16 bağlantıyla indirilip birleştirilir.
- **Kuyruk kontrolü:** birden fazla öğeyi seçip kaldırın ya da durdurun, biten indirmeyi doğrudan kuyruktan
  oynatın ya da klasörde gösterin.
- **Arka planda çalışır:** sistem tepsisine küçültün, indirme bitince bildirim alın.
- **Türkçe ve İngilizce arayüz**, istediğiniz an değiştirilebilir.
- **Gerçek bir Windows kurulumu:** Python gerekmez; Başlat menüsü ve masaüstü kısayolu, temiz kaldırıcı,
  görev çubuğuna sabitlenince mandalina simgesi.
- Koyu, açık ya da sistem teması; indirme klasörünü siz belirlersiniz.

### Kurulum
**Windows 10 / 11 (64 bit)**
1. [Releases](https://github.com/berkay-yuksel/satsuma-yt-downloader/releases/latest) sayfasından
   **`Satsuma-1.0.0-Windows-x64-Setup.exe`** dosyasını indirin.
2. Çalıştırın, dili seçin ve sihirbazı izleyin.

Yönetici izni gerekmez. FFmpeg ve YouTube'un istediği Deno motoru kurulumun içindedir.
Güncellemek için yeni sürümün kurulumunu çalıştırmanız yeterli; ayarlarınız korunur.
Kaldırmak için: **Ayarlar › Uygulamalar › Satsuma YouTube Downloader › Kaldır**.

> Kurulum dosyası henüz dijital olarak imzalı olmadığı için Windows SmartScreen "Windows bilgisayarınızı korudu"
> uyarısı gösterebilir. **Ek bilgi › Yine de çalıştır** ile devam edin.

**macOS / Linux**
```bash
./install.sh
```
Uygulamalar menüsüne ve masaüstüne Satsuma kısayolu ekler. Kaldırmak için kurulum klasöründeki `uninstall.sh`
dosyasını çalıştırın. Tkinter eksikse betik ne kuracağınızı söyler (macOS: `brew install python-tk`,
Ubuntu: `sudo apt install python3-tk python3-venv`).

**Kaynak koddan**
```bash
pip install -r requirements.txt
python Satsuma.pyw
```

### Kullanım
1. Bağlantıyı **Yapıştır** düğmesiyle ya da Ctrl+V ile yapıştırın.
2. Satsuma başlığı, mevcut kaliteleri ve boyutlarını gösterir. Playlist'te istediğiniz videoları işaretleyin.
3. Kaliteyi seçin, isterseniz altyazıyı açın ve **Kuyruğa ekle**'ye basın.
4. İndirme bitince kartındaki **Oynat** ya da **Klasörde göster** düğmesini kullanın. Diğer seçenekler için karta
   sağ tıklayın.

### Ayarlar
| Bölüm | Seçenekler |
|---|---|
| Dil | Türkçe / English |
| Çözünürlük | Her indirmede sor · Her zaman en yüksek · Varsayılan çözünürlük (değiştirmezseniz 1080p). Videoda o kalite yoksa en yakın alt kalite seçilir. |
| İndirme | Klasör, mp4/mkv, ses biçimi (mp3/m4a/opus), parçalı indirme ve bağlantı sayısı, aynı anda inecek video sayısı, playlist numaralandırma |
| Altyazı | Varsayılan açık/kapalı, diller (`tr,en`; tüm diller için `all`), otomatik altyazı, videoya gömme ya da ayrı .srt |
| Pencere | Tema, kapat (✕) düğmesinin ne yapacağı, tepsiye küçültme, bildirimler |
| Gelişmiş | Tarayıcı çerezleri (yaş kısıtlı videolar ve "bot olmadığınızı doğrulayın" için), tek tıkla yt-dlp güncelleme |

Ayarlar anında uygulanır ve `~/.satsuma/settings.json` dosyasına kaydedilir.

### Sorun giderme
| Sorun | Çözüm |
|---|---|
| "HTTP Error 403" ya da bazı kaliteler görünmüyor | Ayarlar › Gelişmiş › **Güncelle**. Windows kurulumunda en son sürümü kurun. |
| "Bot olmadığınızı doğrulayın" ya da yaş kısıtlaması | Ayarlar › Gelişmiş › çerezleri bir tarayıcıdan alın. En sorunsuzu Firefox; Chrome açıkken çerezleri paylaşmayabilir. |
| Görev çubuğuna sabitlenen simge Python görünüyor (eski sürümler) | Sabitlemeyi kaldırın, Satsuma'yı açıp yeniden sabitleyin. |
| Linux'ta tepsi simgesi yok | `sudo apt install gir1.2-ayatanaappindicator3-0.1`. Tepsi yoksa pencere normal şekilde küçülür. |

### Windows kurulum dosyasını derlemek
Windows, 64 bit Python 3.10+ ve [Inno Setup 7 ya da 6](https://jrsoftware.org/isdl.php) gerekir. Proje klasöründe:
```powershell
powershell -ExecutionPolicy Bypass -File installer\build.ps1
```
Betik uygulamayı PyInstaller ile paketler, Deno'yu ekler, paketlenmiş uygulamayı açıp test eder ve
`dist\Satsuma-<sürüm>-Windows-x64-Setup.exe` dosyasını üretir.

### Sürümler
Satsuma [Semantic Versioning](https://semver.org/lang/tr/) kullanır. Sürüm numarası `satsuma/version.py`
içindedir; pencere başlığında, Ayarlar › Hakkında'da ve `python -m satsuma --version` çıktısında görünür.
Değişiklikler için: [CHANGELOG.md](CHANGELOG.md).

### Yasal not
Yalnızca indirme hakkına sahip olduğunuz içerikleri indirin; örneğin kendi videolarınızı ya da Creative Commons
lisanslı içerikleri. YouTube Hizmet Şartları izinsiz indirmeyi yasaklar.