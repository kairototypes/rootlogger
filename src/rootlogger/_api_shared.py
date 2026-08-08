import ast
import inspect
from functools import lru_cache

from . import _state


_VALUE_NOT_PROVIDED = object()


@lru_cache(maxsize=512)
def _infer_title_from_source(
    source_for_parse:str,
)->str:

    try:
        module_ast = ast.parse(source_for_parse)

        for node in ast.walk(module_ast):
            if not isinstance(node, ast.Call):
                continue

            is_val_call = (
                isinstance(node.func, ast.Name) and node.func.id == "val"
            ) or (
                isinstance(node.func, ast.Attribute) and node.func.attr == "val"
            )
            if not is_val_call or len(node.args) == 0:
                continue

            first_arg = node.args[0]
            if isinstance(first_arg, ast.Name):
                return first_arg.id

            segment = ast.get_source_segment(source_for_parse, first_arg)
            if segment:
                return segment.strip()
    except (SyntaxError, ValueError):
        return ""

    return ""


def runtime_state(
)->_state.RuntimeState:

    """
    実行時状態を取得
    """

    return _state.get_runtime_state()


def infer_val_title_from_caller(value_obj, default_title:str="value")->str:
    current_frame = inspect.currentframe()
    try:
        if current_frame is None or current_frame.f_back is None or current_frame.f_back.f_back is None:
            return default_title

        caller_frame = current_frame.f_back.f_back
        frame_info = inspect.getframeinfo(caller_frame, context=1)
        code_context = frame_info.code_context
        if code_context:
            source_line = code_context[0]
            source_for_parse = source_line.strip()
            inferred_title = _infer_title_from_source(source_for_parse)
            if inferred_title:
                return inferred_title

        for name, item in caller_frame.f_locals.items():
            if item is value_obj:
                return name

        same_value_names = []
        for name, item in caller_frame.f_locals.items():
            try:
                if item == value_obj:
                    same_value_names.append(name)
            except Exception:
                continue
        if len(same_value_names) == 1:
            return same_value_names[0]

        return default_title
    except Exception:
        return default_title
    finally:
        del current_frame
