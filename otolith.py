import ctypes
from ctypes import wintypes
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox
import os


def _get_appdata_dir():
    try:
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            d = os.path.join(appdata, "Otolith")
            os.makedirs(d, exist_ok=True)
            return d
    except Exception:
        pass
    return ""


def get_resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def log_debug(message):
    def _write(path):
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {message}\n")
    try:
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            _write(os.path.join(base_dir, "otolith_debug.log"))
            return
        except OSError:
            pass
        appdata_dir = _get_appdata_dir()
        if appdata_dir:
            _write(os.path.join(appdata_dir, "otolith_debug.log"))
    except Exception:
        pass


def get_config_path():
    try:
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        test_path = os.path.join(base_dir, "otolith_config.txt")
        if os.access(base_dir, os.W_OK):
            return test_path
    except Exception:
        pass
    appdata_dir = _get_appdata_dir()
    if appdata_dir:
        return os.path.join(appdata_dir, "otolith_config.txt")
    return "otolith_config.txt"


def load_config():
    global target_trackpad_hwid
    try:
        path = get_config_path()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                val = f.read().strip()
                if val:
                    target_trackpad_hwid = val
                    log_debug(
                        f"Loaded target trackpad HWID from config: {target_trackpad_hwid}")
    except Exception as e:
        log_debug(f"Failed to load config: {e}")


def save_config(hwid):
    try:
        path = get_config_path()
        with open(path, "w", encoding="utf-8") as f:
            f.write(hwid)
        log_debug(f"Saved target trackpad HWID to config: {hwid}")
    except Exception as e:
        log_debug(f"Failed to save config: {e}")


def clear_config():
    global target_trackpad_hwid
    target_trackpad_hwid = None
    try:
        path = get_config_path()
        if os.path.exists(path):
            os.remove(path)
        log_debug("Cleared target trackpad HWID config")
    except Exception as e:
        log_debug(f"Failed to clear config: {e}")


# Win32 APIs and libraries
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
shell32 = ctypes.windll.shell32

# Win32 Constants
WM_USER = 0x0400
WM_TRAYICON = WM_USER + 1
WM_RBUTTONUP = 0x0205
WM_LBUTTONDBLCLK = 0x0203
WM_HOTKEY = 0x0312
WM_COMMAND = 0x0111
WM_DESTROY = 0x0002
WM_MOUSEMOVE = 0x0200
WM_INPUT = 0x00FF

WH_MOUSE_LL = 14

DM_DISPLAYORIENTATION = 0x00800000
DM_PELSWIDTH = 0x00080000
DM_PELSHEIGHT = 0x00100000

# Screen Orientations
DMDO_DEFAULT = 0
DMDO_90 = 1
DMDO_180 = 2
DMDO_270 = 3

# Hotkey Modifiers
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002

# Menu IDs
IDM_TOGGLE_COMPENSATION = 1001
IDM_ROTATE_0 = 1002
IDM_ROTATE_90 = 1003
IDM_ROTATE_180 = 1004
IDM_ROTATE_270 = 1005
IDM_EXIT = 1006
IDM_TOGGLE_SCREEN_ROTATION = 1007

# Raw Input Constants
RID_INPUT = 0x10000003
RIDI_DEVICENAME = 0x20000007
RIDEV_INPUTSINK = 0x00000100

# Structures


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_ulonglong)
    ]


class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [
        ("usUsagePage", wintypes.USHORT),
        ("usUsage", wintypes.USHORT),
        ("dwFlags", wintypes.DWORD),
        ("hwndTarget", wintypes.HWND),
    ]


class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [
        ("dwType", wintypes.DWORD),
        ("dwSize", wintypes.DWORD),
        ("hDevice", wintypes.HANDLE),
        ("wParam", wintypes.WPARAM),
    ]


class RAWINPUT(ctypes.Structure):
    # Only the header is read; the data union is accessed via raw buffer offset.
    _fields_ = [("header", RAWINPUTHEADER)]


# Ctypes callback prototypes
WNDPROC = ctypes.WINFUNCTYPE(
    ctypes.c_int64, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
HOOKPROC = ctypes.WINFUNCTYPE(
    ctypes.c_int64, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", ctypes.c_void_p),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uTimeoutOrVersion", wintypes.UINT),  # Union
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", ctypes.c_ubyte * 16),
        ("hBalloonIcon", wintypes.HICON),
    ]


class DEVMODEW(ctypes.Structure):
    _fields_ = [
        ("dmDeviceName", wintypes.WCHAR * 32),
        ("dmSpecVersion", wintypes.WORD),
        ("dmDriverVersion", wintypes.WORD),
        ("dmSize", wintypes.WORD),
        ("dmDriverExtra", wintypes.WORD),
        ("dmFields", wintypes.DWORD),
        ("dmPosition_x", wintypes.LONG),
        ("dmPosition_y", wintypes.LONG),
        ("dmDisplayOrientation", wintypes.DWORD),
        ("dmDisplayFixedOutput", wintypes.DWORD),
        ("dmColor", wintypes.SHORT),
        ("dmDuplex", wintypes.SHORT),
        ("dmYResolution", wintypes.SHORT),
        ("dmTTOption", wintypes.SHORT),
        ("dmCollate", wintypes.SHORT),
        ("dmFormName", wintypes.WCHAR * 32),
        ("dmLogPixels", wintypes.WORD),
        ("dmBitsPerPel", wintypes.DWORD),
        ("dmPelsWidth", wintypes.DWORD),
        ("dmPelsHeight", wintypes.DWORD),
        ("dmDisplayFlags", wintypes.DWORD),
        ("dmDisplayFrequency", wintypes.DWORD),
        ("dmICMMethod", wintypes.DWORD),
        ("dmICMIntent", wintypes.DWORD),
        ("dmMediaType", wintypes.DWORD),
        ("dmDitherType", wintypes.DWORD),
        ("dmReserved1", wintypes.DWORD),
        ("dmReserved2", wintypes.DWORD),
        ("dmPanningWidth", wintypes.DWORD),
        ("dmPanningHeight", wintypes.DWORD),
    ]

# Explicit ctypes function signatures to prevent 64-bit truncation or overflow errors


# kernel32
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.GetLastError.argtypes = []
kernel32.GetLastError.restype = wintypes.DWORD

# user32
user32.DefWindowProcW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = ctypes.c_int64
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wintypes.ATOM
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID
]
user32.CreateWindowExW.restype = wintypes.HWND
user32.DestroyWindow.argtypes = [wintypes.HWND]
user32.DestroyWindow.restype = wintypes.BOOL
user32.PostQuitMessage.argtypes = [ctypes.c_int]
user32.PostQuitMessage.restype = None
user32.GetMessageW.argtypes = [ctypes.POINTER(
    wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = wintypes.BOOL
user32.PeekMessageW.argtypes = [ctypes.POINTER(
    wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
user32.PeekMessageW.restype = wintypes.BOOL
user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.TranslateMessage.restype = wintypes.BOOL
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.restype = ctypes.c_int64
user32.LoadIconW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
user32.LoadIconW.restype = wintypes.HICON
user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR,
                              wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.LoadImageW.restype = wintypes.HANDLE
user32.RegisterHotKey.argtypes = [
    wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL
user32.SetWindowsHookExW.argtypes = [
    ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
user32.UnhookWindowsHookEx.restype = wintypes.BOOL
user32.CallNextHookEx.argtypes = [
    ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = ctypes.c_int64
user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
user32.GetCursorPos.restype = wintypes.BOOL
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = wintypes.BOOL
user32.EnumDisplaySettingsW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(DEVMODEW)]
user32.EnumDisplaySettingsW.restype = wintypes.BOOL
user32.ChangeDisplaySettingsExW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(
    DEVMODEW), wintypes.HWND, wintypes.DWORD, wintypes.LPVOID]
user32.ChangeDisplaySettingsExW.restype = wintypes.LONG
user32.CreatePopupMenu.argtypes = []
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [wintypes.HMENU,
                               wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.AppendMenuW.restype = wintypes.BOOL
user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.DestroyMenu.restype = wintypes.BOOL
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL
user32.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT,
                                  ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, ctypes.c_void_p]
user32.TrackPopupMenu.restype = wintypes.BOOL

user32.RegisterRawInputDevices.argtypes = [
    ctypes.POINTER(RAWINPUTDEVICE), wintypes.UINT, wintypes.UINT]
user32.RegisterRawInputDevices.restype = wintypes.BOOL
user32.GetRawInputData.argtypes = [ctypes.c_void_p, wintypes.UINT,
                                   ctypes.c_void_p, ctypes.POINTER(wintypes.UINT), wintypes.UINT]
user32.GetRawInputData.restype = ctypes.c_int
user32.GetRawInputDeviceInfoW.argtypes = [
    wintypes.HANDLE, wintypes.UINT, ctypes.c_void_p, ctypes.POINTER(wintypes.UINT)]
user32.GetRawInputDeviceInfoW.restype = ctypes.c_int

# shell32
shell32.Shell_NotifyIconW.argtypes = [
    wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
shell32.Shell_NotifyIconW.restype = wintypes.BOOL

# Global Shared Application State
rotate_mouse_comp = True
rotate_screen_enabled = True
virtual_trackpad_orient = DMDO_DEFAULT
startup_orientation = DMDO_DEFAULT
h_hook = None
hwnd_window = None

last_device_is_touchpad = True
last_device_name = "Unknown"
device_name_cache = {}

target_trackpad_hwid = None
is_scanning = False
show_gui_event = False
quit_app_event = False

# Global callback references (held to prevent garbage collection)
global_wndproc_callback = None
global_mousehook_callback = None
is_processing_hook = False


def get_current_devmode():
    dm = DEVMODEW()
    dm.dmSize = ctypes.sizeof(DEVMODEW)
    if user32.EnumDisplaySettingsW(None, -1, ctypes.byref(dm)):
        return dm
    return None


def get_current_orientation():
    dm = get_current_devmode()
    if dm:
        return dm.dmDisplayOrientation
    return DMDO_DEFAULT


def set_display_orientation(orientation):
    log_debug(f"Requesting screen rotation to {orientation*90}°")
    dm = get_current_devmode()
    if not dm:
        log_debug("Error: Could not retrieve current display settings.")
        return False

    current_orient = dm.dmDisplayOrientation
    log_debug(
        f"Current orientation: {current_orient*90}°, dmFields: 0x{dm.dmFields:08x}, Resolution: {dm.dmPelsWidth}x{dm.dmPelsHeight}")

    if current_orient == orientation:
        log_debug("Screen is already at target orientation.")
        return True

    # Swap width and height if moving between portrait and landscape
    if (current_orient % 2) != (orientation % 2):
        dm.dmPelsWidth, dm.dmPelsHeight = dm.dmPelsHeight, dm.dmPelsWidth
        log_debug(
            f"Swapped resolution dimensions: {dm.dmPelsWidth}x{dm.dmPelsHeight}")

    dm.dmDisplayOrientation = orientation
    dm.dmFields |= DM_DISPLAYORIENTATION | DM_PELSWIDTH | DM_PELSHEIGHT

    result = user32.ChangeDisplaySettingsExW(
        None, ctypes.byref(dm), None, 0, None)
    if result == 0:
        log_debug(f"Screen rotated successfully to {orientation*90}°")
        return True
    else:
        log_debug(f"Error: ChangeDisplaySettingsExW failed with code {result}")
        return False


def change_orientation(orientation):
    global virtual_trackpad_orient, rotate_screen_enabled
    virtual_trackpad_orient = orientation
    log_debug(
        f"Changing target rotation to {orientation*90}°. rotate_screen_enabled={rotate_screen_enabled}")
    if rotate_screen_enabled:
        set_display_orientation(orientation)
    else:
        set_display_orientation(startup_orientation)


def get_raw_input_device_path(hDevice):
    if not hDevice:
        return ""
    if hDevice in device_name_cache:
        return device_name_cache[hDevice]

    pcbSize = wintypes.UINT(0)
    user32.GetRawInputDeviceInfoW(
        hDevice, RIDI_DEVICENAME, None, ctypes.byref(pcbSize))
    if pcbSize.value > 0:
        buffer = ctypes.create_unicode_buffer(pcbSize.value)
        if user32.GetRawInputDeviceInfoW(hDevice, RIDI_DEVICENAME, buffer, ctypes.byref(pcbSize)) != -1:
            path = buffer.value
            device_name_cache[hDevice] = path
            return path

    return ""


def is_touchpad_device(path):
    if not path:
        return False
    path_lower = path.lower()
    touchpad_keywords = ["elan", "synaptics", "synp",
                         "alpsp", "touchpad", "tpad", "etd", "crs"]
    if any(kw in path_lower for kw in touchpad_keywords):
        return True
    # Precision Touchpad (HID collection 5)
    if "col05" in path_lower or "precision" in path_lower:
        return True
    return False


def mouse_hook_callback(nCode, wParam, lParam):
    global is_processing_hook

    if nCode >= 0 and wParam == WM_MOUSEMOVE and not is_processing_hook:
        msg = wintypes.MSG()
        # Drain WM_INPUT only from our background window
        target_hwnd = hwnd_window
        while target_hwnd and user32.PeekMessageW(ctypes.byref(msg), target_hwnd, WM_INPUT, WM_INPUT, 1):
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

        if rotate_mouse_comp and last_device_is_touchpad:
            info = MSLLHOOKSTRUCT.from_address(lParam)

            if not (info.flags & 1):
                curr_pos = POINT()
                user32.GetCursorPos(ctypes.byref(curr_pos))

                dx = info.pt.x - curr_pos.x
                dy = info.pt.y - curr_pos.y

                if dx != 0 or dy != 0:
                    orient = virtual_trackpad_orient

                    if orient == DMDO_90:
                        rx = -dy
                        ry = dx
                    elif orient == DMDO_180:
                        rx = -dx
                        ry = -dy
                    elif orient == DMDO_270:
                        rx = dy
                        ry = -dx
                    else:
                        rx = dx
                        ry = dy

                    target_x = curr_pos.x + rx
                    target_y = curr_pos.y + ry

                    is_processing_hook = True
                    try:
                        user32.SetCursorPos(target_x, target_y)
                    finally:
                        is_processing_hook = False

                    return 1

    return user32.CallNextHookEx(None, nCode, wParam, lParam)

# Window Procedure for hidden notification window


def wnd_proc(hwnd, msg, wparam, lparam):
    global rotate_mouse_comp, show_gui_event, last_device_is_touchpad, last_device_name

    if msg == WM_INPUT:
        dwSize = wintypes.UINT(0)
        user32.GetRawInputData(ctypes.c_void_p(lparam), RID_INPUT, None, ctypes.byref(
            dwSize), ctypes.sizeof(RAWINPUTHEADER))

        if dwSize.value > 0:
            buffer = ctypes.create_string_buffer(dwSize.value)
            if user32.GetRawInputData(ctypes.c_void_p(lparam), RID_INPUT, buffer, ctypes.byref(dwSize), ctypes.sizeof(RAWINPUTHEADER)) != -1:
                header = RAWINPUTHEADER.from_buffer(buffer)
                h_device = header.hDevice
                if h_device:  # Ignore injected inputs (where hDevice is NULL)
                    path = get_raw_input_device_path(h_device)
                    if path:
                        global last_device_is_touchpad, last_device_name, target_trackpad_hwid, is_scanning

                        if is_scanning:
                            is_scanning = False
                            target_trackpad_hwid = path
                            save_config(path)
                            log_debug(f"Scan complete. Locked to: {path}")

                        if target_trackpad_hwid:
                            is_touch = (path == target_trackpad_hwid)
                        else:
                            is_touch = is_touchpad_device(path)

                        if is_touch != last_device_is_touchpad or path != last_device_name:
                            last_device_name = path
                            last_device_is_touchpad = is_touch
                            log_debug(
                                f"Device switch: touchpad={last_device_is_touchpad}, path={path}")
        return 0

    elif msg == WM_TRAYICON:
        if lparam == WM_RBUTTONUP:
            show_tray_menu(hwnd)
        elif lparam == WM_LBUTTONDBLCLK:
            show_gui_event = True
        return 0

    elif msg == WM_HOTKEY:
        hotkey_id = wparam
        if hotkey_id == 101:
            change_orientation(DMDO_DEFAULT)
        elif hotkey_id == 102:
            change_orientation(DMDO_270)  # Right Arrow -> 270°
        elif hotkey_id == 103:
            change_orientation(DMDO_180)
        elif hotkey_id == 104:
            change_orientation(DMDO_90)   # Left Arrow -> 90°
        return 0

    elif msg == WM_COMMAND:
        menu_id = wparam & 0xFFFF
        if menu_id == IDM_TOGGLE_COMPENSATION:
            rotate_mouse_comp = not rotate_mouse_comp
        elif menu_id == IDM_TOGGLE_SCREEN_ROTATION:
            rotate_screen_enabled = not rotate_screen_enabled
            change_orientation(virtual_trackpad_orient)
        elif menu_id == IDM_ROTATE_0:
            change_orientation(DMDO_DEFAULT)
        elif menu_id == IDM_ROTATE_90:
            change_orientation(DMDO_90)
        elif menu_id == IDM_ROTATE_180:
            change_orientation(DMDO_180)
        elif menu_id == IDM_ROTATE_270:
            change_orientation(DMDO_270)
        elif menu_id == IDM_EXIT:
            user32.DestroyWindow(hwnd)
        return 0

    elif msg == WM_DESTROY:
        cleanup()
        global quit_app_event
        quit_app_event = True
        user32.PostQuitMessage(0)
        return 0

    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


def show_tray_menu(hwnd):
    pos = POINT()
    user32.GetCursorPos(ctypes.byref(pos))
    hmenu = user32.CreatePopupMenu()

    comp_checked = 0x0008 if rotate_mouse_comp else 0x0000
    user32.AppendMenuW(hmenu, comp_checked,
                       IDM_TOGGLE_COMPENSATION, "Rotate Trackpad Input")

    screen_checked = 0x0008 if rotate_screen_enabled else 0x0000
    user32.AppendMenuW(hmenu, screen_checked, IDM_TOGGLE_SCREEN_ROTATION,
                       "Rotate Screen alongside Trackpad")

    user32.AppendMenuW(hmenu, 0x0800, 0, None)

    orient = virtual_trackpad_orient
    user32.AppendMenuW(hmenu, 0x0008 if orient ==
                       DMDO_DEFAULT else 0, IDM_ROTATE_0, "Target Rotation: 0°")
    user32.AppendMenuW(hmenu, 0x0008 if orient == DMDO_90 else 0,
                       IDM_ROTATE_90, "Target Rotation: 90°")
    user32.AppendMenuW(hmenu, 0x0008 if orient == DMDO_180 else 0,
                       IDM_ROTATE_180, "Target Rotation: 180°")
    user32.AppendMenuW(hmenu, 0x0008 if orient == DMDO_270 else 0,
                       IDM_ROTATE_270, "Target Rotation: 270°")

    user32.AppendMenuW(hmenu, 0x0800, 0, None)
    user32.AppendMenuW(hmenu, 0, IDM_EXIT, "Exit Otolith")

    user32.SetForegroundWindow(hwnd)
    user32.TrackPopupMenu(hmenu, 0, pos.x, pos.y, 0, hwnd, None)
    user32.DestroyMenu(hmenu)


def add_tray_icon(hwnd):
    nid = NOTIFYICONDATAW()
    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
    nid.hWnd = hwnd
    nid.uID = 1
    nid.uFlags = 0x01 | 0x02 | 0x04  # NIF_MESSAGE | NIF_ICON | NIF_TIP
    nid.uCallbackMessage = WM_TRAYICON

    icon_path = get_resource_path("icon.ico")
    # 1 = IMAGE_ICON, 0x0010 = LR_LOADFROMFILE
    hicon = user32.LoadImageW(None, icon_path, 1, 0, 0, 0x0010)
    if not hicon:
        # Standard IDI_APPLICATION
        hicon = user32.LoadIconW(None, ctypes.c_void_p(32512))

    nid.hIcon = hicon
    nid.szTip = "Otolith"
    shell32.Shell_NotifyIconW(0, ctypes.byref(nid))


def remove_tray_icon(hwnd):
    nid = NOTIFYICONDATAW()
    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
    nid.hWnd = hwnd
    nid.uID = 1
    shell32.Shell_NotifyIconW(2, ctypes.byref(nid))


def show_balloon_notification(title, message):
    if not hwnd_window:
        return
    nid = NOTIFYICONDATAW()
    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
    nid.hWnd = hwnd_window
    nid.uID = 1
    nid.uFlags = 0x10  # NIF_INFO
    nid.szInfo = message
    nid.szInfoTitle = title
    nid.dwInfoFlags = 1  # NIIF_INFO
    shell32.Shell_NotifyIconW(1, ctypes.byref(nid))


def register_hotkeys(hwnd):
    mods = MOD_CONTROL | MOD_ALT
    user32.RegisterHotKey(hwnd, 101, mods, 0x26)  # Up
    user32.RegisterHotKey(hwnd, 102, mods, 0x27)  # Right
    user32.RegisterHotKey(hwnd, 103, mods, 0x28)  # Down
    user32.RegisterHotKey(hwnd, 104, mods, 0x25)  # Left


def unregister_hotkeys(hwnd):
    for i in [101, 102, 103, 104]:
        user32.UnregisterHotKey(hwnd, i)


def install_mouse_hook():
    global h_hook, global_mousehook_callback
    global_mousehook_callback = HOOKPROC(mouse_hook_callback)
    h_module = kernel32.GetModuleHandleW(None)
    h_hook = user32.SetWindowsHookExW(
        WH_MOUSE_LL, global_mousehook_callback, h_module, 0)
    return h_hook is not None


def uninstall_mouse_hook():
    global h_hook
    if h_hook:
        user32.UnhookWindowsHookEx(h_hook)
        h_hook = None


def cleanup():
    global hwnd_window, startup_orientation
    if hwnd_window:
        unregister_hotkeys(hwnd_window)
        remove_tray_icon(hwnd_window)
    uninstall_mouse_hook()
    set_display_orientation(startup_orientation)


def win32_thread_proc():
    global startup_orientation, hwnd_window, global_wndproc_callback, virtual_trackpad_orient

    startup_orientation = get_current_orientation()
    virtual_trackpad_orient = startup_orientation
    global_wndproc_callback = WNDPROC(wnd_proc)

    wndclass = WNDCLASSW()
    wndclass.style = 0
    wndclass.lpfnWndProc = global_wndproc_callback
    wndclass.cbClsExtra = 0
    wndclass.cbWndExtra = 0
    wndclass.hInstance = kernel32.GetModuleHandleW(None)
    wndclass.hIcon = None
    wndclass.hCursor = None
    wndclass.hbrBackground = None
    wndclass.lpszMenuName = None
    wndclass.lpszClassName = "OtolithBackgroundClass"

    if not user32.RegisterClassW(ctypes.byref(wndclass)):
        err = kernel32.GetLastError()
        # 1410 = ERROR_CLASS_ALREADY_EXISTS (crash restart)
        if err != 1410:
            log_debug(f"Fatal: RegisterClassW failed with error {err}")
            return
        log_debug("RegisterClassW: class already exists, continuing.")

    hwnd_window = user32.CreateWindowExW(
        0, "OtolithBackgroundClass", "OtolithBackground", 0, 0, 0, 0, 0, None, None, wndclass.hInstance, None
    )
    if not hwnd_window:
        log_debug(
            f"Fatal: CreateWindowExW failed with error {kernel32.GetLastError()}")
        return

    add_tray_icon(hwnd_window)
    register_hotkeys(hwnd_window)

    _raw_devices = [
        (0x01, 0x02),  # Mouse
        (0x0D, 0x05),  # Precision Touchpad
        (0x0D, 0x02),  # Stylus / Pen
        (0x0D, 0x01),  # Digitizer
        (0x0D, 0x04),  # Touch Screen
    ]
    devices = (RAWINPUTDEVICE * len(_raw_devices))()
    for i, (page, usage) in enumerate(_raw_devices):
        devices[i].usUsagePage = page
        devices[i].usUsage = usage
        devices[i].dwFlags = RIDEV_INPUTSINK
        devices[i].hwndTarget = hwnd_window
    if not user32.RegisterRawInputDevices(devices, len(_raw_devices), ctypes.sizeof(RAWINPUTDEVICE)):
        log_debug(
            f"Error: RegisterRawInputDevices failed. Code: {kernel32.GetLastError()}")

    install_mouse_hook()

    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))


# Tkinter GUI implementation
root = None
lbl_orientation = None
lbl_device = None
var_comp = None
var_screen = None
lbl_target_hwid = None
btn_0 = None
btn_90 = None
btn_180 = None
btn_270 = None
_ORIENT_BTNS = []


def _short_hid_name(path):
    if path and "#" in path:
        parts = path.split("#")
        if len(parts) > 1:
            return parts[1]
    return path


ORIENT_NAMES = {
    DMDO_DEFAULT: "Landscape (0\u00b0)",
    DMDO_90:      "Portrait (90\u00b0 CW)",
    DMDO_180:     "Landscape Flipped (180\u00b0)",
    DMDO_270:     "Portrait Flipped (270\u00b0 CW)",
}


def toggle_compensation():
    global rotate_mouse_comp
    rotate_mouse_comp = var_comp.get()


def toggle_screen_rotation():
    global rotate_screen_enabled
    rotate_screen_enabled = var_screen.get()
    change_orientation(virtual_trackpad_orient)


def start_hwid_scan():
    global is_scanning
    is_scanning = True
    log_debug("Started trackpad HWID scanning mode...")


def clear_hwid_lock():
    clear_config()
    log_debug("Trackpad HWID lock cleared by user.")


def minimize_to_tray():
    root.withdraw()
    show_balloon_notification(
        "Otolith Running in Background",
        "Utility minimized to system tray. Double-click the tray icon to restore the control dashboard."
    )


# Declare PostMessageW argtypes once at module level so it is available before GUI starts
user32.PostMessageW.argtypes = [wintypes.HWND,
                                wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL


def exit_application():
    if messagebox.askokcancel("Exit Otolith", "This will restore display orientation and stop input rotation. Exit?"):
        global hwnd_window
        if hwnd_window:
            # Route through WM_COMMAND/IDM_EXIT so the message loop calls DestroyWindow cleanly.
            # Never post WM_DESTROY directly — that bypasses DefWindowProc teardown.
            user32.PostMessageW(hwnd_window, WM_COMMAND, IDM_EXIT, 0)


def poll_background_state():
    global quit_app_event, show_gui_event

    if quit_app_event:
        root.quit()
        return

    if show_gui_event:
        show_gui_event = False
        root.deiconify()
        root.lift()
        root.focus_force()

    # --- Orientation label ---
    orient = virtual_trackpad_orient
    lbl_orientation.config(text=ORIENT_NAMES.get(
        orient, f"Unknown ({orient})"))

    # --- Active device label ---
    if last_device_name == "Unknown":
        lbl_device.config(
            text="Move pointing device to identify...", fg="#a6adc8")
    else:
        lbl_device.config(
            text=_short_hid_name(last_device_name),
            fg="#a6e3a1" if last_device_is_touchpad else "#89b4fa"
        )

    # --- Checkbox sync (only update when state diverges) ---
    if var_comp.get() != rotate_mouse_comp:
        var_comp.set(rotate_mouse_comp)
    if var_screen.get() != rotate_screen_enabled:
        var_screen.set(rotate_screen_enabled)

    # --- HWID label ---
    if is_scanning:
        lbl_target_hwid.config(
            text="SCANNING... Swipe trackpad!", fg="#fab387")
    elif target_trackpad_hwid:
        lbl_target_hwid.config(text=_short_hid_name(
            target_trackpad_hwid), fg="#a6e3a1")
    else:
        lbl_target_hwid.config(text="None (Auto-Heuristic)", fg="#a6adc8")

    for code, btn in _ORIENT_BTNS:
        if btn:
            if code == orient:
                btn.config(bg="#cba6f7", fg="#11111b")
            else:
                btn.config(bg="#313244", fg="#cdd6f4")

    root.after(100, poll_background_state)


def create_gui():
    global root, lbl_orientation, lbl_device, var_comp, var_screen, lbl_target_hwid
    global btn_0, btn_90, btn_180, btn_270, _ORIENT_BTNS

    root = tk.Tk()
    root.title("Otolith")
    root.geometry("450x700")
    root.configure(bg="#11111b")
    root.resizable(False, False)

    try:
        root.iconbitmap(get_resource_path("icon.ico"))
    except Exception:
        pass

    # Minimize to tray instead of destroy
    root.protocol("WM_DELETE_WINDOW", minimize_to_tray)

    # Title Frame
    title_frame = tk.Frame(root, bg="#11111b")
    title_frame.pack(fill="x", pady=(20, 10))

    lbl_title = tk.Label(
        title_frame, text="OTOLITH", font=("Segoe UI", 24, "bold"),
        fg="#cba6f7", bg="#11111b"
    )
    lbl_title.pack()

    # Dashboard Panel Frame
    panel = tk.Frame(root, bg="#1e1e2e", bd=0)
    panel.pack(fill="both", expand=True, padx=25, pady=10)

    # Status Area
    lbl_status_title = tk.Label(
        panel, text="STATUS", font=("Arial", 9, "bold"),
        fg="#f5c2e7", bg="#1e1e2e"
    )
    lbl_status_title.pack(anchor="w", padx=15, pady=(12, 5))

    # Row 1: Orientation
    row1 = tk.Frame(panel, bg="#1e1e2e")
    row1.pack(fill="x", padx=15, pady=3)
    tk.Label(row1, text="Target Orientation:", font=("Arial", 10),
             fg="#cdd6f4", bg="#1e1e2e").pack(side="left")
    lbl_orientation = tk.Label(row1, text="Detecting...", font=(
        "Arial", 10, "bold"), fg="#f9e2af", bg="#1e1e2e")
    lbl_orientation.pack(side="right")

    # Row 2: Active device detection
    row2 = tk.Frame(panel, bg="#1e1e2e")
    row2.pack(fill="x", padx=15, pady=3)
    tk.Label(row2, text="Input Device:", font=("Arial", 10),
             fg="#cdd6f4", bg="#1e1e2e").pack(side="left")
    lbl_device = tk.Label(row2, text="No movement detected yet...", font=(
        "Arial", 9, "bold"), fg="#a6adc8", bg="#1e1e2e")
    lbl_device.pack(side="right")

    # Separator
    sep = tk.Frame(panel, height=1, bg="#313244")
    sep.pack(fill="x", padx=15, pady=10)

    # Settings Area
    lbl_settings_title = tk.Label(
        panel, text="SETTINGS", font=("Arial", 9, "bold"),
        fg="#f5c2e7", bg="#1e1e2e"
    )
    lbl_settings_title.pack(anchor="w", padx=15, pady=(0, 5))

    var_comp = tk.BooleanVar(value=rotate_mouse_comp)
    chk_comp = tk.Checkbutton(
        panel, text="Enable Trackpad Input Rotation", variable=var_comp,
        command=toggle_compensation, font=("Arial", 10), selectcolor="#11111b",
        activebackground="#1e1e2e", activeforeground="#cdd6f4",
        fg="#cdd6f4", bg="#1e1e2e", bd=0, highlightthickness=0
    )
    chk_comp.pack(anchor="w", padx=15, pady=2)

    var_screen = tk.BooleanVar(value=rotate_screen_enabled)
    chk_screen = tk.Checkbutton(
        panel, text="Rotate Screen alongside Trackpad", variable=var_screen,
        command=toggle_screen_rotation, font=("Arial", 10), selectcolor="#11111b",
        activebackground="#1e1e2e", activeforeground="#cdd6f4",
        fg="#cdd6f4", bg="#1e1e2e", bd=0, highlightthickness=0
    )
    chk_screen.pack(anchor="w", padx=15, pady=2)

    # Separator 2
    sep2 = tk.Frame(panel, height=1, bg="#313244")
    sep2.pack(fill="x", padx=15, pady=10)

    # HWID scan instruction label
    lbl_instruction = tk.Label(
        panel, text="Scan trackpad to lock rotation to it & isolate other pointing devices.",
        font=("Arial", 9, "italic"), fg="#a6adc8", bg="#1e1e2e"
    )
    lbl_instruction.pack(anchor="w", padx=15, pady=(0, 5))

    # HWID scan section
    lbl_scan_title = tk.Label(
        panel, text="DEVICE LOCK", font=("Arial", 9, "bold"),
        fg="#f5c2e7", bg="#1e1e2e"
    )
    lbl_scan_title.pack(anchor="w", padx=15, pady=(0, 5))

    scan_row = tk.Frame(panel, bg="#1e1e2e")
    scan_row.pack(fill="x", padx=15, pady=2)

    tk.Label(scan_row, text="Target Device ID:", font=("Arial", 10),
             fg="#cdd6f4", bg="#1e1e2e").pack(side="left")
    lbl_target_hwid = tk.Label(scan_row, text="None (Auto-Heuristic)",
                               font=("Arial", 9, "bold"), fg="#a6adc8", bg="#1e1e2e")
    lbl_target_hwid.pack(side="right")

    btn_scan_frame = tk.Frame(panel, bg="#1e1e2e")
    btn_scan_frame.pack(fill="x", padx=15, pady=5)

    btn_styles = {"font": ("Arial", 8, "bold"), "fg": "#cdd6f4", "bg": "#313244",
                  "activebackground": "#45475a", "activeforeground": "#cdd6f4", "bd": 0, "padx": 10, "pady": 5}

    btn_scan = tk.Button(btn_scan_frame, text="Scan / Lock Trackpad",
                         command=start_hwid_scan, **btn_styles)
    btn_scan.pack(side="left", expand=True, padx=2)

    btn_clear = tk.Button(btn_scan_frame, text="Clear Lock (Auto-Fallback)",
                          command=clear_hwid_lock, **btn_styles)
    btn_clear.pack(side="left", expand=True, padx=2)

    # Separator 3
    sep3 = tk.Frame(panel, height=1, bg="#313244")
    sep3.pack(fill="x", padx=15, pady=10)

    # Quick Rotation Buttons
    lbl_btn_title = tk.Label(
        panel, text="ROTATION ANGLES", font=("Arial", 9, "bold"),
        fg="#f5c2e7", bg="#1e1e2e"
    )
    lbl_btn_title.pack(anchor="w", padx=15, pady=(0, 5))

    btn_frame = tk.Frame(panel, bg="#1e1e2e")
    btn_frame.pack(pady=5)

    btn_styles = {
        "font": ("Arial", 9, "bold"),
        "fg": "#cdd6f4",
        "bg": "#313244",
        "activebackground": "#45475a",
        "activeforeground": "#cdd6f4",
        "bd": 0,
        "padx": 15,
        "pady": 6,
        "width": 6
    }

    btn_0 = tk.Button(btn_frame, text="0\u00b0", command=lambda: change_orientation(
        DMDO_DEFAULT), **btn_styles)
    btn_0.grid(row=0, column=1, padx=5, pady=3)

    btn_90 = tk.Button(btn_frame, text="90\u00b0",
                       command=lambda: change_orientation(DMDO_90), **btn_styles)
    btn_90.grid(row=1, column=0, padx=5, pady=3)

    btn_270 = tk.Button(btn_frame, text="270\u00b0",
                        command=lambda: change_orientation(DMDO_270), **btn_styles)
    btn_270.grid(row=1, column=2, padx=5, pady=3)

    btn_180 = tk.Button(btn_frame, text="180\u00b0",
                        command=lambda: change_orientation(DMDO_180), **btn_styles)
    btn_180.grid(row=2, column=1, padx=5, pady=3)

    _ORIENT_BTNS[:] = [
        (DMDO_DEFAULT, btn_0),
        (DMDO_90,      btn_90),
        (DMDO_180,     btn_180),
        (DMDO_270,     btn_270),
    ]

    # Hotkey Info banner
    info_banner = tk.Frame(root, bg="#11111b")
    info_banner.pack(fill="x", pady=10)
    lbl_info = tk.Label(
        info_banner, text="Hotkeys Active: Ctrl + Alt + Arrow Keys",
        font=("Arial", 9, "bold"), fg="#fab387", bg="#11111b"
    )
    lbl_info.pack()

    # Exit Button
    btn_exit = tk.Button(
        root, text="Exit & Restore Defaults", command=exit_application,
        font=("Arial", 9, "bold"), fg="#11111b", bg="#f38ba8",
        activebackground="#eba0b2", activeforeground="#11111b",
        bd=0, pady=5, padx=20
    )
    btn_exit.pack(pady=(10, 20))

    # Poll thread state
    root.after(100, poll_background_state)
    root.mainloop()


def main():
    load_config()
    thread = threading.Thread(target=win32_thread_proc, daemon=True)
    thread.start()
    create_gui()


if __name__ == '__main__':
    main()
