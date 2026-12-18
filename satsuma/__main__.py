"""python -m satsuma [--version | --install-shortcuts | --remove-shortcuts | --set-language tr|en | URL...]

Satsuma.pyw ve paketlenmiş Satsuma.exe de aynı cli() işlevini kullanır.
"""
import sys


def _out(text: str) -> None:
    if sys.stdout is not None:  # konsolsuz exe'de stdout yoktur
        print(text)


def cli(args: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if args is None else args)
    if "--version" in args:
        from .version import APP_FULL_NAME, __version__
        _out(f"{APP_FULL_NAME} {__version__}")
        return
    if "--set-language" in args:  # kurulum programı kullanır; arayüz kütüphanesi gerektirmez
        from .common import Settings
        from .i18n import LANGUAGES
        i = args.index("--set-language")
        lang = (args[i + 1] if i + 1 < len(args) else "").strip().lower()
        if lang not in LANGUAGES:
            if sys.stderr is not None:
                print(f"usage: --set-language {'|'.join(LANGUAGES)}", file=sys.stderr)
            sys.exit(2)
        s = Settings.load()
        s.language = lang
        s.save()
        _out(lang)
        args = [a for a in args if a not in ("--set-language", lang)]
        if not args:
            return
    if "--self-test" in args:  # derleme sonrası: arayüz gerçekten kurulabiliyor mu?
        i = args.index("--self-test")
        report = args[i + 1] if i + 1 < len(args) else None
        sys.exit(_self_test(report))
    if "--install-shortcuts" in args or "--remove-shortcuts" in args:
        from . import shortcuts  # arayüz kütüphanesi gerektirmez
        out = shortcuts.install() if "--install-shortcuts" in args else shortcuts.uninstall()
        _out("\n".join(out) or "-")
        return
    from .app import main
    main(args)


def _self_test(report: str | None) -> int:
    """Ana pencereyi ve ayarlar sayfasını kurup kapatır; hata olursa 1 döner ve ayrıntıyı rapora yazar."""
    import traceback
    try:
        from .app import App
        app = App()
        app.update()
        app.toggle_settings()
        app.update()
        app.change_language("en" if app.settings.language != "en" else "tr")
        app.update()
        app.destroy()
        result, text = 0, "OK"
    except Exception:
        result, text = 1, traceback.format_exc()
    if report:
        with open(report, "w", encoding="utf-8") as fh:
            fh.write(text)
    return result


if __name__ == "__main__":
    cli()
