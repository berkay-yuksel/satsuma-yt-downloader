# Üçüncü taraf bileşenler

Satsuma'nın kendi kaynak kodu [MIT Lisansı](LICENSE) ile dağıtılır. Windows kurulum dosyası
(`Satsuma-Setup-*.exe`) aşağıdaki bileşenleri, kendi lisanslarıyla birlikte içerir:

| Bileşen | Lisans | Kaynak |
|---|---|---|
| Python 3.12 (python-build-standalone) | PSF License | https://github.com/astral-sh/python-build-standalone |
| Tcl/Tk | Tcl/Tk License (BSD tarzı) | https://www.tcl.tk |
| yt-dlp | Unlicense | https://github.com/yt-dlp/yt-dlp |
| yt-dlp-ejs | Unlicense | https://github.com/yt-dlp/ejs |
| CustomTkinter | MIT | https://github.com/TomSchimansky/CustomTkinter |
| Pillow | MIT-CMU (HPND) | https://github.com/python-pillow/Pillow |
| pystray | LGPL-3.0 | https://github.com/moses-palmer/pystray |
| psutil | BSD-3-Clause | https://github.com/giampaolo/psutil |
| imageio-ffmpeg (FFmpeg ikili dosyası dahil) | BSD-2-Clause; FFmpeg: GPL-3.0 | https://github.com/imageio/imageio-ffmpeg · https://ffmpeg.org/download.html |
| Deno | MIT | https://github.com/denoland/deno |
| certifi, requests, urllib3, websockets, brotli, pycryptodomex, mutagen | Açık kaynak (kendi lisansları) | PyPI |

FFmpeg GPL lisanslı bir program olarak ayrı bir çalıştırılabilir dosyada gelir; Satsuma onu yalnızca
komut satırından çağırır. FFmpeg'in kaynak koduna yukarıdaki bağlantıdan ulaşılabilir.
