#!/usr/bin/env python3
"""Export an LTspice schematic to PNG through LTspice's own EMF writer.

LTspice has no documented image CLI, but Tools -> Write image to .emf file
(command id 32940) writes the whole schematic as vector EMF.  This tool drives
that command through WM_COMMAND, saves the EMF, and rasterises it with GDI+ at
any scale.

Usage:
  python ltspice_export.py drawing.asc drawing.png --scale 2
  python ltspice_export.py drawing.asc drawing.png --scale 2 --crop 40,40,2400,1900
  python ltspice_export.py drawing.asc drawing.png --no-grid --close

Requires: pywin32, Pillow, Windows, LTspice 24+.
"""

from __future__ import annotations

import argparse
import ctypes
import os
import subprocess
import sys
import tempfile
import time

import win32con
import win32gui
import win32process

LTSPICE = os.environ.get("LTSPICE_EXE", r"G:\Program Files\ADI\LTspice\LTspice.exe")

WM_COMMAND = win32con.WM_COMMAND
CMD_COPY_BITMAP = 32800
CMD_WRITE_EMF = 32940
CMD_SHOW_GRID = 32837
CMD_ZOOM_FIT = 32883
CMD_CLOSE = 57602
ID_VIEW_MENU = 4
ID_VIEW_GRID_ITEM = 5


def _enum_top(pid: int | None = None) -> list[tuple[int, str, str]]:
    out: list[tuple[int, str, str]] = []

    def cb(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return
        _, wpid = win32process.GetWindowThreadProcessId(hwnd)
        if pid is not None and wpid != pid:
            return
        out.append((hwnd, win32gui.GetWindowText(hwnd), win32gui.GetClassName(hwnd)))

    win32gui.EnumWindows(cb, None)
    return out


def find_schematic_window(asc: str) -> tuple[int, int] | None:
    base = os.path.basename(asc)
    for hwnd, title, cls in _enum_top():
        if base.lower() in title.lower() and cls.startswith("Afx:"):
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            return hwnd, pid
    return None


def wait_schematic_window(asc: str, timeout: float = 20.0) -> tuple[int, int]:
    end = time.time() + timeout
    while time.time() < end:
        found = find_schematic_window(asc)
        if found:
            return found
        time.sleep(0.25)
    raise TimeoutError(f"LTspice window for {asc!r} not found")


def wait_window_for_pid(pid: int, asc: str, timeout: float = 25.0) -> tuple[int, int]:
    base = os.path.basename(asc).lower()
    end = time.time() + timeout
    while time.time() < end:
        for hwnd, title, cls in _enum_top(pid):
            if base in title.lower() and cls.startswith("Afx:"):
                return hwnd, pid
        time.sleep(0.25)
    raise TimeoutError(f"LTspice window for {asc!r} (pid {pid}) not found")


def close_schematic(asc: str) -> None:
    """Close the target schematic and, if it owns the process, kill it so a
    rebuilt .asy is reloaded instead of served from LTspice's symbol cache."""
    found = find_schematic_window(asc)
    if not found:
        return
    hwnd, pid = found
    win32gui.PostMessage(hwnd, WM_COMMAND, CMD_CLOSE, 0)
    time.sleep(1.2)
    found = find_schematic_window(asc)
    if not found:
        return
    # One LTspice process per schematic window in LTspice 24; if it still
    # shows the target, it has no unsaved work we created.
    subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
    time.sleep(0.8)


def ensure_open(asc: str) -> tuple[int, int, subprocess.Popen | None]:
    found = find_schematic_window(asc)
    if found:
        return found[0], found[1], None
    proc = subprocess.Popen([LTSPICE, asc])
    hwnd, pid = wait_schematic_window(asc)
    time.sleep(1.0)
    return hwnd, pid, proc


def _view_menu(hwnd: int) -> int:
    menu = win32gui.GetMenu(hwnd)
    return win32gui.GetSubMenu(menu, ID_VIEW_MENU)


def grid_on(hwnd: int) -> bool:
    sub = _view_menu(hwnd)
    state = win32gui.GetMenuState(sub, ID_VIEW_GRID_ITEM, win32con.MF_BYPOSITION)
    return bool(state & win32con.MF_CHECKED)


def set_grid(hwnd: int, on: bool) -> bool:
    was = grid_on(hwnd)
    if was != on:
        win32gui.PostMessage(hwnd, WM_COMMAND, CMD_SHOW_GRID, 0)
        time.sleep(0.35)
    return was


def _child_by_id(parent: int, ctrl_id: int, cls: str | None = None) -> int:
    found = []

    def cb(h, _):
        if win32gui.GetDlgCtrlID(h) != ctrl_id:
            return
        if cls and win32gui.GetClassName(h) != cls:
            return
        found.append(h)

    win32gui.EnumChildWindows(parent, cb, None)
    return found[0] if found else 0


def _wait_dialog(pid: int, timeout: float = 10.0) -> int:
    end = time.time() + timeout
    while time.time() < end:
        for hwnd, title, cls in _enum_top(pid):
            if cls == "#32770":
                return hwnd
        time.sleep(0.2)
    raise TimeoutError("LTspice image save dialog did not appear")


def write_emf(hwnd: int, pid: int, emf_path: str, hide_dialog: bool = False) -> None:
    emf_path = os.path.abspath(emf_path)
    os.makedirs(os.path.dirname(emf_path), exist_ok=True)
    if os.path.exists(emf_path):
        os.remove(emf_path)
    win32gui.PostMessage(hwnd, WM_COMMAND, CMD_WRITE_EMF, 0)
    dlg = _wait_dialog(pid)
    if hide_dialog:
        win32gui.ShowWindow(dlg, win32con.SW_HIDE)
    time.sleep(0.4)
    edit = _child_by_id(dlg, 1001, "Edit")
    if not edit:
        edits = []

        def collect(h, _):
            if win32gui.GetClassName(h) == "Edit":
                edits.append(h)

        win32gui.EnumChildWindows(dlg, collect, None)
        if not edits:
            raise RuntimeError("filename edit box not found in save dialog")
        edit = edits[0]
    save = _child_by_id(dlg, 1, "Button")
    if not save:
        raise RuntimeError("Save button not found in save dialog")
    win32gui.SendMessage(edit, win32con.WM_SETTEXT, 0, emf_path)
    time.sleep(0.3)
    win32gui.SendMessage(save, win32con.BM_CLICK, 0, 0)
    end = time.time() + 15
    while time.time() < end:
        if os.path.exists(emf_path) and os.path.getsize(emf_path) > 1024:
            time.sleep(0.4)
            return
        time.sleep(0.2)
    raise TimeoutError(f"EMF was not written: {emf_path}")


def _ps_quote(path: str) -> str:
    return path.replace("'", "''")


def emf_to_png(emf_path: str, png_path: str, scale: float) -> None:
    emf_path = os.path.abspath(emf_path)
    png_path = os.path.abspath(png_path)
    os.makedirs(os.path.dirname(png_path), exist_ok=True)
    script = f"""$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$emf = New-Object System.Drawing.Imaging.Metafile('{_ps_quote(emf_path)}')
$scale = {scale}
$w = [int]($emf.Width * $scale)
$h = [int]($emf.Height * $scale)
$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::White)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$g.DrawImage($emf, 0, 0, $w, $h)
$bmp.Save('{_ps_quote(png_path)}', [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose(); $emf.Dispose()
"""
    fd, ps1 = tempfile.mkstemp(suffix=".ps1", dir=os.path.dirname(png_path))
    os.close(fd)
    try:
        with open(ps1, "w", encoding="utf-8-sig") as f:
            f.write(script)
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1],
            check=True,
            capture_output=True,
            text=True,
        )
    finally:
        try:
            os.remove(ps1)
        except OSError:
            pass


def crop_png(png_path: str, box: tuple[int, int, int, int]) -> tuple[int, int]:
    from PIL import Image

    im = Image.open(png_path)
    x0, y0, x1, y1 = box
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(im.width, x1)
    y1 = min(im.height, y1)
    im.crop((x0, y0, x1, y1)).save(png_path)
    return x1 - x0, y1 - y0


def set_client_size(hwnd: int, width: int, height: int) -> tuple[int, int, int, int]:
    rect = win32gui.GetWindowRect(hwnd)
    crect = win32gui.GetClientRect(hwnd)
    bw = (rect[2] - rect[0]) - (crect[2] - crect[0])
    bh = (rect[3] - rect[1]) - (crect[3] - crect[1])
    win32gui.MoveWindow(hwnd, rect[0], rect[1], width + bw, height + bh, True)
    time.sleep(0.5)
    return rect


def export(
    asc: str,
    png: str,
    scale: float = 2.0,
    window_size: tuple[int, int] | None = None,
    crop: tuple[int, int, int, int] | None = None,
    no_grid: bool = True,
    keep_emf: bool = False,
    close: bool = False,
    reload: bool = False,
    headless: bool = False,
    quiet: bool = False,
) -> str:
    asc = os.path.abspath(asc)
    png = os.path.abspath(png)
    proc = None
    if headless:
        # Never touch a window the user may have open; a fresh process reads
        # the current .asy and is killed after the export.
        proc = subprocess.Popen([LTSPICE, asc])
        hwnd, pid = wait_window_for_pid(proc.pid, asc)
        win32gui.ShowWindow(hwnd, win32con.SW_SHOWNOACTIVATE)
        win32gui.SetWindowPos(hwnd, 0, -5000, -5000, 0, 0,
                              win32con.SWP_NOSIZE | win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE)
        time.sleep(0.6)
    else:
        if reload:
            close_schematic(asc)
        hwnd, pid, proc = ensure_open(asc)
    grid_was = True
    orig_rect = None
    if window_size:
        orig_rect = set_client_size(hwnd, *window_size)
    emf = os.path.splitext(png)[0] + ".emf"
    try:
        if no_grid:
            grid_was = set_grid(hwnd, False)
        # The EMF writer captures the visible schematic view, so frame the
        # whole drawing first.
        win32gui.PostMessage(hwnd, WM_COMMAND, CMD_ZOOM_FIT, 0)
        time.sleep(0.8)
        write_emf(hwnd, pid, emf, hide_dialog=headless)
        emf_to_png(emf, png, scale)
        if crop:
            crop_png(png, crop)
        if close:
            win32gui.PostMessage(hwnd, WM_COMMAND, CMD_CLOSE, 0)
        if not quiet:
            from PIL import Image

            im = Image.open(png)
            print(f"{png}  {im.width}x{im.height}  scale={scale}")
        return png
    finally:
        if no_grid:
            try:
                set_grid(hwnd, grid_was)
            except Exception:
                pass
        if not keep_emf:
            try:
                os.remove(emf)
            except OSError:
                pass
        if headless and proc is not None:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/F"], capture_output=True)
            time.sleep(0.6)
        elif orig_rect:
            try:
                win32gui.MoveWindow(hwnd, *orig_rect, True)
            except Exception:
                pass


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("asc", help="LTspice .asc schematic")
    ap.add_argument("png", nargs="?", help="output PNG (default: <asc>.png)")
    ap.add_argument("--scale", type=float, default=2.0, help="raster scale (default 2)")
    ap.add_argument("--crop", help="crop in output pixels: x0,y0,x1,y1")
    ap.add_argument("--window-size", help="resize the LTspice client area: WxH")
    ap.add_argument("--keep-emf", action="store_true")
    ap.add_argument("--keep-grid", action="store_true", help="do not switch the grid off")
    ap.add_argument("--close", action="store_true", help="close the schematic after export")
    ap.add_argument("--reload", action="store_true", help="reopen the schematic so rebuilt symbols are reloaded")
    ap.add_argument("--headless", action="store_true", help="run a dedicated off-screen LTspice and kill it after export (default)")
    ap.add_argument("--show", action="store_true", help="keep the LTspice window visible and running")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    png = args.png or os.path.splitext(args.asc)[0] + ".png"
    crop = None
    window_size = None
    if args.window_size:
        w, h = args.window_size.lower().split("x")
        window_size = (int(w), int(h))
    if args.crop:
        crop = tuple(int(v) for v in args.crop.split(","))
        if len(crop) != 4:
            ap.error("--crop needs x0,y0,x1,y1")
    export(
        args.asc,
        png,
        scale=args.scale,
        window_size=window_size,
        crop=crop,
        no_grid=not args.keep_grid,
        keep_emf=args.keep_emf,
        close=args.close,
        reload=args.reload,
        headless=(not args.show),
        quiet=args.quiet,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
