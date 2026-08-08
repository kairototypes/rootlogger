"""
_thread_inherit.py – threading.Thread への自動スコープ継承パッチ

begin_root() が呼ばれた際にインストールされ、その後に生成される
threading.Thread が親スレッドの rootlogger スコープ状態（深度・
tree_vertical・ログレベルなど）を自動継承するようにする。

ユーザー側コードの変更は一切不要。
"""

from __future__ import annotations

import threading
from contextvars import copy_context
from typing import Optional

from . import _state

# ---------------------------------------------------------------------------
# モジュールレベル状態
# ---------------------------------------------------------------------------

_original_start: Optional[type] = None  # 元の threading.Thread.start
_installed: bool = False                 # パッチがインストール済みかどうか
_enabled: bool = True                    # 自動継承の有効/無効フラグ


# ---------------------------------------------------------------------------
# パッチ本体
# ---------------------------------------------------------------------------

def _patched_start(self: threading.Thread) -> None:
    """
    子スレッド start() 時に親の RuntimeState を継承させるパッチ。

    以下の場合は no-op として元の start() に委譲する:
      - 自動継承が無効 (_enabled=False)
      - rootlogger が初期化されていない (ContextVar に値がない)
      - 親スレッドのスタックが空 (begin_root() 前)
    """
    if not _enabled:
        _original_start(self)  # type: ignore[misc]
        return

    # 親スレッドの RuntimeState を取得（未初期化なら no-op）
    try:
        parent = _state._runtime_state_var.get()
    except LookupError:
        _original_start(self)  # type: ignore[misc]
        return

    # スタックが空なら継承すべき深度はない
    if not parent.time_start_stack:
        _original_start(self)  # type: ignore[misc]
        return

    # 子スレッド用の独立した RuntimeState を生成
    child_state = _state._create_child_runtime_state(parent)

    # 呼び出し元コンテキストをコピーし、子状態を上書き設定
    ctx = copy_context()
    ctx.run(_state._runtime_state_var.set, child_state)

    # self.run を ctx.run でラップ（元の run を保持）
    original_run = self.run
    self.run = lambda: ctx.run(original_run)  # type: ignore[method-assign]

    _original_start(self)  # type: ignore[misc]


# ---------------------------------------------------------------------------
# インストール / アンインストール
# ---------------------------------------------------------------------------

def _install() -> None:
    """
    threading.Thread.start を _patched_start に差し替える（冪等）。
    """
    global _original_start, _installed
    if _installed:
        return
    _original_start = threading.Thread.start
    threading.Thread.start = _patched_start  # type: ignore[method-assign]
    _installed = True


def _uninstall() -> None:
    """
    threading.Thread.start を元に戻す（テストや teardown 用）。
    """
    global _installed
    if not _installed or _original_start is None:
        return
    threading.Thread.start = _original_start  # type: ignore[method-assign]
    _installed = False


def _set_enabled(value: bool) -> None:
    """
    自動継承の有効/無効を切り替える。

    configure(thread_inherit=False) から呼ばれる。
    """
    global _enabled
    _enabled = value
