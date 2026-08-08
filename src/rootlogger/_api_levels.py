from . import _helpers
from ._api_shared import runtime_state
from ._state import LogLevel
from typing import Any


def debug(
    *values: Any,
)->None:

    runtime_state_obj = runtime_state()
    if runtime_state_obj.log_level <= LogLevel.DEBUG:
        _helpers._log_with_level(LogLevel.DEBUG, *values)


def info(
    *values: Any,
)->None:

    runtime_state_obj = runtime_state()
    if runtime_state_obj.log_level <= LogLevel.INFO:
        _helpers._log_with_level(LogLevel.INFO, *values)


def warning(
    *values: Any,
)->None:

    runtime_state_obj = runtime_state()
    if runtime_state_obj.log_level <= LogLevel.WARNING:
        _helpers._log_with_level(LogLevel.WARNING, *values)


def error(
    *values: Any,
    exc_info:bool=False,
)->None:

    runtime_state_obj = runtime_state()
    if runtime_state_obj.log_level <= LogLevel.ERROR:
        _helpers._log_with_level(LogLevel.ERROR, *values)
        _helpers._play_sound_error()
        if exc_info:
            _helpers._log_exception_info()


def critical(
    *values: Any,
    exc_info:bool=False,
)->None:

    runtime_state_obj = runtime_state()
    if runtime_state_obj.log_level <= LogLevel.CRITICAL:
        _helpers._log_with_level(LogLevel.CRITICAL, *values)
        _helpers._play_sound_error()
        if exc_info:
            _helpers._log_exception_info()


def exception(
    *values: Any,
)->None:

    runtime_state_obj = runtime_state()
    if runtime_state_obj.log_level <= LogLevel.ERROR:
        _helpers._log_with_level(LogLevel.ERROR, *values)
        _helpers._play_sound_error()
        _helpers._log_exception_info()


def set_log_level(
    level:LogLevel,
)->None:

    runtime_state_obj = runtime_state()
    runtime_state_obj.log_level = level


def get_log_level(
)->LogLevel:

    runtime_state_obj = runtime_state()
    return runtime_state_obj.log_level
