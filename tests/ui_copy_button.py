# -*- coding: utf-8 -*-
"""消息悬停复制键自检：默认隐藏、悬停显形、点击复制原文、移开收起。

不联网、不调模型。用法：python tests/ui_copy_button.py [输出目录]
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "windows")

from PySide6.QtCore import QEvent, QPoint, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.ui.theme import QSS  # noqa: E402
from app.ui.window import MainWindow, MessageRow  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="ffs_copy_"))
OUT.mkdir(parents=True, exist_ok=True)

OK = 0
FAIL = 0

USER_TEXT = "帮我看看今年事业"
ANSWER = """## 一、命局骨架

- 辛金日主生于巳月，官星当令，属「身弱官旺」的格局。
- 日支酉金为自身根气，走金土运时力量能接上。
"""


def check(cond: bool, label: str, extra: str = "") -> None:
    global OK, FAIL
    if cond:
        OK += 1
        print(f"  [ok] {label}")
    else:
        FAIL += 1
        print(f"  [FAIL] {label}" + (f"  <- {extra}" if extra else ""))


def pump(app: QApplication, n: int = 20) -> None:
    for _ in range(n):
        app.processEvents()
        time.sleep(0.01)


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyleSheet(QSS)
    win = MainWindow(
        "http://127.0.0.1:1",
        {"model": "deepseek-v4-flash", "api_key_ready": True, "profile_ready": True},
    )
    win.resize(1120, 780)
    win.show()
    pump(app)

    win.area.clear()
    win.area.add_user(USER_TEXT)
    win.area.add_assistant(ANSWER)
    pump(app, 30)

    rows = win.area.findChildren(MessageRow)
    check(len(rows) == 2, "用户消息与系统回答各有一个复制键外壳", str(len(rows)))
    user_row, ai_row = rows[0], rows[1]

    check(not user_row.button.isVisible(), "默认状态下用户消息复制键隐藏")
    check(not ai_row.button.isVisible(), "默认状态下系统回答复制键隐藏")

    # 悬停：鼠标进入正文（事件过滤器收到 Enter 就显形）
    def hover_enter(row: MessageRow) -> None:
        # 直接走过滤器逻辑，不用 sendEvent 投递合成 Enter（PySide6 在 Windows 上会崩）
        row.eventFilter(row.content, QEvent(QEvent.Enter))

    hover_enter(user_row)
    pump(app, 3)
    check(user_row.button.isVisible(), "鼠标悬停用户消息时复制键显现")
    check(not ai_row.button.isVisible(), "未悬停的回答复制键仍隐藏")

    # 点击复制
    user_row.button.click()
    pump(app, 3)
    clip = QGuiApplication.clipboard().text()
    check(clip == USER_TEXT, "点击后用户原文进入剪贴板", repr(clip))
    check(user_row.button.toolTip() == "已复制", "复制后提示变为已复制", user_row.button.toolTip())
    pump(app, 160)
    check(user_row.button.toolTip() == "复制", "片刻后提示恢复为复制", user_row.button.toolTip())

    # 悬停到回答的 viewport 上
    viewport = ai_row.content.viewport()
    ai_row.eventFilter(viewport, QEvent(QEvent.Enter))
    pump(app, 3)
    check(ai_row.button.isVisible(), "鼠标悬停系统回答时复制键显现")
    ai_row.button.click()
    pump(app, 3)
    clip = QGuiApplication.clipboard().text()
    check(clip == ANSWER, "点击后回答 Markdown 原文进入剪贴板", repr(clip[:30]))

    # 从正文移到按钮上（同一行内）不应闪掉：光标仍在按钮槽内
    btn_center = ai_row.button.mapToGlobal(ai_row.button.rect().center())
    ai_row._recheck(btn_center)
    check(ai_row.button.isVisible(), "光标移到按钮上时复制键保持显示")
    # 离开正文会启动延迟复核；光标已移出整行时收起
    ai_row.eventFilter(viewport, QEvent(QEvent.Leave))
    check(ai_row._leave_timer.isActive(), "鼠标离开后启动延迟复核")
    ai_row._recheck(QPoint(-9999, -9999))
    check(not ai_row.button.isVisible(), "光标移出消息后复制键收起")

    # 流式回答：复制的是当前已生成内容
    win.area.start_assistant()
    stream = win.area._stream_widget
    stream.set_markdown("流式回答内容")
    pump(app, 5)
    stream_row = win.area._stream_row
    check(stream_row is not None and not stream_row.button.isVisible(), "流式回答初始复制键隐藏")
    hover_enter(stream_row)
    pump(app, 3)
    stream_row.button.click()
    pump(app, 3)
    check(QGuiApplication.clipboard().text() == "流式回答内容", "流式回答复制当前内容")
    win.area.drop_empty_stream()
    pump(app, 5)
    check(len(win.area.findChildren(MessageRow)) == 2, "丢弃空流后外壳一并移除")

    # 出图：让第一条用户消息与回答的复制键同时显形，便于目检样式
    win.area.clear()
    win.area.add_user(USER_TEXT)
    win.area.add_assistant(ANSWER)
    pump(app, 30)
    rows = win.area.findChildren(MessageRow)
    for row in rows:
        row._set_hovering(True)
    pump(app, 10)
    shot = OUT / "copy_hover.png"
    win.grab().save(str(shot))
    print("saved", shot)
    print()
    print(f"通过 {OK} 项，失败 {FAIL} 项")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
