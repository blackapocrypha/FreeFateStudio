# -*- coding: utf-8 -*-
"""错误落盘：打包成窗口程序后没有控制台，异常必须写文件才看得到。

日志位置：数据目录下的 error.log（打包后是
%LOCALAPPDATA%\\FreeFateStudio\\error.log）。超过 2 MB 时自动轮转为 error.log.1，
避免长期使用后单个文件无限增长。
"""

from __future__ import annotations

import sys
import threading
import traceback
from datetime import datetime

from .config import data_dir

_MAX_LOG_BYTES = 2 * 1024 * 1024


def log_path():
    return data_dir() / "error.log"


def _rotate_if_needed() -> None:
    try:
        p = log_path()
        if not p.exists() or p.stat().st_size <= _MAX_LOG_BYTES:
            return
        backup = p.with_name(p.name + ".1")
        try:
            if backup.exists():
                backup.unlink()
            p.replace(backup)
        except OSError:
            pass
    except OSError:
        pass


def write_log(tag: str, text: str) -> None:
    try:
        _rotate_if_needed()
        with open(log_path(), "a", encoding="utf-8") as f:
            f.write(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} {tag} =====\n")
            f.write(text.rstrip() + "\n")
    except OSError:
        pass


def log_exception(tag: str, exc: BaseException) -> None:
    """把异常完整堆栈写进日志（界面侧使用）。"""
    write_log(
        tag,
        "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)),
    )


def install_global_hooks() -> None:
    """把未捕获异常与线程异常统一写进 error.log。"""

    def _hook(exc_type, exc, tb) -> None:
        write_log("未捕获异常", "".join(traceback.format_exception(exc_type, exc, tb)))

    def _thread_hook(args) -> None:
        write_log(
            f"线程异常 {getattr(args.thread, 'name', '?')}",
            "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)),
        )

    sys.excepthook = _hook
    threading.excepthook = _thread_hook
