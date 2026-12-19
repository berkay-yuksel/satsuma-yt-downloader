"""Dil desteği (Türkçe / English).

Kaynak dil Türkçedir: koddaki metinler `t("Türkçe metin", ad=değer)` biçiminde yazılır,
İngilizce karşılıkları aşağıdaki EN sözlüğündedir. Bir metnin çevirisi yoksa Türkçesi gösterilir.

Dil, modül ilk yüklendiğinde (arayüz kurulmadan önce) bir kez belirlenir; değiştirmek için
uygulama yeniden başlatılır. Öncelik sırası:
  1. SATSUMA_LANG ortam değişkeni (tr / en)
  2. Ayarlardaki "language" (auto dışında bir değerse)
  3. Kurulum sihirbazında seçilen dil (Windows kayıt defteri: HKCU\\Software\\Satsuma\\Language)
  4. Sistem dili (Türkçe ise tr, değilse en)

Yeni dil eklemek: LANGUAGES'a ekleyin, EN gibi bir sözlük yazın ve CATALOGS'a koyun.
"""
from __future__ import annotations

import json
import locale
import os
import sys
from pathlib import Path

LANGUAGES = {"tr": "Türkçe", "en": "English"}
_SETTINGS = Path.home() / ".satsuma" / "settings.json"


def _registry_language() -> str | None:
    if not sys.platform.startswith("win"):
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Satsuma") as k:
            value, _ = winreg.QueryValueEx(k, "Language")
            return str(value).lower()[:2]
    except Exception:
        return None


def system_language() -> str:
    candidates = []
    if sys.platform.startswith("win"):
        try:
            import ctypes
            lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            candidates.append(locale.windows_locale.get(lcid, ""))
        except Exception:
            pass
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        candidates.append(os.environ.get(var, ""))
    try:
        candidates.append(locale.getlocale()[0] or "")
    except Exception:
        pass
    for c in candidates:
        c = (c or "").lower()
        if c.startswith(("tr", "turkish")):
            return "tr"
        if c and c not in ("c", "posix", "c.utf-8"):
            return "en"
    return "en"


def detect_language() -> str:
    env = os.environ.get("SATSUMA_LANG", "").lower()[:2]
    if env in LANGUAGES:
        return env
    try:
        saved = str(json.loads(_SETTINGS.read_text(encoding="utf-8")).get("language", "auto")).lower()
        if saved in LANGUAGES:
            return saved
    except Exception:
        pass
    reg = _registry_language()
    if reg in LANGUAGES:
        return reg
    return system_language()


def detect_language_for_auto() -> str:
    """Ayar "auto" iken hangi dilin kullanılacağı (kurulumda seçilen ya da sistem dili)."""
    return _registry_language() if _registry_language() in LANGUAGES else system_language()


LANG = detect_language()


def t(text: str, **kw) -> str:
    """Metni geçerli dile çevirir; {ad} yer tutucularını kw ile doldurur."""
    s = CATALOGS.get(LANG, {}).get(text, text)
    return s.format(**kw) if kw else s


def pct(frac: float) -> str:
    """Yüzde: Türkçede %45, İngilizcede 45%."""
    n = f"{frac * 100:.0f}"
    return f"%{n}" if LANG == "tr" else f"{n}%"


# =========================================================================== English
EN = {
    # --- giriş / önizleme
    "YouTube bağlantısını buraya yapıştırın — video, playlist ya da kanal.\nBirden fazla bağlantı için her satıra bir tane yazın.":
        "Paste a YouTube link here — a video, playlist or channel.\nFor several links, put one per line.",
    "Yapıştır": "Paste",
    "Bağlantı inceleniyor… kaliteler ve dosya boyutları hesaplanıyor": "Checking the link… working out qualities and file sizes",
    "Tekrar dene": "Retry",
    "Sadece bu video": "This video only",
    "Tüm oynatma listesi": "Whole playlist",
    "Altyazı yok": "No subtitles",
    "Altyazı: ": "Subtitles: ",
    "{n} dil": "{n} languages",
    "{lang} (otomatik)": "{lang} (auto)",
    "  ·  toplam {n} altyazı": "  ·  {n} subtitles in total",
    "{n} bağlantı": "{n} links",
    "{n} inceleniyor…": "checking {n}…",
    "{n} hatalı": "{n} failed",
    "Kalite": "Quality",
    "İndirmek için bir kalite seçin": "Pick a quality to download",
    "En yüksek": "Best",
    "Ses": "Audio",
    "Ses · {fmt}": "Audio · {fmt}",
    "sadece ses": "audio only",
    "Tümünü seç": "Select all",
    "Hiçbiri": "None",
    "Tersine çevir": "Invert",
    "Başlık": "Title",
    "Süre": "Length",
    "Boyut": "Size",
    "Tür": "Type",
    "Video": "Video",
    "kullanılamıyor": "unavailable",
    "İnceleniyor…": "Checking…",
    "Hata": "Error",
    "Playlist · {n} video": "Playlist · {n} videos",
    "Playlist · {n}": "Playlist · {n}",
    "  ·  boyutlar hesaplanıyor {done}/{total}": "  ·  working out sizes {done}/{total}",
    "{sel}/{total} video seçili{calc}": "{sel}/{total} videos selected{calc}",
    "Altyazıları da indir": "Download subtitles too",
    "Vazgeç": "Cancel",
    "Kuyruğa ekle": "Add to queue",
    "Önce kalite seçin": "Pick a quality first",
    "Seçili video yok": "No videos selected",
    "Videoyu kuyruğa ekle{size}": "Add video to queue{size}",
    "{n} videoyu kuyruğa ekle{size}": "Add {n} videos to queue{size}",
    "Panoda bağlantı yok": "No link on the clipboard",
    "Önce bir kalite seçin": "Pick a quality first",
    "{n} öğe kuyruğa eklendi": "{n} items added to the queue",
    "Kuyruğa eklendi": "Added to the queue",

    # --- kuyruk
    "İndirme kuyruğu": "Download queue",
    "Seçilenleri kaldır": "Remove selected",
    "Seçilenleri durdur": "Stop selected",
    "Seçimi temizle": "Clear selection",
    "Kuyruk boş": "The queue is empty",
    "Yukarıya bir bağlantı yapıştırın; kaliteyi ve boyutu görüp kuyruğa ekleyin.":
        "Paste a link above, check the quality and size, then add it to the queue.",
    "Tamamlananları temizle": "Clear finished",
    "Tümünü durdur": "Stop all",
    "{n} seçili": "{n} selected",
    "{n} indiriliyor": "{n} downloading",
    "{n} sırada": "{n} queued",
    "{n} duraklatıldı": "{n} paused",
    "{n} tamamlandı": "{n} done",
    "{n} iniyor": "{n} downloading",
    "{n} atlandı": "{n} skipped",
    "Sırada": "Queued",
    "İndiriliyor": "Downloading",
    "İşleniyor": "Processing",
    "İşleniyor…": "Processing…",
    "Duraklatıldı": "Paused",
    "Tamamlandı": "Done",
    "Tamamlandı ✓": "Done ✓",
    "İptal": "Cancel",
    "İptal edildi": "Cancelled",
    "Atlandı": "Skipped",
    "Hata: ": "Error: ",
    "Duraklatıldı  {p}": "Paused  {p}",
    "Duraklatıldı · {p}": "Paused · {p}",
    "kaldığı yerden devam eder": "will resume where it left off",
    "{t} kaldı": "{t} left",
    "{n} paralel bağlantı": "{n} connections",
    "Bilinmeyen hata": "Unknown error",
    "İndirme iptal edildi": "Download cancelled",
    "Altyazılı": "With subtitles",
    "İlerleme": "Progress",
    "Durum": "Status",
    "Duraklat": "Pause",
    "Devam et": "Resume",
    "▶  Devam et": "▶  Resume",
    "Atla": "Skip",
    "Öne al": "Move to top",
    "Oynat": "Play",
    "▶  Oynat": "▶  Play",
    "{n} video seçili": "{n} videos selected",
    "Satır seçip işlem yapın (Ctrl/Shift ile çoklu)": "Select rows to act on them (Ctrl/Shift for several)",
    "Klasörde göster": "Show in folder",
    "Tarayıcıda aç": "Open in browser",
    "Bağlantıyı kopyala": "Copy link",
    "Tekrar indir": "Download again",
    "Hatalıları tekrar dene": "Retry failed",
    "İptal et": "Cancel",
    "Kuyruktan kaldır": "Remove from queue",
    "Kaldır": "Remove",
    "▴  Videoları gizle": "▴  Hide videos",
    "▾  Videolar ({n})": "▾  Videos ({n})",
    "Duraklatılıyor…": "Pausing…",
    "Durduruluyor…": "Stopping…",
    "İndirilemedi.": "Couldn't download.",
    "İndirme": "Download",
    "{name} playlist'i indirildi.": "Playlist {name} downloaded.",
    "{name} indirildi.": "{name} downloaded.",
    "{app} — {p} ({n} indirme)": "{app} — {p} ({n} downloads)",

    # --- başlık / afiş / pencere
    "Klasörü aç": "Open folder",
    "Tepsiye küçült": "Minimize to tray",
    "⚙  Ayarlar": "⚙  Settings",
    "←  Geri": "←  Back",
    "Kaydedildi ✓": "Saved ✓",
    "FFmpeg bulunamadı: 720p üstü, MP3 ve altyazı gömme çalışmaz. Kurulum: pip install imageio-ffmpeg":
        "FFmpeg not found: above 720p, MP3 and embedded subtitles won't work. Install: pip install imageio-ffmpeg",
    "Deno bulunamadı: YouTube'da bazı kaliteler eksik görünebilir. Kurulum programını yeniden çalıştırın ya da deno.com":
        "Deno not found: some YouTube qualities may be missing. Run the installer again or see deno.com",
    "🍊  Yeni sürüm yayında: Satsuma v{new}  (kullandığınız: v{cur})": "🍊  New version available: Satsuma v{new}  (you have v{cur})",
    "İndir": "Download",
    "Neler yeni?": "What's new?",
    "Satsuma v{v} yayında.": "Satsuma v{v} is out.",
    "Ayarlar sıfırlandı": "Settings reset",
    "Sistem tepsisi bu sistemde kullanılamıyor": "The system tray isn't available on this system",
    "Sistem tepsisi bulunamadı; pencere küçültüldü": "No system tray found; the window was minimized",
    "Satsuma arka planda çalışmaya devam ediyor. Geri getirmek için simgeye tıklayın.":
        "Satsuma keeps running in the background. Click the icon to bring it back.",
    "{n} indirme devam ediyor ya da sırada.\nÇıkarsanız yarım kalacaklar. Çıkılsın mı?":
        "{n} downloads are running or queued.\nIf you quit they will stay unfinished. Quit anyway?",

    # --- ayarlar
    "Çözünürlük": "Resolution",
    "Bağlantı yapıştırıldığında hangi kalitenin seçili geleceği. Video o kalitede yoksa mevcut olan en yakın alt kalite seçilir.":
        "Which quality is preselected when you paste a link. If the video doesn't have it, the nearest lower quality is used.",
    "Her indirmede sor (hiçbiri seçili gelmesin)": "Ask every time (nothing preselected)",
    "Her zaman en yüksek çözünürlük": "Always the highest resolution",
    "Varsayılan çözünürlük": "Default resolution",
    "Klasör": "Folder",
    "Değiştir…": "Change…",
    "Video biçimi": "Video format",
    "mp4 her yerde oynar; mkv tüm kodekleri olduğu gibi saklar": "mp4 plays everywhere; mkv keeps every codec as is",
    "Ses biçimi": "Audio format",
    "“Ses” kalitesi seçildiğinde": "When the “Audio” quality is chosen",
    "Parçalı indirme": "Segmented download",
    "Dosyayı parçalara bölüp aynı anda birden fazla bağlantıyla indirir, sonra birleştirir":
        "Splits the file into parts, downloads them over several connections at once, then joins them",
    "Bağlantı sayısı": "Connections",
    "Parça başına eşzamanlı bağlantı": "Simultaneous connections per file",
    "Aynı anda indirilecek video": "Videos downloaded at once",
    "Playlist videolarını numaralandır": "Number playlist videos",
    "001 - Başlık.mp4 (playlist kendi adıyla bir klasöre iner)": "001 - Title.mp4 (a playlist goes into a folder named after it)",
    "Hem video hem liste içeren bağlantı": "Links with both a video and a playlist",
    "watch?v=…&list=… biçimindeki bağlantılar": "Links like watch?v=…&list=…",
    "Sor": "Ask",
    "Sadece video": "Video only",
    "Tüm liste": "Whole list",
    "Altyazı": "Subtitles",
    "Dil kodlarını virgülle ayırın: tr,en,de — tüm diller için: all": "Separate language codes with commas: en,tr,de — for every language: all",
    "Altyazıları varsayılan olarak indir": "Download subtitles by default",
    "Diller": "Languages",
    "Otomatik oluşturulan altyazıları da kullan": "Also use auto-generated subtitles",
    "Altyazıyı videoya göm": "Embed subtitles in the video",
    "Kapalıysa video yanında ayrı .srt dosyası olur": "When off, a separate .srt file is saved next to the video",
    "Pencere ve görünüm": "Window and appearance",
    "Dil": "Language",
    "Değişiklik yeniden başlatınca uygulanır": "Applies after a restart",
    "Otomatik": "Automatic",
    "Dil değişikliği için Satsuma yeniden başlatılsın mı?": "Restart Satsuma to switch the language?",
    "Tema": "Theme",
    "Koyu": "Dark",
    "Açık": "Light",
    "Sistem": "System",
    "Kapat (✕) düğmesi": "Close (✕) button",
    "macOS'ta desteklenmez": "Not supported on macOS",
    "Uygulamadan çık": "Quit the app",
    "Simge durumuna küçültünce sistem tepsisine gönder": "Send to the system tray when minimized",
    "İndirmeler arka planda sürer; tepsideki mandalinaya tıklayınca geri gelir":
        "Downloads continue in the background; click the tangerine in the tray to bring it back",
    "İndirme bitince bildirim göster": "Notify when a download finishes",
    "Kısayollar": "Shortcuts",
    "Masaüstüne ve Başlat menüsüne Satsuma kısayolu": "Satsuma shortcut on the desktop and in the Start menu",
    "Masaüstüne ve uygulamalar menüsüne Satsuma kısayolu": "Satsuma shortcut on the desktop and in the applications menu",
    "Kısayolları kaldır": "Remove shortcuts",
    "Kısayol oluştur": "Create shortcuts",
    "✓ Kısayollar mevcut": "✓ Shortcuts exist",
    "Henüz kısayol yok": "No shortcuts yet",
    "Kısayol oluşturuldu": "Shortcuts created",
    "Kısayol oluşturulamadı": "Couldn't create shortcuts",
    "Kısayol oluşturulamadı:\n{err}": "Couldn't create shortcuts:\n{err}",
    "Kısayollar kaldırıldı": "Shortcuts removed",
    "Gelişmiş": "Advanced",
    "Yaş kısıtlı videolar veya “bot olmadığınızı doğrulayın” hatası için tarayıcıdaki YouTube oturumunu kullanabilirsiniz":
        "For age-restricted videos or the “confirm you're not a bot” error, you can use your browser's YouTube session",
    "Çerezleri şu tarayıcıdan al": "Take cookies from this browser",
    "yt-dlp motorunu güncelle": "Update the yt-dlp engine",
    "YouTube değişiklik yaptığında indirmeler bozulursa": "If downloads break after a YouTube change",
    "Güncelle": "Update",
    "Güncelleniyor…": "Updating…",
    "Kurulumla gelir": "Comes with the installer",
    "yt-dlp güncellendi. Değişikliğin geçerli olması için Satsuma'yı yeniden başlatın.":
        "yt-dlp was updated. Restart Satsuma for the change to take effect.",
    "Tüm ayarlar varsayılana dönsün mü?": "Reset all settings to their defaults?",
    "Hakkında": "About",
    "Geliştirici: {author}  ·  ": "Developer: {author}  ·  ",
    "✗ (Deno önerilir)": "✗ (Deno recommended)",
    "Ayarlar: {path}": "Settings: {path}",
    "GitHub'da aç": "Open on GitHub",
    "Güncellemeleri denetle": "Check for updates",
    "Sorun bildir": "Report a problem",
    "Sürüm notları": "Release notes",
    "Varsayılanlara dön": "Reset to defaults",
    "Açılışta güncellemeleri denetle": "Check for updates at startup",
    "Günde en fazla bir kez GitHub'daki son sürüme bakar": "Looks up the latest version on GitHub at most once a day",
    "Denetleniyor…": "Checking…",
    "Denetlenemedi: internet bağlantısını kontrol edin": "Couldn't check: please check your internet connection",
    "Yeni sürüm var: v{v} — üstteki bildirimden indirebilirsiniz": "New version available: v{v} — download it from the banner at the top",
    "✓ En güncel sürümü kullanıyorsunuz (v{v})": "✓ You're on the latest version (v{v})",

    # --- tepsi
    "Göster": "Show",
    "İndirme klasörünü aç": "Open download folder",
    "Tüm indirmeleri durdur": "Stop all downloads",
    "Çıkış": "Quit",

    # --- motor / hatalar
    "Video ve ses birleştiriliyor…": "Merging video and audio…",
    "Ses dönüştürülüyor…": "Converting audio…",
    "Altyazı gömülüyor…": "Embedding subtitles…",
    "Altyazı dönüştürülüyor…": "Converting subtitles…",
    "Kapak resmi ekleniyor…": "Adding cover art…",
    "Bilgiler yazılıyor…": "Writing metadata…",
    "Son dokunuşlar…": "Finishing up…",
    "Bilgi alınamadı": "Couldn't get information",
    "Özel ya da silinmiş": "Private or deleted",
    "Playlist boş ya da erişilemiyor.": "The playlist is empty or unavailable.",
    "YouTube bot doğrulaması istiyor. Ayarlar › Gelişmiş'ten tarayıcı çerezlerini seçin.":
        "YouTube wants bot verification. Choose browser cookies in Settings › Advanced.",
    "Yaş kısıtlamalı video. Ayarlar › Gelişmiş'ten tarayıcı çerezlerini seçin.":
        "Age-restricted video. Choose browser cookies in Settings › Advanced.",
    "Bu video özel (gizli).": "This video is private.",
    "Bu video yalnızca kanal üyelerine açık.": "This video is for channel members only.",
    "Video kullanılamıyor (kaldırılmış ya da bölge kısıtlı).": "Video unavailable (removed or region-locked).",
    "Erişim reddedildi (403). Ayarlar › Gelişmiş'ten yt-dlp'yi güncelleyin.":
        "Access denied (403). Update yt-dlp in Settings › Advanced.",
    "Çok fazla istek (429). Bir süre bekleyip tekrar deneyin.": "Too many requests (429). Wait a while and try again.",
    "Desteklenmeyen bağlantı.": "Unsupported link.",
    "Geçersiz bağlantı.": "Invalid link.",
    "FFmpeg gerekli ama bulunamadı ya da hata verdi.": "FFmpeg is needed but wasn't found or failed.",
    "Diskte yer kalmadı.": "The disk is full.",
    "İnternet bağlantısı yok.": "No internet connection.",
    "Parçalı indirme yarım kaldı: {err}": "Segmented download didn't finish: {err}",
    "Beklenmeyen yanıt: {status}": "Unexpected response: {status}",
    "Bağlantı erken kapandı": "The connection closed early",
    "Erişim reddedildi (403). {s} sn sonra {n} bağlantıyla kaldığı yerden devam edilecek… ({a}/{b})":
        "Access denied (403). Resuming in {s}s with {n} connections… ({a}/{b})",
    "Günlük dosyasını aç": "Open log file",
    "Sorun olursa bu dosyayı paylaşın": "If something goes wrong, share this file",
}

CATALOGS = {"en": EN}
