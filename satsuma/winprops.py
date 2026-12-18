"""Windows görev çubuğu kimliği (AppUserModelID).

Satsuma pythonw.exe ile çalıştığı için, ek bilgi verilmezse görev çubuğuna sabitlenen simge
Python'un simgesi olur ve Python'u açar. Burada:
  * kısayollara (.lnk) uygulamanın AppUserModelID'si yazılır; Windows sabitlerken bu kısayolu kullanır,
  * pencereye aynı kimlik ile "yeniden başlatma" komutu, simgesi ve adı yazılır.
Yalnızca Windows'ta çalışır; hata olursa sessizce vazgeçilir (çağıranlar try/except ile sarar).
"""
from __future__ import annotations

import ctypes
import sys
from ctypes import POINTER, Structure, byref, c_ubyte, c_ulong, c_ushort, c_void_p, c_wchar_p, cast

IS_WIN = sys.platform.startswith("win")
if IS_WIN:
    from ctypes import HRESULT, WINFUNCTYPE, wintypes


class GUID(Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", c_ushort), ("Data3", c_ushort), ("Data4", c_ubyte * 8)]

    @classmethod
    def parse(cls, text: str) -> "GUID":
        g = cls()
        ctypes.oledll.ole32.CLSIDFromString(c_wchar_p(text), byref(g))
        return g


class PROPERTYKEY(Structure):
    _fields_ = [("fmtid", GUID), ("pid", ctypes.c_uint32)]


class PROPVARIANT(Structure):
    # vt + 3 ayrılmış WORD, ardından birlik (x64'te 16, x86'da 8 bayt)
    _fields_ = [("vt", c_ushort), ("r1", c_ushort), ("r2", c_ushort), ("r3", c_ushort),
                ("ptr", c_void_p), ("pad", c_void_p)]


VT_LPWSTR = 31
CLSCTX_INPROC_SERVER = 1
STGM_READWRITE = 2

_FMTID_AUMID = "{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}"
_IID_IPropertyStore = "{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}"
_CLSID_ShellLink = "{00021401-0000-0000-C000-000000000046}"
_IID_IShellLinkW = "{000214F9-0000-0000-C000-000000000046}"
_IID_IPersistFile = "{0000010B-0000-0000-C000-000000000046}"


def _key(pid: int) -> PROPERTYKEY:
    return PROPERTYKEY(GUID.parse(_FMTID_AUMID), pid)


# PKEY_AppUserModel_*
PID_RELAUNCH_COMMAND, PID_RELAUNCH_ICON, PID_RELAUNCH_NAME, PID_ID = 2, 3, 4, 5


def _method(obj: c_void_p, index: int, *argtypes):
    """COM nesnesinin sanal tablosundaki index. yöntemi (HRESULT döndüren) çağrılabilir yapar."""
    vtbl = cast(obj, POINTER(POINTER(c_void_p))).contents
    fn = WINFUNCTYPE(HRESULT, c_void_p, *argtypes)(vtbl[index])
    return lambda *a: fn(obj, *a)


def _release(obj: c_void_p) -> None:
    if obj:
        vtbl = cast(obj, POINTER(POINTER(c_void_p))).contents
        WINFUNCTYPE(c_ulong, c_void_p)(vtbl[2])(obj)


def _set_strings(store: c_void_p, values: list[tuple[int, str]]) -> None:
    set_value = _method(store, 6, POINTER(PROPERTYKEY), POINTER(PROPVARIANT))   # IPropertyStore::SetValue
    keep = []
    for pid, text in values:
        buf = ctypes.create_unicode_buffer(text)
        keep.append(buf)
        pv = PROPVARIANT()
        pv.vt = VT_LPWSTR
        pv.ptr = ctypes.addressof(buf)
        set_value(byref(_key(pid)), byref(pv))      # mağaza değeri kendine kopyalar
    _method(store, 7)()                              # IPropertyStore::Commit


def _co_init() -> bool:
    rc = ctypes.windll.ole32.CoInitialize(None)
    return rc in (0, 1)   # S_OK / S_FALSE: CoUninitialize ile eşleştirilmeli


def set_window(hwnd: int, app_id: str, command: str, icon: str, name: str) -> None:
    """Pencereyi app_id'ye bağlar; sabitlenince 'command' çalıştırılır, 'icon' gösterilir."""
    if not IS_WIN:
        return
    init = _co_init()
    store = c_void_p()
    try:
        fn = ctypes.oledll.shell32.SHGetPropertyStoreForWindow
        fn.argtypes = [wintypes.HWND, POINTER(GUID), POINTER(c_void_p)]
        fn(hwnd, byref(GUID.parse(_IID_IPropertyStore)), byref(store))
        # yeniden başlatma bilgileri kimlikten önce yazılır
        _set_strings(store, [(PID_RELAUNCH_COMMAND, command), (PID_RELAUNCH_ICON, icon),
                             (PID_RELAUNCH_NAME, name), (PID_ID, app_id)])
    finally:
        _release(store)
        if init:
            ctypes.windll.ole32.CoUninitialize()


def set_shortcut_id(path: str, app_id: str) -> None:
    """Var olan bir .lnk kısayoluna AppUserModelID yazar."""
    if not IS_WIN:
        return
    init = _co_init()
    link, persist, store = c_void_p(), c_void_p(), c_void_p()
    try:
        ctypes.oledll.ole32.CoCreateInstance(byref(GUID.parse(_CLSID_ShellLink)), None, CLSCTX_INPROC_SERVER,
                                             byref(GUID.parse(_IID_IShellLinkW)), byref(link))
        query = _method(link, 0, POINTER(GUID), POINTER(c_void_p))             # QueryInterface
        query(byref(GUID.parse(_IID_IPersistFile)), byref(persist))
        query(byref(GUID.parse(_IID_IPropertyStore)), byref(store))
        _method(persist, 5, c_wchar_p, c_ulong)(str(path), STGM_READWRITE)      # IPersistFile::Load
        _set_strings(store, [(PID_ID, app_id)])
        _method(persist, 6, c_wchar_p, wintypes.BOOL)(str(path), True)         # IPersistFile::Save
    finally:
        for obj in (store, persist, link):
            _release(obj)
        if init:
            ctypes.windll.ole32.CoUninitialize()
