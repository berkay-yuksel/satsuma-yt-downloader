"""Windows görev çubuğu kimliği (AppUserModelID) — sabitlenince Python simgesi çıkmasın diye.

Satsuma gömülü pythonw.exe içinde çalışır. Windows, görev çubuğuna sabitlenen bir pencere için
varsayılan olarak *süreç dosyasını* (pythonw.exe) sabitler: simge Python logosu olur, tıklayınca da
Satsuma değil çıplak Python açılır. Bunu önlemek için:

  1. Pencereye AppUserModelID + "yeniden başlatma" özellikleri yazılır
     (RelaunchCommand = Satsuma.exe, RelaunchIconResource = mandalina simgesi, ad = Satsuma).
     Windows sabitlerken bunları kullanır.
  2. Başlat menüsü / masaüstü kısayollarına aynı AppUserModelID yazılır; böylece kısayoldan açılan
     pencere, sabitlenmiş simge ve çalışan uygulama görev çubuğunda tek bir düğmede toplanır.

Yalnızca ctypes kullanır (pywin32 gerekmez). Windows dışında hiçbir şey yapmaz; her hata sessizce
yutulur — bu özellikler eksik olsa bile uygulama çalışmaya devam eder.
"""
from __future__ import annotations

import sys

IS_WIN = sys.platform.startswith("win")

if IS_WIN:
    import ctypes
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort),
                    ("Data3", ctypes.c_ushort), ("Data4", ctypes.c_ubyte * 8)]

    class PROPERTYKEY(ctypes.Structure):
        _fields_ = [("fmtid", GUID), ("pid", ctypes.c_ulong)]

    class PROPVARIANT(ctypes.Structure):
        # vt + 3 ayrılmış alan + birlik (x64'te 16, x86'da 8 bayt)
        _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                    ("r3", ctypes.c_ushort), ("ptr", ctypes.c_void_p), ("pad", ctypes.c_void_p)]

    VT_LPWSTR = 31
    VT_BOOL = 11
    GPS_READWRITE = 2
    _ole32 = ctypes.windll.ole32
    _shell32 = ctypes.windll.shell32

    def _guid(text: str) -> GUID:
        g = GUID()
        _ole32.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(g))
        return g

    IID_IPropertyStore = _guid("{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}")
    _FMT = "{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}"  # System.AppUserModel.*

    def _pkey(pid: int) -> PROPERTYKEY:
        return PROPERTYKEY(_guid(_FMT), pid)

    PKEY_RelaunchCommand = _pkey(2)
    PKEY_RelaunchIconResource = _pkey(3)
    PKEY_RelaunchDisplayNameResource = _pkey(4)
    PKEY_ID = _pkey(5)

    def _method(obj: int, index: int, *argtypes):
        vtbl = ctypes.cast(ctypes.c_void_p(obj), ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        proto = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *argtypes)
        return lambda *args: proto(vtbl[index])(obj, *args)

    class _Store:
        """Bir IPropertyStore işaretçisinin küçük sarmalayıcısı (SetValue/Commit/Release)."""

        def __init__(self, ptr: int) -> None:
            self.ptr = ptr
            self._keep: list = []

        def set_str(self, key: PROPERTYKEY, value: str) -> None:
            buf = ctypes.create_unicode_buffer(value)
            self._keep.append(buf)
            pv = PROPVARIANT(vt=VT_LPWSTR, ptr=ctypes.cast(buf, ctypes.c_void_p))
            _method(self.ptr, 6, ctypes.POINTER(PROPERTYKEY), ctypes.POINTER(PROPVARIANT))(
                ctypes.byref(key), ctypes.byref(pv))

        def get_str(self, key: PROPERTYKEY) -> str | None:
            pv = PROPVARIANT()
            _method(self.ptr, 5, ctypes.POINTER(PROPERTYKEY), ctypes.POINTER(PROPVARIANT))(
                ctypes.byref(key), ctypes.byref(pv))
            if pv.vt == VT_LPWSTR and pv.ptr:
                value = ctypes.wstring_at(pv.ptr)
                _ole32.PropVariantClear(ctypes.byref(pv))
                return value
            return None

        def commit(self) -> None:
            _method(self.ptr, 7)()

        def release(self) -> None:
            if self.ptr:
                _method(self.ptr, 2)()
                self.ptr = 0

    def _co_init() -> None:
        try:
            _ole32.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED; zaten başlatıldıysa zararsız
        except Exception:
            pass


def set_process_app_id(app_id: str) -> None:
    if not IS_WIN:
        return
    try:
        _shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(app_id))
    except Exception:
        pass


def toplevel_hwnd(tk_widget) -> int:
    """Tk kök penceresinin gerçek (çerçeveli) HWND'si."""
    if not IS_WIN:
        return 0
    try:
        hwnd = ctypes.windll.user32.GetParent(tk_widget.winfo_id())
        return hwnd or tk_widget.winfo_id()
    except Exception:
        return 0


def set_window_identity(hwnd: int, app_id: str, relaunch_cmd: str, icon_resource: str, display_name: str) -> bool:
    """Pencereye AppUserModelID ve sabitleme (yeniden başlatma) bilgilerini yazar."""
    if not IS_WIN or not hwnd:
        return False
    _co_init()
    ptr = ctypes.c_void_p()
    try:
        hr = _shell32.SHGetPropertyStoreForWindow(wintypes.HWND(hwnd), ctypes.byref(IID_IPropertyStore),
                                                  ctypes.byref(ptr))
        if hr != 0 or not ptr.value:
            return False
        store = _Store(ptr.value)
        try:
            # Sıra önemli: önce yeniden başlatma bilgileri, en son kimlik (Windows kimliği görünce okur)
            store.set_str(PKEY_RelaunchCommand, relaunch_cmd)
            store.set_str(PKEY_RelaunchDisplayNameResource, display_name)
            store.set_str(PKEY_RelaunchIconResource, icon_resource)
            store.set_str(PKEY_ID, app_id)
            store.commit()
        finally:
            store.release()
        return True
    except Exception:
        return False


def _shortcut_via_parsing_name(lnk_path: str, app_id: str) -> bool:
    ptr = ctypes.c_void_p()
    hr = _shell32.SHGetPropertyStoreFromParsingName(ctypes.c_wchar_p(str(lnk_path)), None, GPS_READWRITE,
                                                    ctypes.byref(IID_IPropertyStore), ctypes.byref(ptr))
    if hr != 0 or not ptr.value:
        return False
    store = _Store(ptr.value)
    try:
        if store.get_str(PKEY_ID) != app_id:
            store.set_str(PKEY_ID, app_id)
            store.commit()
    finally:
        store.release()
    return True


def _shortcut_via_shelllink(lnk_path: str, app_id: str) -> bool:
    """Yedek yol: IShellLink ile aç → IPropertyStore'a yaz → IPersistFile ile kaydet."""
    clsid_link = _guid("{00021401-0000-0000-C000-000000000046}")
    iid_link = _guid("{000214F9-0000-0000-C000-000000000046}")
    iid_pf = _guid("{0000010B-0000-0000-C000-000000000046}")
    link, pf, ps = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    hr = _ole32.CoCreateInstance(ctypes.byref(clsid_link), None, 1, ctypes.byref(iid_link), ctypes.byref(link))
    if hr != 0 or not link.value:
        return False
    qi = _method(link.value, 0, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))
    try:
        qi(ctypes.byref(iid_pf), ctypes.byref(pf))
        _method(pf.value, 5, ctypes.c_wchar_p, ctypes.c_ulong)(str(lnk_path), 2)    # Load(STGM_READWRITE)
        qi(ctypes.byref(IID_IPropertyStore), ctypes.byref(ps))
        store = _Store(ps.value)
        try:
            store.set_str(PKEY_ID, app_id)
            store.commit()
        finally:
            store.release()
        _method(pf.value, 6, ctypes.c_wchar_p, ctypes.c_int)(str(lnk_path), 1)      # Save(fRemember=TRUE)
        return True
    finally:
        if pf.value:
            _method(pf.value, 2)()
        _method(link.value, 2)()


def set_shortcut_app_id(lnk_path: str, app_id: str) -> bool:
    """Bir .lnk kısayoluna AppUserModelID yazar (zaten doğruysa dokunmaz)."""
    if not IS_WIN:
        return False
    _co_init()
    for way in (_shortcut_via_parsing_name, _shortcut_via_shelllink):
        try:
            if way(lnk_path, app_id):
                return True
        except Exception:
            continue
    return False
