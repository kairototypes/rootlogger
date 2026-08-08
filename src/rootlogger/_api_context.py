"""
_api_context.py – コンテキストマネージャ / デコレータ / イテレータ拡張 API

このモジュールが提供するもの:
    scope(...)   : begin_scope / end_scope を管理するコンテキストマネージャ兼デコレータ
  root(...)    : begin_root  / end_root  を管理するコンテキストマネージャ
  progress(..) : progress_start/update/end を自動管理するイテレータラッパー
  table(..)    : dict を整列 key-value 形式で一括表示
  configure(..) : ツリー描画記号をカスタマイズ
"""

import asyncio
import inspect
from contextvars import Context, copy_context
from functools import wraps
from typing import Any, Iterable, Iterator, Optional, TypeVar

from . import _helpers, _state, _thread_inherit
from ._api_structure import (
    begin_root,
    begin_scope,
    end_root,
    end_scope,
    progress_end,
    progress_start,
    progress_update,
    val,
)
from ._state import LogLevel

T = TypeVar("T")


# ---------------------------------------------------------------------------
# scope – コンテキストマネージャ + デコレータ (A1, A3)
# ---------------------------------------------------------------------------

class _ScopeContext:
    """
    begin_scope / end_scope を管理するコンテキストマネージャ。
    __call__ も実装しているので @rl.scope() 形式のデコレータとしても使える。
    """

    __slots__ = ("_caller_frame", "_with_line", "_show_args", "_show_args_level", "_name")

    def __init__(
        self,
        caller_frame,
        *,
        name: Optional[str],
        with_line: bool,
        show_args: Optional[bool],
        show_args_level: Optional[LogLevel],
    ) -> None:
        self._caller_frame = caller_frame
        self._name = name
        self._with_line = with_line
        self._show_args = show_args
        self._show_args_level = show_args_level

    def _begin(self, frame=None) -> None:
        f = frame or self._caller_frame
        # コンテキストマネージャ版は常に呼び出し元から自動推論する
        if f is not None:
            actual_funcname = f.f_code.co_name + "()"
            self_obj = f.f_locals.get("self")
            actual_classname = self_obj.__class__.__name__ if self_obj is not None else ""
            assembled = actual_funcname
            if actual_classname:
                assembled = f"{actual_classname}.{assembled}"
            begin_scope(
                name=assembled,
                with_line=self._with_line,
                _caller_filepath=f.f_code.co_filename,
                _caller_lineno=f.f_lineno,
            )
        else:
            begin_scope(name="", with_line=self._with_line)

    def __enter__(self) -> "_ScopeContext":
        if self._name is not None:
            raise TypeError(
                "scope(name=...) is only supported for decorator usage. "
                "Use begin_scope(name=...) for context manager style."
            )
        if self._show_args is not None or self._show_args_level is not None:
            raise TypeError(
                "scope(show_args=..., show_args_level=...) is only supported for decorator usage. "
                "Use with rl.scope() for context manager style."
            )
        self._begin()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        end_scope()
        return False  # 例外を抑制しない

    def __call__(self, func) -> Any:
        """
        @rl.scope(with_line=True) のようにパラメータ付きデコレータとして使う場合に呼ばれる。
        """
        return _build_scope_wrapper(
            func,
            name=self._name,
            with_line=self._with_line,
            show_args=True if self._show_args is None else self._show_args,
            show_args_level=self._show_args_level,
        )


def scope(
    _decorated: Any = None,
    *,
    name: Optional[str] = None,
    with_line: bool = False,
    show_args: Optional[bool] = None,
    show_args_level: Optional[LogLevel] = None,
) -> Any:
    """
    begin_scope / end_scope を自動管理するコンテキストマネージャ兼デコレータ。

    コンテキストマネージャとして::

        with rl.scope():                 # 呼び出し元の関数名を自動取得
            ...

    デコレータとして::

        @rl.scope                        # 括弧なし
        def process():
            ...

        @rl.scope(show_args=False)       # 引数表示を抑止
        def process(x, y):
            ...

        @rl.scope(name="custom_task")   # スコープ名を明示指定
        def process(x, y):
            ...

        @rl.scope(show_args_level=LogLevel.DEBUG)  # 引数行のログレベルを関数単位で上書き
        def process(x, y):
            ...

        @rl.scope(with_line=True)        # パラメータ付き
        def process(x, y):
            ...

        振る舞い:
            - デコレータとして使用: show_args の指定に従って関数引数を表示
            - コンテキストマネージャとして使用: 関数引数は表示しない

        引数表示レベル:
            - デフォルト: LogLevel.INFO
            - scope(show_args_level=...) で関数単位に上書き可能
            - configure(show_args_level=...) でグローバル既定値を変更可能
        """
    if show_args_level is not None and not isinstance(show_args_level, LogLevel):
        raise TypeError("show_args_level must be a LogLevel")

    frame = inspect.currentframe()
    caller = frame.f_back if frame else None

    if _decorated is None:
        # with rl.scope(): / @rl.scope(with_line=True):
        return _ScopeContext(
            caller,
            name=name,
            with_line=with_line,
            show_args=show_args,
            show_args_level=show_args_level,
        )

    if callable(_decorated):
        # @rl.scope  (括弧なし直接デコレータ)
        return _build_scope_wrapper(
            _decorated,
            name=name,
            with_line=with_line,
            show_args=True if show_args is None else show_args,
            show_args_level=show_args_level,
        )

    raise TypeError(
        "scope() no longer accepts a positional name argument. "
        "Use with rl.scope() for auto-inferred names, or begin_scope(name=...) for explicit names."
    )


def _resolve_scope_show_args_level(show_args_level: Optional[LogLevel]) -> LogLevel:
    if show_args_level is None:
        return _state._SCOPE_SHOW_ARGS_LEVEL
    return show_args_level


def _build_scope_wrapper(
    func,
    *,
    name: Optional[str],
    with_line: bool,
    show_args: bool,
    show_args_level: Optional[LogLevel],
) -> Any:
    """関数を begin_scope / end_scope でラップするデコレータを生成する。"""
    func_filepath = func.__code__.co_filename
    func_lineno = func.__code__.co_firstlineno
    func_name = func.__name__ + "()"
    scope_name = func_name if name is None else str(name)

    if asyncio.iscoroutinefunction(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            begin_scope(
                name=scope_name,
                with_line=with_line,
                _caller_filepath=func_filepath,
                _caller_lineno=func_lineno,
            )
            if show_args:
                current_level = _resolve_scope_show_args_level(show_args_level)
                _log_scope_args(func, args, kwargs, show_args_level=current_level)
            try:
                return await func(*args, **kwargs)
            finally:
                end_scope()
        return async_wrapper

    @wraps(func)
    def wrapper(*args, **kwargs):
        begin_scope(
            name=scope_name,
            with_line=with_line,
            _caller_filepath=func_filepath,
            _caller_lineno=func_lineno,
        )
        if show_args:
            current_level = _resolve_scope_show_args_level(show_args_level)
            _log_scope_args(func, args, kwargs, show_args_level=current_level)
        try:
            return func(*args, **kwargs)
        finally:
            end_scope()
    return wrapper


def _log_scope_args(
    func,
    args: tuple,
    kwargs: dict,
    *,
    show_args_level: LogLevel,
) -> None:
    """
    デコレータ経由の scope() で関数引数を val() で表示する。
    inspect.signature を使って引数名と値を安全に取得する。
    """
    try:
        sig = inspect.signature(func)
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        items = _helpers._flatten_argument_items(bound.arguments.items())
        formatted_items = [
            _helpers._format_show_argument_item(name, value)
            for name, value in items
        ]
        max_len = max((len(n) for n, _ in formatted_items), default=0)
        for i, (param_name, param_value) in enumerate(formatted_items):
            space = " " * (max_len - len(param_name))
            val(
                f"args[{i}] {param_name}{space}",
                param_value,
                level=show_args_level,
            )
    except Exception:
        pass


# ---------------------------------------------------------------------------
# root – コンテキストマネージャ (A2)
# ---------------------------------------------------------------------------

class _RootContext:
    """begin_root / end_root を管理するコンテキストマネージャ。"""

    __slots__ = ("_kwargs", "_log_path")

    def __init__(self, **kwargs: Any) -> None:
        self._kwargs = kwargs
        self._log_path = ""

    def __enter__(self) -> str:
        frame = inspect.currentframe()
        caller_filepath = ""
        caller_lineno = 0
        if frame is not None and frame.f_back is not None:
            caller_filepath = frame.f_back.f_code.co_filename
            caller_lineno = frame.f_back.f_lineno
        self._log_path = begin_root(
            **self._kwargs,
            _caller_filepath=caller_filepath,
            _caller_lineno=caller_lineno,
        )
        return self._log_path

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        end_root()
        return False


def root(
    name: str = "",
    save_log: bool = True,
    dirpath_log: str = "",
    with_line: bool = False,
    log_level: LogLevel = LogLevel.INFO,
    enable_sound: bool = True,
    color: Optional[bool] = None,
) -> _RootContext:
    """
    begin_root / end_root を自動管理するコンテキストマネージャ。

    使い方::

        with rl.root(log_level=rl.LogLevel.DEBUG) as log_path:
            ...  # log_path はログファイルのパス

    例外が発生しても確実に end_root() が呼ばれる。
    """
    return _RootContext(
        name=name,
        save_log=save_log,
        dirpath_log=dirpath_log,
        with_line=with_line,
        log_level=log_level,
        enable_sound=enable_sound,
        color=color,
    )


# ---------------------------------------------------------------------------
# progress – イテレータラッパー (A4)
# ---------------------------------------------------------------------------

def progress(
    iterable: Iterable[T],
    *,
    prefix: str = "",
    suffix: str = "",
    total: Optional[int] = None,
) -> Iterator[T]:
    """
    progress_start / progress_update / progress_end を自動管理するイテレータラッパー。

    使い方::

        for item in rl.progress(items, prefix="processed", suffix=" files"):
            process(item)

    iterable が ``len()`` を持つ場合は total を自動取得する。
    持たない場合は ``total=`` で明示的に指定できる。
    """
    try:
        count: Optional[int] = total if total is not None else len(iterable)  # type: ignore[arg-type]
    except TypeError:
        count = None

    progress_start(prefix, suffix=suffix)
    i = -1
    try:
        for i, item in enumerate(iterable):
            progress_update(i + 1, count)
            yield item
    finally:
        progress_end(i + 1 if i >= 0 else 0, count)


# ---------------------------------------------------------------------------
# table – dict 一括表示 (C3)
# ---------------------------------------------------------------------------

def table(
    data: dict,
    *,
    level: LogLevel = LogLevel.INFO,
) -> None:
    """
    dict の全エントリを整列 key-value 形式で一括表示する。

    使い方::

        rl.table({"user": "alice", "job_id": 42, "mode": "batch"})

    val() を連続呼び出しするので、同スコープ内で自動的にキー幅が揃う。
    """
    for k, v in data.items():
        val(str(k), v, level=level)


# ---------------------------------------------------------------------------
# configure – ツリー記号・表示設定カスタマイズ (C4)
# ---------------------------------------------------------------------------

def _reset_configure() -> None:
    """全設定をデフォルト値に戻す。"""
    _state._TREE_SYMBOL_START    = _state._DEFAULT_TREE_SYMBOL_START
    _state._TREE_SYMBOL_INSIDE   = _state._DEFAULT_TREE_SYMBOL_INSIDE
    _state._TREE_SYMBOL_VERTICAL = _state._DEFAULT_TREE_SYMBOL_VERTICAL
    _state._TREE_SYMBOL_LINE     = _state._DEFAULT_TREE_SYMBOL_LINE
    _state._TREE_SYMBOL_END      = _state._DEFAULT_TREE_SYMBOL_END
    _state._LINE_LENGTH          = _state._DEFAULT_LINE_LENGTH
    _state._LINE                 = _state._DEFAULT_TREE_SYMBOL_LINE * _state._DEFAULT_LINE_LENGTH
    _state._INIT_LEN_LJUST       = _state._DEFAULT_INIT_LEN_LJUST
    _state._VAL_SYMBOL           = _state._DEFAULT_VAL_SYMBOL
    _state._TO_SYMBOL            = _state._DEFAULT_TO_SYMBOL
    _state._MULTILINE_KEEP_ALIGNMENT = _state._DEFAULT_MULTILINE_KEEP_ALIGNMENT
    _state._SCOPE_SHOW_ARGS_LEVEL = _state._DEFAULT_SCOPE_SHOW_ARGS_LEVEL
    _thread_inherit._set_enabled(True)


def configure(
    *,
    tree_start: Optional[str] = None,
    tree_inside: Optional[str] = None,
    tree_vertical: Optional[str] = None,
    tree_line_char: Optional[str] = None,
    tree_end: Optional[str] = None,
    thread_inherit: Optional[bool] = None,
    show_args_level: Optional[LogLevel] = None,
    align_width: Optional[int] = None,
    line_length: Optional[int] = None,
    val_symbol: Optional[str] = None,
    to_symbol: Optional[str] = None,
    multiline_keep_alignment: Optional[bool] = None,
) -> None:
    """
    ツリー描画記号・表示設定をカスタマイズする。

    **引数を一切指定しない** と、全設定をデフォルト値にリセットする::

        rl.configure()  # リセット

    個別に変更する場合::

        rl.configure(tree_start="▶", line_length=80)

    パラメータ:
        tree_start     : スコープ開始記号      (デフォルト: "┌")
        tree_inside    : ツリー分岐記号        (デフォルト: "├")
        tree_vertical  : 縦線記号              (デフォルト: "│")
        tree_line_char : 横線１文字            (デフォルト: "─")
        tree_end       : スコープ終了記号      (デフォルト: "└")
        thread_inherit : True=threading.Thread への自動スコープ継承を有効化 (デフォルト: True)
                         False=無効化（明示的に copy_logging_context() を使う場合）
        show_args_level: @rl.scope デコレータ時の引数表示ログレベル (デフォルト: LogLevel.INFO)
        align_width    : val() の初期整列幅 (デフォルト: 20)
        line_length    : line() / with_line=True の区切り線に使う文字数 (デフォルト: 50)
        val_symbol     : val() の区切り記号 (デフォルト: ":")
        to_symbol      : to() の key-value 区切り記号 (デフォルト: ":")
        multiline_keep_alignment:
                       : True=改行を保持し、2行目以降を1行目の値開始位置に揃える (デフォルト: True)
                         False=従来どおり改行を削除して1行化する
    """
    # 全パラメータが None = 引数なし呼び出し → リセット
    if all(v is None for v in (
        tree_start, tree_inside, tree_vertical, tree_line_char,
        tree_end, thread_inherit, show_args_level, align_width, line_length,
        val_symbol, to_symbol, multiline_keep_alignment,
    )):
        _reset_configure()
        return

    if tree_start is not None:
        _state._TREE_SYMBOL_START = tree_start
    if tree_inside is not None:
        _state._TREE_SYMBOL_INSIDE = tree_inside
    if tree_vertical is not None:
        _state._TREE_SYMBOL_VERTICAL = tree_vertical
    if tree_line_char is not None:
        _state._TREE_SYMBOL_LINE = tree_line_char
        _state._LINE = tree_line_char * _state._LINE_LENGTH
        # if tree_end is None:
        #     # tree_line_char が変わったら end も連動して更新
        #     _state._TREE_SYMBOL_END = _state._TREE_SYMBOL_END[0] + tree_line_char * 10
    if tree_end is not None:
        _state._TREE_SYMBOL_END = tree_end
    if thread_inherit is not None:
        _thread_inherit._set_enabled(thread_inherit)
    if show_args_level is not None:
        if not isinstance(show_args_level, LogLevel):
            raise TypeError("show_args_level must be a LogLevel")
        _state._SCOPE_SHOW_ARGS_LEVEL = show_args_level
    if align_width is not None:
        _state._INIT_LEN_LJUST = align_width
    if line_length is not None:
        _state._LINE_LENGTH = line_length
        _state._LINE = _state._TREE_SYMBOL_LINE * line_length
    if val_symbol is not None:
        _state._VAL_SYMBOL = val_symbol
    if to_symbol is not None:
        _state._TO_SYMBOL = to_symbol
    if multiline_keep_alignment is not None:
        _state._MULTILINE_KEEP_ALIGNMENT = multiline_keep_alignment


# ---------------------------------------------------------------------------
# copy_logging_context – スレッド向け ContextVar 継承ユーティリティ
# ---------------------------------------------------------------------------

def copy_logging_context() -> Context:
    """
    現在の rootlogger ログ状態を子スレッド用の独立したコンテキストとしてコピーして返す。

    ``threading.Thread`` は親スレッドの ContextVar を自動継承しないため、
    親スコープのログ状態（整列幅・ネスト深さ）を子スレッドに引き継ぎたい場合に使う。

    子スレッドは親と尌立した ``RuntimeState`` を持つため、
    ``time_start_stack`` / ``len_ljust_stack`` が競合状態にならない。

    使い方::

        import threading
        import rootlogger as rl

        def _worker() -> None:
            rl.to("status", "before", "after")   # 親の整列幅が引き継がれる

        with rl.root(save_log=False):
            ctx = rl.copy_logging_context()
            t = threading.Thread(target=ctx.run, args=(_worker,))
            t.start()
            t.join()

    .. note::
        ``copy_logging_context()`` を使わず ``threading.Thread`` を直接使った場合でも、
        rootlogger は ``IndexError`` を起こさず動作する。
        ただしその場合は整列幅がデフォルト値に戻り、親のネスト深さは引き継がれない。
    """
    parent = _state.get_runtime_state()

    # 親と同じ深さを表現するダミースタック付きの独立した RuntimeState
    child_state = _state._create_child_runtime_state(parent)

    ctx = copy_context()
    ctx.run(_state._runtime_state_var.set, child_state)
    return ctx
