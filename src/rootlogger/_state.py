from contextvars import ContextVar
from dataclasses import dataclass, field
from enum import IntEnum
from logging import CRITICAL, DEBUG, ERROR, INFO, WARNING, Formatter, Logger
from typing import IO, Optional
import time



class LogLevel(IntEnum):

    """
    ログレベル
    """

    DEBUG = DEBUG       # 10
    INFO = INFO         # 20
    WARNING = WARNING   # 30
    ERROR = ERROR       # 40
    CRITICAL = CRITICAL # 50


class _DotMillisecondsFormatter(Formatter):

    """
    ミリ秒の区切りをカンマではなくドットにするフォーマッター
    """

    def formatTime(self, record, datefmt=None):

        ct = self.converter(record.created)
        if datefmt:
            s = time.strftime(datefmt, ct)
        else:
            s = time.strftime("%Y-%m-%d %H:%M:%S", ct)
        s = f"{s}.{int(record.msecs):03d}"

        return s


_NEW_LINE = "\n"
_CARRIAGE_RETURN = "\r"

_TREE_SYMBOL_SPACE     = " "

# デフォルト値定数（configure() のリセット用）
_DEFAULT_TREE_SYMBOL_LINE     = "─"
_DEFAULT_TREE_SYMBOL_INSIDE   = "├"
_DEFAULT_TREE_SYMBOL_VERTICAL = "│"
_DEFAULT_TREE_SYMBOL_START    = "┌"
_DEFAULT_TREE_SYMBOL_END      = "└"
_DEFAULT_LINE_LENGTH          = 50
_DEFAULT_INIT_LEN_LJUST       = 20
_DEFAULT_VAL_SYMBOL           = ":"
_DEFAULT_TO_SYMBOL            = ":"
_TO_TRANSITION_SYMBOL         = "->"
_DEFAULT_MULTILINE_KEEP_ALIGNMENT = True

# 可変設定（configure() で変更可能）
_TREE_SYMBOL_LINE      = _DEFAULT_TREE_SYMBOL_LINE
_TREE_SYMBOL_INSIDE    = _DEFAULT_TREE_SYMBOL_INSIDE
_TREE_SYMBOL_VERTICAL  = _DEFAULT_TREE_SYMBOL_VERTICAL
_TREE_SYMBOL_START     = _DEFAULT_TREE_SYMBOL_START
_TREE_SYMBOL_END       = _DEFAULT_TREE_SYMBOL_END
_LINE_LENGTH           = _DEFAULT_LINE_LENGTH
_INIT_LEN_LJUST        = _DEFAULT_INIT_LEN_LJUST
_VAL_SYMBOL            = _DEFAULT_VAL_SYMBOL
_TO_SYMBOL             = _DEFAULT_TO_SYMBOL
_MULTILINE_KEEP_ALIGNMENT = _DEFAULT_MULTILINE_KEEP_ALIGNMENT

_LINE = _TREE_SYMBOL_LINE * _LINE_LENGTH

_FUNCNAME_ALL_DEFAULT = "root()"

_DEFAULT_SCOPE_SHOW_ARGS_LEVEL = LogLevel.DEBUG
_SCOPE_SHOW_ARGS_LEVEL = _DEFAULT_SCOPE_SHOW_ARGS_LEVEL


@dataclass(slots=True)
class RuntimeState:

    """
    実行時状態
    """

    len_ljust_stack: list[int] = field(default_factory=list)
    time_start_stack: list[float] = field(default_factory=list)
    tree_vertical: str = ""
    hidden_root_depth: int = 0
    count_prefix: str = ""
    count_suffix: str = ""
    logfile: Optional[IO[str]] = None
    logger: Optional[Logger] = None
    prev_print: str = ""
    log_level: LogLevel = LogLevel.INFO
    supports_carriage_return: bool = True
    enable_sound: bool = True
    color_enabled: bool = False
    root_entry_filepath: str = ""
    root_base_dir: str = ""
    root_entry_lineno: int = 0


_runtime_state_var: ContextVar[RuntimeState] = ContextVar(
    "rootlogger_runtime_state",
)


def get_runtime_state(
)->RuntimeState:

    """
    現在のコンテキストに紐づく実行状態を取得
    """

    try:
        return _runtime_state_var.get()
    except LookupError:
        state = RuntimeState()
        _runtime_state_var.set(state)
        return state


def reset_runtime_state(
)->None:

    """
    実行状態を初期化
    """

    runtime_state = get_runtime_state()

    if runtime_state.logfile is not None:
        runtime_state.logfile.close()

    if runtime_state.logger:
        for handler in runtime_state.logger.handlers[:]:
            handler.close()
            runtime_state.logger.removeHandler(handler)

    _runtime_state_var.set(RuntimeState())


def _create_child_runtime_state(
    parent: RuntimeState,
) -> RuntimeState:

    """
    子スレッド用の独立した RuntimeState を生成する。

    親の visible_depth に合わせたダミースタックを持ちつつ、
    time_start_stack / len_ljust_stack は親と独立したコピーとなる。
    logfile / logger は親の参照を共有する。
    """

    visible_depth = max(0, len(parent.time_start_stack) - parent.hidden_root_depth)
    current_ljust = (
        parent.len_ljust_stack[-1]
        if parent.len_ljust_stack
        else _INIT_LEN_LJUST
    )

    return RuntimeState(
        time_start_stack=[time.perf_counter()] * visible_depth,
        len_ljust_stack=[current_ljust] * visible_depth,
        tree_vertical=parent.tree_vertical,
        hidden_root_depth=0,
        log_level=parent.log_level,
        supports_carriage_return=parent.supports_carriage_return,
        color_enabled=parent.color_enabled,
        enable_sound=parent.enable_sound,
        logfile=parent.logfile,
        logger=parent.logger,
        root_entry_filepath=parent.root_entry_filepath,
        root_base_dir=parent.root_base_dir,
        root_entry_lineno=parent.root_entry_lineno,
    )