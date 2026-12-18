# Sürüm notları

Bu proje [Semantic Versioning](https://semver.org/lang/tr/) kullanır: `ANA.KÜÇÜK.YAMA`.
Sürüm numarası `satsuma/version.py` içindedir; uygulamanın başlığında, Ayarlar › Hakkında'da ve
`python -m satsuma --version` çıktısında görünür.

## [1.0.0] — 2026-12-18
İlk sürüm.

- **Türkçe ve İngilizce arayüz.** Dil kurulum sırasında sorulur, **Ayarlar › Dil / Language** bölümünden
  istendiğinde değiştirilir; değişiklik anında uygulanır, kuyruk ve süren indirmeler etkilenmez.
- **Önizleme paneli:** bağlantı yapıştırılınca video incelenir; yalnızca o videoda **gerçekten bulunan**
  kaliteler, fps ve **tahmini dosya boyutları** gösterilir. Kalite seçip kuyruğa eklersiniz.
- **Playlist seçim ekranı:** listedeki videolar tabloda; tek tek ya da toplu seçim, her videonun ve
  toplamın boyutu (arka planda hesaplanır). Özel/silinmiş videolar otomatik ayıklanır.
- Birden fazla bağlantıda ortak kalite seçimi ve bağlantı bazında dahil et/çıkar.
- **Parçalı indirme:** dosya parçalara bölünüp 4/8/16 bağlantıyla aynı anda indirilir ve birleştirilir.
- Altyazı indirme (dil seçimi, otomatik altyazı, videoya gömme ya da ayrı .srt), mp4/mkv, mp3/m4a/opus.
- **Sistem tepsisi:** “Tepsiye küçült” düğmesi, isteğe bağlı olarak kapat/küçült düğmesiyle tepsiye gitme,
  indirme bitince bildirim.
- Kuyrukta **çoklu seçim** (seçilenleri kaldır/durdur), **Oynat** düğmesi (playlist için .m3u),
  çift tıkla oynat, sağ tık menüsü.
- **Windows kurulum programı** (`Satsuma-1.0.0-Windows-x64-Setup.exe`): Python gerektirmez; FFmpeg ve Deno
  içinde gelir. Kurulumda dil seçilir; masaüstü + Başlat menüsü kısayolu, “Uygulamalar” listesine kayıt ve kaldırıcı.
- macOS/Linux için `install.sh`: uygulamalar menüsü ve masaüstü kısayolu, kaldırıcı.
- Windows'ta görev çubuğuna sabitlendiğinde Satsuma kendi simgesiyle görünür.
- Tek örnek: Satsuma zaten açıksa yeniden açmak mevcut pencereyi öne getirir.
- Ayarlar › Hakkında: GitHub sayfası ve Sürümler (Releases) bağlantıları.
