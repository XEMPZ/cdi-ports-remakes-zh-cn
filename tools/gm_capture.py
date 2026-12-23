"""Win32 window capture + keyboard driver for testing GameMaker remakes (FOER/WOGR/ZAR)."""
from __future__ import annotations
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32

PW_RENDERFULLCONTENT = 2
SW_RESTORE = 9
WM_CLOSE = 0x0010
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
KEYEVENTF_KEYUP = 0x0002

VK_MAP = {
    "UP": 0x26, "DOWN": 0x28, "LEFT": 0x25, "RIGHT": 0x27,
    "RETURN": 0x0D, "ENTER": 0x0D, "SPACE": 0x20, "ESC": 0x1B, "ESCAPE": 0x1B,
    "TAB": 0x09, "BACK": 0x08, "SHIFT": 0x10,
    "Z": ord("Z"), "X": ord("X"), "C": ord("C"), "V": ord("V"),
    "A": ord("A"), "S": ord("S"), "D": ord("D"), "W": ord("W"),
    "E": ord("E"), "Q": ord("Q"), "F": ord("F"), "M": ord("M"),
    "1": ord("1"), "2": ord("2"), "3": ord("3"), "4": ord("4"),
    "NUM0": 0x60, "NUM5": 0x65, "NUM7": 0x67, "NUM8": 0x68, "NUM9": 0x69, "NUMDIV": 0x6F,
    "F4": 0x73, "F11": 0x7A, "ALT": 0x12,
}


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


def find_hwnd(pid: int, timeout: float = 20.0) -> int:
    deadline = time.time() + timeout
    WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    found: list[int] = []

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        wpid = wt.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wpid))
        if wpid.value == pid:
            r = wt.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            if (r.right - r.left) >= 120 and (r.bottom - r.top) >= 100:
                found.append(hwnd)
        return True

    proc = WNDENUMPROC(cb)
    while time.time() < deadline:
        found.clear()
        user32.EnumWindows(proc, 0)
        if found:
            return found[0]
        time.sleep(0.25)
    return 0


def client_rect_screen(hwnd: int) -> tuple[int, int, int, int]:
    cr = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(cr))
    pt = wt.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    return pt.x, pt.y, cr.right - cr.left, cr.bottom - cr.top


def capture_window(hwnd: int, out_path: Path) -> tuple[int, int, float]:
    # Try PrintWindow on full window, then crop client area; fallback to screen BitBlt
    wr = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(wr))
    ww, wh = max(1, wr.right - wr.left), max(1, wr.bottom - wr.top)
    cx, cy, cw, ch = client_rect_screen(hwnd)
    if cw < 1 or ch < 1:
        cw, ch = ww, wh
        cx, cy = wr.left, wr.top

    def grab_print() -> Image.Image:
        hdc_w = user32.GetWindowDC(hwnd)
        hdc_m = gdi32.CreateCompatibleDC(hdc_w)
        bmp = gdi32.CreateCompatibleBitmap(hdc_w, ww, wh)
        old = gdi32.SelectObject(hdc_m, bmp)
        user32.PrintWindow(hwnd, hdc_m, PW_RENDERFULLCONTENT)
        bi = BITMAPINFO()
        bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bi.bmiHeader.biWidth = ww
        bi.bmiHeader.biHeight = -wh
        bi.bmiHeader.biPlanes = 1
        bi.bmiHeader.biBitCount = 32
        buf = ctypes.create_string_buffer(ww * wh * 4)
        gdi32.GetDIBits(hdc_m, bmp, 0, wh, buf, ctypes.byref(bi), 0)
        gdi32.SelectObject(hdc_m, old)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(hdc_m)
        user32.ReleaseDC(hwnd, hdc_w)
        im = Image.frombuffer("RGBA", (ww, wh), buf.raw, "raw", "BGRA", 0, 1).convert("RGB")
        ox, oy = max(0, cx - wr.left), max(0, cy - wr.top)
        return im.crop((ox, oy, min(ww, ox + cw), min(wh, oy + ch)))

    def grab_screen() -> Image.Image:
        hdc_s = user32.GetDC(0)
        hdc_m = gdi32.CreateCompatibleDC(hdc_s)
        bmp = gdi32.CreateCompatibleBitmap(hdc_s, cw, ch)
        old = gdi32.SelectObject(hdc_m, bmp)
        gdi32.BitBlt(hdc_m, 0, 0, cw, ch, hdc_s, cx, cy, 0x00CC0020)
        bi = BITMAPINFO()
        bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bi.bmiHeader.biWidth = cw
        bi.bmiHeader.biHeight = -ch
        bi.bmiHeader.biPlanes = 1
        bi.bmiHeader.biBitCount = 32
        buf = ctypes.create_string_buffer(cw * ch * 4)
        gdi32.GetDIBits(hdc_m, bmp, 0, ch, buf, ctypes.byref(bi), 0)
        gdi32.SelectObject(hdc_m, old)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(hdc_m)
        user32.ReleaseDC(0, hdc_s)
        return Image.frombuffer("RGBA", (cw, ch), buf.raw, "raw", "BGRA", 0, 1).convert("RGB")

    im = grab_print()
    ext = im.getextrema()
    if all(hi == 0 for _, hi in ext):
        im = grab_screen()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)
    # compute mean luminance
    px = im.resize((64, 48)).convert("L").getdata()
    mean = sum(px) / len(px)
    return im.size[0], im.size[1], mean


def focus_hwnd(hwnd: int) -> None:
    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.1)


def send_key(hwnd: int, name: str, hold: float = 0.15) -> None:
    if name.upper() == "ALTENTER":
        focus_hwnd(hwnd)
        user32.keybd_event(0x12, 0, 0, 0)
        user32.keybd_event(0x0D, 0, 0, 0)
        time.sleep(0.08)
        user32.keybd_event(0x0D, 0, KEYEVENTF_KEYUP, 0)
        user32.keybd_event(0x12, 0, KEYEVENTF_KEYUP, 0)
        return
    vk = VK_MAP[name.upper()]
    scan = user32.MapVirtualKeyW(vk, 0)
    focus_hwnd(hwnd)
    # Send both PostMessage and keybd_event? Only keybd_event when focused avoids double taps.
    if user32.GetForegroundWindow() == hwnd:
        user32.keybd_event(vk, scan, 0, 0)
        time.sleep(hold)
        user32.keybd_event(vk, scan, KEYEVENTF_KEYUP, 0)
    else:
        lparam_down = 1 | (scan << 16)
        lparam_up = lparam_down | (0xC0000000)
        user32.PostMessageW(hwnd, WM_KEYDOWN, vk, lparam_down)
        time.sleep(hold)
        user32.PostMessageW(hwnd, WM_KEYUP, vk, lparam_up)


def get_title(hwnd: int) -> str:
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def main() -> int:
    # Usage: gm_capture.py <exe> <outdir> <actions...>
    # Actions: w:<sec>  s:<name>  k:<key>:<hold>  r:<name>:<sec> (close)
    exe = Path(sys.argv[1])
    outdir = Path(sys.argv[2])
    actions = sys.argv[3:]
    outdir.mkdir(parents=True, exist_ok=True)
    # Set DPI awareness so window rects match physical pixels
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
    proc = subprocess.Popen([str(exe)], cwd=str(exe.parent))
    try:
        hwnd = find_hwnd(proc.pid, 20.0)
        if not hwnd:
            print(f"ERROR: no window for pid {proc.pid}", flush=True)
            return 2
        cx, cy, cw, ch = client_rect_screen(hwnd)
        print(f"WINDOW hwnd={hwnd:#x} title={get_title(hwnd)!r} client={cw}x{ch} pos=({cx},{cy})", flush=True)
        for act in actions:
            parts = act.split(":")
            op = parts[0]
            if op == "w":
                time.sleep(float(parts[1]))
            elif op == "k":
                key = parts[1]
                hold = float(parts[2]) if len(parts) > 2 else 0.15
                send_key(hwnd, key, hold)
                print(f"KEY {key} ({hold}s)", flush=True)
            elif op == "click":
                rx, ry = int(parts[1]), int(parts[2])
                focus_hwnd(hwnd)
                cx, cy, cw, ch = client_rect_screen(hwnd)
                sx, sy = cx + rx, cy + ry
                user32.SetCursorPos(sx, sy)
                time.sleep(0.15)
                user32.mouse_event(0x0002, 0, 0, 0, 0)
                time.sleep(0.12)
                user32.mouse_event(0x0004, 0, 0, 0, 0)
                print(f"CLICK client=({rx},{ry}) screen=({sx},{sy})", flush=True)
            elif op == "move":
                rx, ry = int(parts[1]), int(parts[2])
                focus_hwnd(hwnd)
                cx, cy, cw, ch = client_rect_screen(hwnd)
                user32.SetCursorPos(cx + rx, cy + ry)
                time.sleep(0.15)
                print(f"MOVE client=({rx},{ry})", flush=True)
            elif op == "s":
                name = parts[1]
                if proc.poll() is not None:
                    print(f"ERROR: process exited rc={proc.returncode} before shot {name}", flush=True)
                    return 3
                p = outdir / f"{name}.png"
                w, h, mean = capture_window(hwnd, p)
                print(f"SHOT {name}.png {w}x{h} mean={mean:.1f}", flush=True)
            elif op == "info":
                cx, cy, cw, ch = client_rect_screen(hwnd)
                print(f"INFO title={get_title(hwnd)!r} client={cw}x{ch} alive={proc.poll() is None}", flush=True)
        rc_alive = proc.poll() is None
        print(f"ALIVE_AT_END={rc_alive}", flush=True)
    finally:
        if proc.poll() is None:
            try:
                hwnd2 = find_hwnd(proc.pid, 0.5)
                if hwnd2:
                    user32.PostMessageW(hwnd2, WM_CLOSE, 0, 0)
                    proc.wait(timeout=3)
            except Exception:
                pass
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except Exception:
                proc.kill()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
