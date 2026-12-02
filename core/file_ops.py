"""Safe file deletion (Recycle Bin only), flavor comments, and icon helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

try:
    from send2trash import send2trash
except ImportError:  # pragma: no cover - handled gracefully if not yet installed
    send2trash = None  # type: ignore[assignment]


@dataclass(frozen=True)
class FileTaste:
    bites: int
    comment: str


_EXT_FLAVORS = {
    ".txt": "嘎嘣脆，像小饼干！",
    ".md": "带点书卷味，挺香！",
    ".pdf": "厚实耐嚼，吃饱啦！",
    ".doc": "报告味儿的，消化完毕！",
    ".docx": "文档啃干净咯！",
    ".xls": "全是格子，嚼起来咔嚓咔嚓！",
    ".xlsx": "表格大餐，真顶饱！",
    ".ppt": "幻灯片脆片，好吃！",
    ".pptx": "PPT 已经进肚子啦！",
    ".zip": "压缩包好硬，差点崩牙！",
    ".rar": "打包得真紧，还是被我啃开了！",
    ".7z": "超浓缩口粮，嗝～",
    ".png": "彩色的，甜甜的！",
    ".jpg": "像素很脆，再来一张！",
    ".jpeg": "照片味的小零食！",
    ".gif": "会动的零食，追着咬完啦！",
    ".mp4": "超大块肉骨头，撑到打嗝！",
    ".mov": "高热量视频大餐，满足！",
    ".mp3": "吃完耳朵里都在唱歌～",
    ".exe": "铁疙瘩有点硌牙，勉强咽下！",
    ".log": "流水账味道，清清爽爽！",
    ".tmp": "零卡路里小零食！",
}


def analyze_file_taste(path: Path) -> FileTaste:
    """Calculate how many bites a file takes and a fun taste comment."""
    ext = path.suffix.lower()
    comment = _EXT_FLAVORS.get(ext, "咔嚓咔嚓，味道不错！")

    if path.is_dir():
        return FileTaste(bites=5, comment="一整箱打包带走，嗝～")

    try:
        size_bytes = path.stat().st_size
    except OSError:
        size_bytes = 0

    mb = size_bytes / (1024 * 1024)
    if mb < 0.5:
        bites = 3
    elif mb < 20:
        bites = 4
    else:
        bites = 5
        if ext not in _EXT_FLAVORS:
            comment = f"好大一块（{mb:.1f} MB），撑到打嗝！"

    return FileTaste(bites=bites, comment=comment)


def move_to_recycle_bin(path: Path) -> Tuple[bool, str]:
    """Safely move a file or folder to the OS Recycle Bin / Trash.

    Never permanently deletes files.
    """
    if not path.exists():
        return False, "文件已经不存在了"

    if send2trash is None:
        return False, "缺少 send2trash 依赖，请运行 pip install -r requirements.txt"

    try:
        send2trash(str(path))
        return True, "已安全移入回收站"
    except Exception as exc:  # noqa: BLE001
        return False, f"移入回收站失败: {exc}"
