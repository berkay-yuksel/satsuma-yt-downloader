"""Sürüm bilgisi — Semantic Versioning (ANA.KÜÇÜK.YAMA).

Yeni sürüm çıkarmak için: bu numarayı artır, CHANGELOG.md'ye bölüm ekle,
`git tag vX.Y.Z && git push --tags` — GitHub Actions Setup.exe'yi derleyip Release'e ekler.
"""
__version__ = "1.1.0"
VERSION_INFO = tuple(int(x) for x in __version__.split("."))
APP_NAME = "Satsuma"
APP_FULL_NAME = "Satsuma YouTube Downloader"
APP_ID = "Satsuma.YouTubeDownloader"
AUTHOR = "Berkay Yüksel"
GITHUB_USER = "berkay-yuksel"
GITHUB_REPO = "berkay-yuksel/satsuma-yt-downloader"
REPO_URL = f"https://github.com/{GITHUB_REPO}"
RELEASES_URL = f"{REPO_URL}/releases"
ISSUES_URL = f"{REPO_URL}/issues"
