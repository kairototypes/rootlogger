import asyncio
from functools import wraps
from typing import Callable, ParamSpec, TypeVar

from ._api_levels import critical, error, exception
from ._state import LogLevel


P = ParamSpec("P")
R = TypeVar("R")


def catch_exception(
    reraise:bool=True,
    level:LogLevel=LogLevel.ERROR,
)->Callable[[Callable[P, R]], Callable[P, R | None]]:

    """
    例外を自動的にログに記録するデコレータ
    """

    def decorator(func:Callable[P, R])->Callable[P, R | None]:
        if asyncio.iscoroutinefunction(func):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    if level == LogLevel.ERROR:
                        error(f"Exception in {func.__name__}(): {exc}", exc_info=True)
                    elif level == LogLevel.CRITICAL:
                        critical(f"Exception in {func.__name__}(): {exc}", exc_info=True)
                    else:
                        exception(f"Exception in {func.__name__}(): {exc}")

                    if reraise:
                        raise
                    return None

            return async_wrapper

        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                if level == LogLevel.ERROR:
                    error(f"Exception in {func.__name__}(): {exc}", exc_info=True)
                elif level == LogLevel.CRITICAL:
                    critical(f"Exception in {func.__name__}(): {exc}", exc_info=True)
                else:
                    exception(f"Exception in {func.__name__}(): {exc}")

                if reraise:
                    raise
                return None
        return wrapper
    return decorator
