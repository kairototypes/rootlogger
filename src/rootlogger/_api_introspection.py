import importlib.util
import inspect
import os
import sys
from typing import Callable, Optional

from . import _helpers
from ._api_levels import error, info, warning
from ._api_structure import begin_scope, end_scope, val


def _log_frame_args(frame) -> None:
    item_list = _helpers._get_frame_argument_items(frame)
    formatted_items = [
        _helpers._format_show_argument_item(name, value)
        for name, value in item_list
    ]
    len_longest_name = _helpers._get_length_of_longest_name(formatted_items)
    for i, (name, value) in enumerate(formatted_items):
        space = " " * (len_longest_name - len(name))
        val(f"args[{i}] {name}{space}", value)


def defines(
)->None:

    begin_scope()

    current_frame = inspect.currentframe()
    if current_frame is None or current_frame.f_back is None:
        end_scope()
        return

    globals_dict = current_frame.f_back.f_globals

    item_list = list(globals_dict.copy().items())

    item_list_2 = []
    for name, value in item_list:
        if not name.startswith("_"):
            if name not in ("klogger", "rootlogger"):
                if name.isupper():
                    item_list_2.append((name, value))
    item_list = item_list_2

    len_longest_name = _helpers._get_length_of_longest_name(item_list)

    for name, value in item_list:
        space = " " * (len_longest_name - len(name))
        val(f"{name}{space}", f"{value}")

    end_scope()


def variables(
)->None:

    begin_scope()

    current_frame = inspect.currentframe()
    if current_frame is None or current_frame.f_back is None:
        end_scope()
        return

    caller_globals = current_frame.f_back.f_globals
    item_list = []
    for name, value in caller_globals.items():
        if name.startswith("_"):
            continue
        if name in ("klogger", "rootlogger"):
            continue
        if name.isupper():
            continue
        if inspect.ismodule(value):
            continue
        if inspect.isfunction(value):
            continue
        if inspect.isclass(value):
            continue

        item_list.append((name, value))

    len_longest_name = _helpers._get_length_of_longest_name(item_list)

    for name, value in item_list:
        space = " " * (len_longest_name - len(name))
        val(f"{name}{space}", f"{value}")

    end_scope()


def functions(
)->None:

    begin_scope()

    try:
        current_frame = inspect.currentframe()

        if current_frame is None or current_frame.f_back is None:
            warning("呼び出し元フレームの取得に失敗しました。")
            return

        caller_info = inspect.getframeinfo(current_frame.f_back)
        filepath = caller_info.filename
        info(f"filepath : {filepath}")

        module_name = os.path.basename(filepath).replace(".py", "")
        spec = importlib.util.spec_from_file_location(module_name, filepath)
        if spec is None or spec.loader is None:
            error(f"エラー: ファイル {filepath} をモジュールとしてロードできません。")
            return

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

        class_method_list = []
        function_list = []
        for name, obj in inspect.getmembers(module):
            if name.startswith("_"):
                continue

            if inspect.isclass(obj) and inspect.getmodule(obj) == module:
                for method_name, method_obj in inspect.getmembers(obj):
                    if method_name.startswith("_"):
                        continue
                    if inspect.isfunction(method_obj) or inspect.ismethod(method_obj):
                        class_method_list.append(f"{name}.{method_name}()")

            if inspect.isfunction(obj) and inspect.getmodule(obj) == module:
                function_list.append(f"{name}()")

        function_list.sort()
        class_method_list.sort()

        for funcname in (function_list + class_method_list):
            info(f"{funcname}")
    except Exception as exc:
        error(f"functions() の実行中に失敗しました: {exc}", exc_info=True)
    finally:
        end_scope()
