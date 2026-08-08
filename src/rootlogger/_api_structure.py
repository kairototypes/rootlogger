import os
import sys
import time
from typing import Any, Optional, overload

from . import _helpers, _state, _thread_inherit
from ._api_levels import error
from ._api_shared import _VALUE_NOT_PROVIDED, infer_val_title_from_caller, runtime_state
from ._state import LogLevel


@overload
def val(
    title_or_value: Any,
    value: Any,
    *,
    level:LogLevel=LogLevel.INFO,
)->None:
    ...


@overload
def val(
    title_or_value: Any,
    value: object=_VALUE_NOT_PROVIDED,
    *,
    level:LogLevel=LogLevel.INFO,
)->None:
    ...


def val(
    title_or_value: Any=_VALUE_NOT_PROVIDED,
    value: Any=_VALUE_NOT_PROVIDED,
    *,
    level:LogLevel=LogLevel.INFO,
)->None:

    if title_or_value is _VALUE_NOT_PROVIDED:
        raise TypeError("val() missing required argument")

    if value is _VALUE_NOT_PROVIDED:
        value = title_or_value
        resolved_title = infer_val_title_from_caller(value)
    else:
        resolved_title = title_or_value

    resolved_title = str(resolved_title)
    resolved_title = _helpers._remove_newline(resolved_title)
    value = str(value)
    if _state._MULTILINE_KEEP_ALIGNMENT:
        value = _helpers._normalize_newline(value)
    else:
        value = _helpers._remove_newline(value)

    _helpers._clear_carriage_return_if_needed()

    runtime_state_obj = runtime_state()
    if runtime_state_obj.log_level <= level:
        title_ljust = _helpers._ljust(str(resolved_title))
        value_prefix = f"{title_ljust} {_state._VAL_SYMBOL} "
        message = _helpers._format_aligned_multiline(
            first_line_prefix=value_prefix,
            value=str(value),
        )
        _helpers._log_with_level(level, message)


def to(
    title: Any,
    value1: Any,
    value2: Any,
    *,
    level:LogLevel=LogLevel.INFO,
)->None:

    resolved_title = _helpers._remove_newline(str(title))
    if _state._MULTILINE_KEEP_ALIGNMENT:
        resolved_value1 = _helpers._normalize_newline(str(value1))
        resolved_value2 = _helpers._normalize_newline(str(value2))
    else:
        resolved_value1 = _helpers._remove_newline(str(value1))
        resolved_value2 = _helpers._remove_newline(str(value2))

    _helpers._clear_carriage_return_if_needed()

    runtime_state_obj = runtime_state()
    if runtime_state_obj.log_level <= level:
        first_line_prefix = f"{_helpers._ljust(resolved_title)} {_state._TO_SYMBOL} "
        first_message = _helpers._format_aligned_multiline(
            first_line_prefix=first_line_prefix,
            value=resolved_value1,
        )
        _helpers._log_with_level(level, first_message)

        second_line_prefix = f"{_helpers._ljust('')} {_state._TO_TRANSITION_SYMBOL} "
        second_message = _helpers._format_aligned_multiline(
            first_line_prefix=second_line_prefix,
            value=resolved_value2,
        )
        _helpers._log_with_level(level, second_message)


def nl(
)->None:

    runtime_state_obj = runtime_state()
    vertical_prefix = _helpers._get_tree_vertical_prefix()
    if vertical_prefix == "":
        _helpers._print("")
        return

    if runtime_state_obj.supports_carriage_return:
        _helpers._print(f"{_state._CARRIAGE_RETURN}{vertical_prefix}")
        return

    _helpers._print(vertical_prefix)


def line(
    *,
    level:LogLevel=LogLevel.INFO,
)->None:

    _helpers._clear_carriage_return_if_needed()

    runtime_state_obj = runtime_state()
    if runtime_state_obj.log_level <= level:
        item_prefix = _helpers._get_tree_item_prefix()
        now_print = f"{item_prefix}{_state._LINE}"
        _helpers._print(now_print)
        _helpers._update_prev_print(now_print)


def begin_root(
    name:str="",
    save_log:bool=True,
    dirpath_log:str="",
    with_line:bool=False,
    log_level:LogLevel=LogLevel.INFO,
    enable_sound:bool=True,
    color:Optional[bool]=None,
    _caller_filename:str="",
    _caller_filepath:str="",
    _caller_lineno:int=0,
)->str:

    _state.reset_runtime_state()
    runtime_state_obj = runtime_state()
    runtime_state_obj.log_level = log_level
    runtime_state_obj.supports_carriage_return = bool(getattr(sys.stdout, "isatty", lambda: False)())
    runtime_state_obj.enable_sound = enable_sound
    # color=None のときは TTY 検出時に自動で有効化
    runtime_state_obj.color_enabled = runtime_state_obj.supports_carriage_return if color is None else color

    filepath_log = ""

    if save_log:
        filepath_log = _helpers._create_logpath_with_datetime(dirpath_log)

        try:
            os.makedirs(os.path.dirname(filepath_log), exist_ok=True)
            runtime_state_obj.logfile = open(filepath_log, "w", encoding="UTF-8")
            _helpers._initialize_standard_logger(filepath_log, log_level)
        except Exception as exc:
            runtime_state_obj.logfile = None
            filepath_log = ""
            print(f"[WARNING] Failed to initialize log file output: {exc}")

    runtime_state_obj.hidden_root_depth = 0

    caller_filepath = _caller_filepath
    if "" == caller_filepath and "" != _caller_filename:
        caller_filepath = os.path.abspath(_caller_filename)
    if "" == caller_filepath:
        caller_filepath = _helpers._get_caller_filepath(depth=2)

    caller_lineno = _caller_lineno
    if caller_lineno <= 0:
        caller_lineno = _helpers._get_caller_lineno(depth=2)

    _helpers._set_root_scope_location(
        caller_filepath=caller_filepath,
        caller_lineno=caller_lineno,
    )

    if "" == name:
        name = _state._FUNCNAME_ALL_DEFAULT

    begin_scope(
        name=name,
        with_line=with_line,
        _caller_filepath=caller_filepath,
        _caller_lineno=caller_lineno,
    )

    _thread_inherit._install()
    _helpers._play_sound_start()

    return filepath_log


def end_root(
)->None:

    runtime_state_obj = runtime_state()

    if runtime_state_obj.hidden_root_depth == 0 and len(runtime_state_obj.time_start_stack) > 0:
        end_scope()
        runtime_state_obj = runtime_state()

    has_internal_error = False
    visible_time_start = max(0, len(runtime_state_obj.time_start_stack) - runtime_state_obj.hidden_root_depth)
    visible_len_ljust = max(0, len(runtime_state_obj.len_ljust_stack) - runtime_state_obj.hidden_root_depth)
    if visible_time_start > 0 or visible_len_ljust > 0:
        has_internal_error = True
        error(
            f"[INTERNAL ERROR] Stack not empty: time_start={visible_time_start}, len_ljust={visible_len_ljust}"
        )

    if not has_internal_error:
        _helpers._play_sound_success()

    _state.reset_runtime_state()


def begin_scope(
    *,
    name:str="",
    with_line:bool=False,
    _caller_filepath:str="",
    _caller_lineno:int=0,
)->None:

    time_start = time.perf_counter()

    runtime_state_obj = runtime_state()
    if "" == runtime_state_obj.root_base_dir:
        raise RuntimeError("begin_scope()/scope() requires begin_root() or root() first.")

    if "" == name:
        classname = _helpers._get_caller_classname(depth=2)
        funcname = _helpers._get_caller_funcname(depth=2)
        name = funcname
        if "" != classname:
            name = f"{classname}.{name}"

    caller_filepath = _caller_filepath if "" != _caller_filepath else _helpers._get_caller_filepath(depth=2)
    caller_lineno = _caller_lineno if _caller_lineno > 0 else _helpers._get_caller_lineno(depth=2)
    name = _helpers._format_scope_name(
        name,
        caller_filepath=caller_filepath,
        caller_lineno=caller_lineno,
    )

    visible_depth = max(0, len(runtime_state_obj.time_start_stack) - runtime_state_obj.hidden_root_depth)

    if with_line:
        top_prefix, symbol, bottom_prefix = _helpers._get_scope_header_prefixes()

        _helpers._print(f"{top_prefix}{_state._LINE}")
        now_print = f"{symbol}{name}"
        _helpers._print(now_print)
        _helpers._print(f"{bottom_prefix}{_state._LINE}")
    else:
        if visible_depth <= 0:
            symbol = f"{_state._TREE_SYMBOL_START}{_state._TREE_SYMBOL_SPACE}"
        else:
            symbol = (
                f"{runtime_state_obj.tree_vertical}{_state._TREE_SYMBOL_INSIDE}"
                f"{_state._TREE_SYMBOL_SPACE}{_state._TREE_SYMBOL_START}{_state._TREE_SYMBOL_SPACE}"
            )

        now_print = f"{symbol}{name}"
        _helpers._print(now_print)

    _helpers._update_prev_print(now_print)

    runtime_state_obj.len_ljust_stack.append(_state._INIT_LEN_LJUST)
    runtime_state_obj.time_start_stack.append(time_start)
    _helpers._set_vertical_line()


def end_scope(
)->None:

    runtime_state_obj = runtime_state()
    if len(runtime_state_obj.time_start_stack) == 0 or len(runtime_state_obj.len_ljust_stack) == 0:
        error("[INTERNAL ERROR] end_scope() called without matching begin_scope()")
        return

    time_end = time.perf_counter()
    time_start = runtime_state_obj.time_start_stack[-1]
    time_elapsed = _helpers._get_elapsed_string(time_start, time_end)

    _helpers._print(
        f"{runtime_state_obj.tree_vertical}{_state._TREE_SYMBOL_END}{_state._TREE_SYMBOL_SPACE}{str(time_elapsed)}"
    )

    del runtime_state_obj.len_ljust_stack[-1]
    del runtime_state_obj.time_start_stack[-1]
    _helpers._set_vertical_line()


def progress_start(
    prefix:str="",
    suffix:str="",
    *,
    surfix:Optional[str]=None,
)->None:

    if surfix is not None:
        suffix = surfix

    runtime_state_obj = runtime_state()
    runtime_state_obj.count_prefix = prefix
    runtime_state_obj.count_suffix = suffix


def progress_update(
    count1:int,
    count2:Optional[int]=None,
    *,
    newline:bool=False,
    is_end:bool=False,
)->None:

    runtime_state_obj = runtime_state()

    if is_end:
        end = _state._NEW_LINE
        write_to_file = True
    else:
        end = ""
        write_to_file = False

    if not runtime_state_obj.supports_carriage_return:
        end = _state._NEW_LINE
        write_to_file = True

    if newline:
        nl()

    item_prefix = _helpers._get_tree_item_prefix()
    prefix = f"{item_prefix}{_helpers._ljust(runtime_state_obj.count_prefix)} : "

    now_print = prefix + str(count1)
    if count2 is not None:
        now_print += " / " + str(count2)
    now_print += runtime_state_obj.count_suffix

    clean_space = _helpers._get_clean_space(now_print)

    if runtime_state_obj.supports_carriage_return:
        print_value = f"{_state._CARRIAGE_RETURN}{now_print}{clean_space}"
    else:
        print_value = now_print

    _helpers._print(print_value, end=end, write_to_file=write_to_file)

    if is_end:
        _helpers._update_prev_print(now_print)
    else:
        if runtime_state_obj.supports_carriage_return:
            _helpers._update_prev_print(f"{_state._CARRIAGE_RETURN}{now_print}")
        else:
            _helpers._update_prev_print(now_print)


def progress_end(
    count1:int,
    count2:Optional[int]=None,
)->None:

    progress_update(count1, count2, is_end=True)
    progress_start()
