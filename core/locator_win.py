"""Optional Windows desktop icon coordinate locator via SysListView32.

On non-Windows platforms or when the file is not on the Windows Desktop,
all helpers safely return None so the UI falls back to cursor/drop position.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional, Tuple


def is_on_user_desktop(file_path: Path) -> bool:
    """Return True if the file directly resides in the current user's Desktop."""
    try:
        desktop = Path.home() / "Desktop"
        return file_path.resolve().parent == desktop.resolve()
    except OSError:
        return False


def get_windows_desktop_icon_pos(file_path: Path) -> Optional[Tuple[int, int]]:
    """Best-effort lookup of a desktop icon's screen (x, y) on Windows.

    Uses Win32 SysListView32 LVM_GETITEMCOUNT / LVM_GETITEMTEXTW / LVM_GETITEMPOSITION.
    Returns logical/physical screen coordinates if found, otherwise None.
    """
    if sys.platform != "win32" or not is_on_user_desktop(file_path):
        return None

    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        # Locate desktop SysListView32 handle
        progman = user32.FindWindowW("Progman", None)
        defview = user32.FindWindowExW(progman, 0, "SHELLDLL_DefView", None)
        if not defview:
            worker = 0
            while True:
                worker = user32.FindWindowExW(0, worker, "WorkerW", None)
                if not worker:
                    break
                defview = user32.FindWindowExW(worker, 0, "SHELLDLL_DefView", None)
                if defview:
                    break

        if not defview:
            return None

        listview = user32.FindWindowExW(defview, 0, "SysListView32", "FolderView")
        if not listview:
            return None

        LVM_FIRST = 0x1000
        LVM_GETITEMCOUNT = LVM_FIRST + 4
        LVM_GETITEMPOSITION = LVM_FIRST + 16
        LVM_GETITEMTEXTW = LVM_FIRST + 115

        count = user32.SendMessageW(listview, LVM_GETITEMCOUNT, 0, 0)
        if count <= 0:
            return None

        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(listview, ctypes.byref(pid))

        PROCESS_VM_OPERATION = 0x0008
        PROCESS_VM_READ = 0x0010
        PROCESS_VM_WRITE = 0x0020
        MEM_COMMIT = 0x1000
        MEM_RELEASE = 0x8000
        PAGE_READWRITE = 0x04

        h_proc = kernel32.OpenProcess(
            PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE,
            False,
            pid.value,
        )
        if not h_proc:
            return None

        class LVITEMW(ctypes.Structure):
            _fields_ = [
                ("mask", wintypes.UINT),
                ("iItem", ctypes.c_int),
                ("iSubItem", ctypes.c_int),
                ("state", wintypes.UINT),
                ("stateMask", wintypes.UINT),
                ("pszText", ctypes.c_void_p),
                ("cchTextMax", ctypes.c_int),
                ("iImage", ctypes.c_int),
                ("lParam", ctypes.c_void_p),
            ]

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        target_names = {file_path.name.lower(), file_path.stem.lower()}
        remote_buf = kernel32.VirtualAllocEx(h_proc, 0, 4096, MEM_COMMIT, PAGE_READWRITE)
        if not remote_buf:
            kernel32.CloseHandle(h_proc)
            return None

        try:
            text_offset = 256
            point_offset = 1024
            buf_size = 260
            read_bytes = ctypes.c_size_t()

            for i in range(count):
                item = LVITEMW()
                item.iSubItem = 0
                item.pszText = remote_buf + text_offset
                item.cchTextMax = buf_size

                kernel32.WriteProcessMemory(
                    h_proc, remote_buf, ctypes.byref(item), ctypes.sizeof(item), None
                )
                user32.SendMessageW(listview, LVM_GETITEMTEXTW, i, remote_buf)

                local_text = ctypes.create_unicode_buffer(buf_size)
                kernel32.ReadProcessMemory(
                    h_proc,
                    remote_buf + text_offset,
                    local_text,
                    buf_size * 2,
                    ctypes.byref(read_bytes),
                )
                label = local_text.value.strip().lower()
                if label in target_names:
                    user32.SendMessageW(
                        listview, LVM_GETITEMPOSITION, i, remote_buf + point_offset
                    )
                    pt = POINT()
                    kernel32.ReadProcessMemory(
                        h_proc,
                        remote_buf + point_offset,
                        ctypes.byref(pt),
                        ctypes.sizeof(pt),
                        ctypes.byref(read_bytes),
                    )
                    return int(pt.x), int(pt.y)
        finally:
            kernel32.VirtualFreeEx(h_proc, remote_buf, 0, MEM_RELEASE)
            kernel32.CloseHandle(h_proc)

    except Exception:  # noqa: BLE001
        return None

    return None
