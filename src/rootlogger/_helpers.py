import datetime
import inspect
import os
import platform
import re
import sys
import threading
import traceback
import unicodedata
from enum import Enum, auto
from functools import lru_cache
import logging
from logging import FileHandler, StreamHandler, getLogger
from typing import Any, Iterable, Optional

from . import _state

# Optional: use wcwidth for more accurate display width (emoji, combined chars)
try:
    from wcwidth import wcswidth  # type: ignore
    _WCWIDTH_AVAILABLE = True
except Exception:
    _WCWIDTH_AVAILABLE = False

# 複数スレッドからの同時出力を直列化するロック
_print_lock = threading.Lock()


# ---------------------------------------------------------------------------
# ANSI color support
# ---------------------------------------------------------------------------

_LEVEL_COLORS: dict[int, str] = {
    logging.DEBUG: "\033[90m",     # dark gray
    logging.INFO: "",               # default
    logging.WARNING: "\033[33m",   # yellow
    logging.ERROR: "\033[31m",     # red
    logging.CRITICAL: "\033[35m",  # magenta
}
_RESET = "\033[0m"

_ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m")


def _strip_ansi(
    value: str,
) -> str:
    """与えられた文字列から ANSI エスケープシーケンスを除去する"""
    return _ANSI_ESCAPE_RE.sub("", value)


class _SoundType(Enum):
    START = auto()
    SUCCESS = auto()
    ERROR = auto()


@lru_cache(maxsize=1)
def _is_windows_platform(
)->bool:

    return platform.system() == "Windows"


def _play_sound(
    sound_type:_SoundType,
)->None:

    if not _runtime_state().enable_sound:
        return

    if not _is_windows_platform():
        return

    try:
        import winsound
    except Exception:
        return

    try:
        if sound_type == _SoundType.START:
            winsound.Beep(440, 100)
            winsound.Beep(880, 200)
        elif sound_type == _SoundType.SUCCESS:
            winsound.Beep(1047, 100)
            winsound.Beep(1047, 100)
            winsound.Beep(1318, 300)
        elif sound_type == _SoundType.ERROR:
            winsound.Beep(200, 500)
            # winsound.Beep(200, 500)
    except Exception:
        return


def _play_sound_start(
)->None:

    _play_sound(_SoundType.START)


def _play_sound_success(
)->None:

    _play_sound(_SoundType.SUCCESS)


def _play_sound_error(
)->None:

    _play_sound(_SoundType.ERROR)


def _runtime_state(
)->_state.RuntimeState:

    """
    実行時状態を取得
    """

    return _state.get_runtime_state()


def _initialize_standard_logger(
    filepath_log:str,
    log_level:_state.LogLevel,
)->None:

    """
    Python標準loggerを初期化
    """

    format = "%(asctime)s [%(levelname)s] %(filename)s:%(lineno)d - %(message)s"
    formatter = _state._DotMillisecondsFormatter(format)

    file_handler = FileHandler(filepath_log, mode="a", encoding="utf-8")
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    console_handler = StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    runtime_state = _runtime_state()
    runtime_state.logger = getLogger("rootlogger")
    for handler in runtime_state.logger.handlers[:]:
        handler.close()
        runtime_state.logger.removeHandler(handler)

    runtime_state.logger.setLevel(log_level)
    runtime_state.logger.propagate = False
    runtime_state.logger.addHandler(file_handler)
    runtime_state.logger.addHandler(console_handler)


def _append_argument_items(
    item_list:list[tuple],
    name:str,
    value:Any,
)->None:

    """
    args() 表示用に値を平坦化して追加する
    """

    if isinstance(value, dict):
        for key, item in value.items():
            item_list.append((name + f"[{key}]", item))
        return

    if isinstance(value, (list, tuple, set)):
        item_list.append((name, value))
        return

    item_list.append((name, value))


def _flatten_argument_items(
    arguments:Iterable[tuple[str, Any]],
)->list[tuple[str, Any]]:

    """
    引数名と値のペアを show_args 用の表示単位へ整形する
    """

    item_list = []
    for name, value in arguments:
        _append_argument_items(item_list, name, value)
    return item_list


def _normalize_shape_value(
    shape_value:Any,
)->Optional[tuple[Any, ...]]:

    if shape_value is None:
        return None

    if isinstance(shape_value, tuple):
        return shape_value

    if isinstance(shape_value, list):
        return tuple(shape_value)

    if isinstance(shape_value, int):
        return (shape_value,)

    if isinstance(shape_value, str):
        return None

    try:
        return tuple(shape_value)
    except TypeError:
        return None


def _shape_from_shape_attribute(
    value:Any,
)->Optional[tuple[Any, ...]]:

    if not hasattr(value, "shape"):
        return None

    try:
        shape_value = getattr(value, "shape")
    except Exception:
        return None

    if callable(shape_value):
        try:
            shape_value = shape_value()
        except Exception:
            return None

    if hasattr(shape_value, "as_list"):
        try:
            shape_value = shape_value.as_list()
        except Exception:
            pass

    return _normalize_shape_value(shape_value)


def _shape_of_sequence_item(
    value:Any,
)->tuple[Any, ...]:

    if isinstance(value, dict):
        return ()

    if isinstance(value, set):
        return (len(value),)

    if isinstance(value, (list, tuple)):
        return _infer_sequence_shape(value)

    shape_value = _shape_from_shape_attribute(value)
    if shape_value is not None:
        return shape_value

    return ()


def _infer_sequence_shape(
    value:Any,
)->tuple[Any, ...]:

    length = len(value)
    if length == 0:
        return (0,)

    first_shape = _shape_of_sequence_item(value[0])
    for item in value[1:]:
        if _shape_of_sequence_item(item) != first_shape:
            return (length,)

    return (length, *first_shape)


def _get_array_shape_for_show_args(
    value:Any,
)->Optional[tuple[Any, ...]]:

    if isinstance(value, dict):
        return None

    if isinstance(value, set):
        return (len(value),)

    if isinstance(value, (list, tuple)):
        return _infer_sequence_shape(value)

    return _shape_from_shape_attribute(value)


def _format_show_argument_item(
    name:str,
    value:Any,
)->tuple[str, Any]:

    shape_value = _get_array_shape_for_show_args(value)
    if shape_value is None:
        return name, value

    return f"{name}.shape", shape_value


def _get_frame_argument_items(
    frame,
)->list[tuple]:

    """
    フレームから関数引数の名前と値を取得する
    """

    code = frame.f_code
    positional_count = code.co_argcount
    kwonly_count = code.co_kwonlyargcount

    parameter_names = list(code.co_varnames[: positional_count + kwonly_count])

    index = positional_count + kwonly_count
    if code.co_flags & inspect.CO_VARARGS:
        parameter_names.append(code.co_varnames[index])
        index += 1
    if code.co_flags & inspect.CO_VARKEYWORDS:
        parameter_names.append(code.co_varnames[index])

    argument_items = []
    for name in parameter_names:
        if name in frame.f_locals:
            argument_items.append((name, frame.f_locals[name]))

    return _flatten_argument_items(argument_items)


def _get_tree_item_prefix(
)->str:

    """
    現在の見えている階層に応じたツリー項目プレフィックスを返す
    """

    runtime_state = _runtime_state()
    visible_depth = max(0, len(runtime_state.time_start_stack) - runtime_state.hidden_root_depth)
    if visible_depth <= 0:
        return ""

    return f"{runtime_state.tree_vertical}{_state._TREE_SYMBOL_INSIDE}{_state._TREE_SYMBOL_SPACE}"


def _get_tree_vertical_prefix(
)->str:

    """
    現在の見えている階層に応じた縦線プレフィックスを返す
    """

    runtime_state = _runtime_state()
    visible_depth = max(0, len(runtime_state.time_start_stack) - runtime_state.hidden_root_depth)
    if visible_depth <= 0:
        return ""

    return f"{runtime_state.tree_vertical}{_state._TREE_SYMBOL_VERTICAL}"


def _get_scope_header_prefixes(
)->tuple[str, str, str]:

    """
    `begin_scope(with_line=True)` 用の枠線とタイトルのプレフィックスを返す
    """

    runtime_state = _runtime_state()
    visible_depth = max(0, len(runtime_state.time_start_stack) - runtime_state.hidden_root_depth)
    if visible_depth <= 0:
        return (
            _state._TREE_SYMBOL_START,
            f"{_state._TREE_SYMBOL_INSIDE}{_state._TREE_SYMBOL_SPACE}",
            _state._TREE_SYMBOL_INSIDE,
        )

    item_prefix = _get_tree_item_prefix()
    child_prefix = f"{runtime_state.tree_vertical}{_state._TREE_SYMBOL_VERTICAL}{_state._TREE_SYMBOL_SPACE}"
    name_symbol = (
        _state._TREE_SYMBOL_START
        if _state._TREE_SYMBOL_START != _state._DEFAULT_TREE_SYMBOL_START
        else _state._TREE_SYMBOL_INSIDE
    )
    return (
        f"{child_prefix}{_state._DEFAULT_TREE_SYMBOL_START}",
        f"{child_prefix}{name_symbol}{_state._TREE_SYMBOL_SPACE}",
        f"{child_prefix}{_state._TREE_SYMBOL_INSIDE}",
    )


def _log_with_level(
    level:_state.LogLevel,
    *values,
)->None:

    """
    ログレベルを考慮したログ出力
    """

    if len(values) == 0:
        value = ""
    elif len(values) == 1:
        value = str(values[0])
    else:
        value = " ".join(str(value_item) for value_item in values)

    if _state._MULTILINE_KEEP_ALIGNMENT:
        value = _normalize_newline(value)
    else:
        value = _remove_newline(value)

    runtime_state = _runtime_state()
    color = runtime_state.color_enabled

    line_color = _LEVEL_COLORS.get(int(level), "")
    level_prefix = ""
    if level == _state.LogLevel.DEBUG:
        level_prefix = "[DEBUG] "
    elif level == _state.LogLevel.WARNING:
        level_prefix = "[WARNING] "
    elif level == _state.LogLevel.ERROR:
        level_prefix = "[ERROR] "
    elif level == _state.LogLevel.CRITICAL:
        level_prefix = "[CRITICAL] "

    _clear_carriage_return_if_needed()

    item_prefix = _get_tree_item_prefix()

    if _state._MULTILINE_KEEP_ALIGNMENT and "\n" in value:
        continuation_padding = " " * len(level_prefix)
        last_print = ""
        for index, line in enumerate(value.split("\n")):
            line_prefix = level_prefix if index == 0 else continuation_padding
            now_print_body = f"{line_prefix}{line}"
            if color and line_color:
                now_print = f"{item_prefix}{line_color}{now_print_body}{_RESET}"
            else:
                now_print = f"{item_prefix}{now_print_body}"

            _print(now_print)
            last_print = now_print

        _update_prev_print(last_print)
        return

    now_print_body = f"{level_prefix}{str(value)}"
    if color and line_color:
        now_print = f"{item_prefix}{line_color}{now_print_body}{_RESET}"
    else:
        now_print = f"{item_prefix}{now_print_body}"

    _print(now_print)
    _update_prev_print(now_print)


def _get_caller_filepath(
    *,
    depth:int=3,
)->str:

    """
    呼び出し元のファイルパスを取得
    """

    current_frame = inspect.currentframe()
    frame = current_frame
    for _ in range(depth):
        if frame is None:
            return ""
        frame = frame.f_back

    if frame is None:
        return ""

    return frame.f_code.co_filename


def _get_caller_lineno(
    *,
    depth:int=3,
)->int:

    """
    呼び出し元の行番号を取得
    """

    current_frame = inspect.currentframe()
    frame = current_frame
    for _ in range(depth):
        if frame is None:
            return 0
        frame = frame.f_back

    if frame is None:
        return 0

    return frame.f_lineno


def _get_caller_filename(
    *,
    depth:int=3,
)->str:

    """
    呼び出し元のファイル名を取得
    """

    filepath = _get_caller_filepath(depth=depth)
    if "" == filepath:
        return ""

    return os.path.basename(filepath)


def _get_caller_funcname(
    *,
    depth:int=2,
)->str:

    """
    呼び出し元の関数名を取得
    """

    current_frame = inspect.currentframe()
    frame = current_frame
    for _ in range(depth):
        if frame is None:
            return ""
        frame = frame.f_back

    if frame is None:
        return ""

    return frame.f_code.co_name + "()"


def _get_caller_classname(
    *,
    depth:int=3,
)->str:

    """
    呼び出し元のクラス名を取得
    """

    current_frame = inspect.currentframe()
    frame = current_frame
    for _ in range(depth):
        if frame is None:
            return ""
        frame = frame.f_back

    if frame is None:
        return ""

    self_obj = frame.f_locals.get("self")
    if None == self_obj:
        return ""
    return self_obj.__class__.__name__


def _set_root_scope_location(
    *,
    caller_filepath:str,
    caller_lineno:int,
)->None:

    """
    scope 名表示の基準となる root 呼び出し位置を保存する
    """

    if "" == caller_filepath:
        raise RuntimeError("Failed to resolve begin_root() caller filepath.")

    if caller_lineno <= 0:
        raise RuntimeError("Failed to resolve begin_root() caller line number.")

    runtime_state = _runtime_state()
    root_filepath = os.path.abspath(caller_filepath)
    runtime_state.root_entry_filepath = root_filepath
    runtime_state.root_base_dir = os.path.dirname(root_filepath)
    runtime_state.root_entry_lineno = caller_lineno


def _format_scope_name(
    name:str,
    *,
    caller_filepath:str,
    caller_lineno:int,
)->str:

    """
    scope 表示名をログレベルに応じて整形する

    - DEBUG: "relative/path.py:line - name"
    - INFO 以上: "name"
    """

    runtime_state = _runtime_state()

    if "" == runtime_state.root_base_dir:
        raise RuntimeError("begin_scope()/scope() requires begin_root() or root() first.")

    if "" == caller_filepath:
        raise RuntimeError("Failed to resolve begin_scope() caller filepath.")

    if caller_lineno <= 0:
        raise RuntimeError("Failed to resolve begin_scope() caller line number.")

    caller_filepath = os.path.abspath(caller_filepath)
    try:
        relative_path = os.path.relpath(caller_filepath, runtime_state.root_base_dir)
    except ValueError:
        relative_path = caller_filepath

    relative_path = relative_path.replace("\\", "/")
    if runtime_state.log_level == _state.LogLevel.DEBUG:
        return f"{relative_path}:{caller_lineno} - {name}"
    return name


def _get_elapsed_string(
    time_start:float,
    time_end:float,
)->str:

    """
    経過時間の文字列(HH:MM:SS.sss形式)を返す
    """

    time_elapsed = time_end - time_start
    hour = int(time_elapsed // 3600)
    minute = int((time_elapsed % 3600) // 60)
    second = int((time_elapsed % 3600 % 60))
    msec = time_elapsed - int(time_elapsed)
    second_msec = round(second + msec, 3)

    return f"{hour:02d}:{minute:02d}:{second_msec:06.3f}"


def _ljust(
    value:str,
)->str:

    """
    ljustで文字列を左詰めにする
    """

    runtime_state = _runtime_state()

    # スレッド / 非初期化コンテキストでスタックが空の場合に lazy init する。
    if not runtime_state.len_ljust_stack:
        runtime_state.len_ljust_stack.append(_state._INIT_LEN_LJUST)

    # 表示幅ベースで比較・更新する（ANSI エスケープは幅計算から除外）
    disp = _get_string_display_width(value)
    if runtime_state.len_ljust_stack[-1] < disp:
        runtime_state.len_ljust_stack[-1] = disp

    target = runtime_state.len_ljust_stack[-1]
    pad = max(0, target - disp)
    return value + (" " * pad)


def _set_vertical_line(
)->None:

    """
    tree表示用の縦線を設定
    """

    runtime_state = _runtime_state()
    visible_depth = max(0, len(runtime_state.time_start_stack) - runtime_state.hidden_root_depth)
    runtime_state.tree_vertical = (
        f"{_state._TREE_SYMBOL_VERTICAL}{_state._TREE_SYMBOL_SPACE}" * max(0, visible_depth - 1)
    )


def _create_logpath_with_datetime(
    dirpath:str="",
)->str:

    """
    ログファイルのパスを作成
    """

    import __main__

    filepath_exe = __main__.__file__
    filename_exe = os.path.splitext(os.path.basename(filepath_exe))[0]

    now = datetime.datetime.now()
    timestamp = now.strftime("%Y-%m%d-%H%M%S")

    if "" == dirpath:
        return f".{os.sep}.log{os.sep}{filename_exe}{os.sep}{timestamp}.log"
    return f"{dirpath}{os.sep}{timestamp}.log"


def _print(
    value:str="",
    end:str=_state._NEW_LINE,
    write_to_file:bool=True,
)->None:

    """
    コンソール表示とファイル出力を行う
    """

    runtime_state = _runtime_state()

    with _print_lock:
        print(value, end=end)

        if (write_to_file) and (runtime_state.logfile is not None):
            file_value = _strip_ansi(value)  # ファイル出力時は ANSI カラーコードを除去
            if _state._CARRIAGE_RETURN in file_value:
                file_value = file_value.lstrip(_state._CARRIAGE_RETURN)
            file_value = file_value.rstrip()
            file_value = file_value.rstrip("\u3000")
            file_value = file_value.rstrip("\x00")
            print(file_value, end=end, file=runtime_state.logfile)


def _get_clean_space(
    now_print:str,
)->str:

    """
    前回の表示より短い場合の空白文字列を取得
    """

    runtime_state = _runtime_state()

    # ANSI コードは表示幅に含まれないため除去してから計算する
    len_now_print = _get_string_display_width(_strip_ansi(now_print))
    len_prev_print = _get_string_display_width(_strip_ansi(runtime_state.prev_print))
    len_clean_space = max(0, len_prev_print - len_now_print)
    return " " * len_clean_space


@lru_cache(maxsize=1024)
def _get_string_display_width(
    value:str,
)->int:

    """
    入力文字列の表示幅を計算(全角=2、半角=1)
    """

    # ANSI シーケンスは表示幅に含めない
    stripped = _strip_ansi(value)

    if _WCWIDTH_AVAILABLE:
        try:
            width = wcswidth(stripped)
            return max(0, width)
        except Exception:
            pass

    total_width = 0
    for char in stripped:
        width_type = unicodedata.east_asian_width(char)
        if width_type in ("F", "W", "A"):
            total_width += 2
        else:
            total_width += 1

    return total_width


def _get_length_of_longest_name(
    item_list:list[tuple],
)->int:

    """
    最も長い名前の長さを取得
    """

    len_longest_name = 0
    for name, _ in item_list:
        if len(name) > len_longest_name:
            len_longest_name = len(name)

    return len_longest_name


def _remove_newline(
    value:str,
)->str:

    """
    文字列から改行を削除
    """

    return value.replace("\n", "").replace("\r", "")


def _normalize_newline(
    value:str,
)->str:

    """
    改行コードを LF に正規化
    """

    return value.replace("\r\n", "\n").replace("\r", "\n")


def _format_aligned_multiline(
    *,
    first_line_prefix:str,
    value:str,
)->str:

    """
    複数行の2行目以降を1行目の値開始位置に揃える
    """

    normalized_value = _normalize_newline(value)
    if "\n" not in normalized_value:
        return f"{first_line_prefix}{normalized_value}"

    lines = normalized_value.split("\n")
    # プレフィックスの表示幅に応じた空白を付与する（ANSI は考慮）
    prefix_display_width = _get_string_display_width(first_line_prefix)
    continuation_prefix = " " * prefix_display_width
    formatted_lines = [f"{first_line_prefix}{lines[0]}"]
    formatted_lines.extend(f"{continuation_prefix}{line}" for line in lines[1:])
    return "\n".join(formatted_lines)


def _clear_carriage_return_if_needed(
)->None:

    """
    前回がcount()の上書き表示だった場合、改行してクリア
    """

    runtime_state = _runtime_state()

    if not runtime_state.supports_carriage_return:
        return

    if _state._CARRIAGE_RETURN in runtime_state.prev_print:
        clean_space = _get_clean_space("")
        with _print_lock:
            print(f"\r{clean_space}\r", end="")


def _update_prev_print(
    value:str,
)->None:

    """
    前回の表示内容を更新
    """

    runtime_state = _runtime_state()
    runtime_state.prev_print = value


def _log_exception_info(
)->None:

    """
    現在の例外情報をログに記録
    """

    exc_type, exc_value, exc_tb = sys.exc_info()

    if exc_type is None:
        return

    item_prefix = _get_tree_item_prefix()
    runtime_state = _runtime_state()
    error_color = (
        _LEVEL_COLORS.get(int(_state.LogLevel.ERROR), "")
        if runtime_state.color_enabled
        else ""
    )

    exception_body = f"Exception: {exc_type.__name__}: {exc_value}"
    if error_color:
        now_print = f"{item_prefix}{error_color}{exception_body}{_RESET}"
    else:
        now_print = f"{item_prefix}{exception_body}"

    _print(now_print)

    tb_lines = traceback.format_tb(exc_tb)
    for line in tb_lines:
        for subline in line.strip().split("\n"):
            if subline:
                traceback_body = f"  {subline}"
                if error_color:
                    formatted_line = f"{item_prefix}{error_color}{traceback_body}{_RESET}"
                else:
                    formatted_line = f"{item_prefix}{traceback_body}"
                _print(formatted_line)