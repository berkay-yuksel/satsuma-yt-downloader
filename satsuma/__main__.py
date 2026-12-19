"""python -m satsuma [--version | --install-shortcuts | --remove-shortcuts | URL...]"""
import sys


def cli() -> None:
    args = sys.argv[1:]
    if "--version" in args:
        from .version import APP_FULL_NAME, __version__
        print(f"{APP_FULL_NAME} {__version__}")
        return
    if "--install-shortcuts" in args or "--remove-shortcuts" in args:
        from . import shortcuts  # arayüz kütüphanesi gerektirmez
        out = shortcuts.install() if "--install-shortcuts" in args else shortcuts.uninstall()
        print("\n".join(out) or "-")
        return
    from .app import main
    main(args)


cli()
