# Changelog

## 0.6.4

- Updated the package author and GitHub links to kairototypes.

## 0.6.3

- Added `name` option to the scope decorator: `@rl.scope(name="...")` now uses the explicit scope header name.
- Kept default behavior unchanged when `name` is not provided (function name is inferred as before).
- Clarified decorator-only behavior by rejecting `with rl.scope(name=...)` and guiding explicit naming to `begin_scope(name=...)`.
- Added regression tests for custom decorator scope names and default-name fallback.
- Updated English/Japanese README and `help()` output with the new decorator option.

## 0.6.0

- Updated scope header formatting by root log level.
- At `DEBUG`, headers keep `relative/path.py:line - name`.
- At `INFO` or higher, headers now show `name` only.
- Applied consistently to `begin_scope(...)`, `with rl.scope():`, `@rl.scope`, and `with_line=True` headers.
- Added regression tests for all scope entry paths and updated README documentation.

## 0.5.13

- Removed `suffix` and `surfix` parameters from `line()`; the API is now `line(*, level=...)`.
- Updated helper/documentation usage for labeled separators to `line()` + `info("...")`.
- Added `configure(multiline_keep_alignment=...)` (default `True`) to preserve and align multiline output.
- `info()` / `debug()` / `warning()` / `error()` / `critical()` / `val()` / `to()` / `table()` now keep newline alignment when multiline mode is enabled.
- `to()` now uses `configure(to_symbol=...)` for the first-line key-value separator while keeping the transition arrow fixed as `->`.

## 0.5.12

- Removed `unit` and `symbol` parameters from `val()`.
- Removed `symbol` parameter from `table()`.
- Added `configure(val_symbol=...)` to control the `val()` / `table()` separator globally.
- Added `configure(to_symbol=...)` to control the key-value separator used by `to()` (default remains `:`).

## 0.5.11

- Changed scope header format to `relative/path.py:line - name` for both `begin_scope()` and `scope()`.
- The relative path is now computed from the file where `begin_root()` / `root()` was called.
- Explicit `name=` values are also prefixed with the same location format.
- `begin_scope()` / `scope()` now raise `RuntimeError` if called without an active `begin_root()` / `root()`.
- Added regression tests for direct `begin_scope`, context-manager `scope`, decorator `scope`, and `with_line=True` header output.

## 0.5.10

- Restored public API name from `func()` back to `scope()` and removed `func` from exports.
- `@rl.scope` and `@rl.scope()` now always log function arguments.
- `with rl.scope()` never logs function arguments.
- Removed `show_args` and `show_args_level` parameters from `scope()`.
- Moved decorator argument level control to `configure(show_args_level=LogLevel.*)`.

## 0.5.9

- Removed `show_args` parameter from `begin_scope()`.
- Removed `symbol` parameter from `begin_scope()`.
- Removed positional `name` argument from `func()`.
- `with rl.func("...")` now raises `TypeError`; use `with rl.func()` for inferred names or `begin_scope(name=...)` for explicit names.

## 0.5.8

- Renamed `scope()` to `func()` and removed `scope` from the public API exports.
- Changed `@rl.func` default behavior: `show_args=True` by default for decorator usage.
- Kept context-manager default unchanged: `with rl.func()` does not show arguments unless `show_args=True` is specified.
- Added decorator-only `show_args_level` (default `LogLevel.DEBUG`) so argument lines can be classified as a configurable log level.
- Kept `begin_scope(show_args=True)` argument logging behavior unchanged.

## 0.5.4

- Renamed `funcname` parameter of `begin_root()` and `root()` to `name`.
- Merged `filename`, `classname`, and `funcname` parameters of `begin_scope()` and `scope()` into a single `name` parameter. When `name=""` (default), the display name is auto-detected from the caller's filename, classname, and function name as before. When `name` is given explicitly, it is used as-is with no further auto-detection. The `classname` parameter of `scope()` is removed.

## 0.5.3

- Removed ANSI color highlight for elapsed time in `end_scope()` (previously `>= 5s` → yellow, `>= 30s` → red).
- Fixed `with rl.root()` incorrectly resolving the scope name from `_RootContext`'s own stack frame; the caller's filename is now passed explicitly so the default name `root()` is used correctly.

## 0.5.2

- Fixed `IndexError` when calling `rl.to()` / `rl.val()` inside `threading.Thread` without an active `rl.root()` context — rootlogger now falls back to the default alignment width gracefully.
- Added `rl.copy_logging_context()` to explicitly propagate the parent thread's logging state (scope nesting and alignment) to child threads via `contextvars.copy_context()`.
- Removed `show_root` parameter from `begin_root()` and `root()` — the root scope is now always rendered in the tree.
- Default root scope name changed from `main()` to `root()`.
- Renamed `scope()` first argument from `func_or_name` to `funcname` for consistency.

## 0.4.0

- `help()` now renders inside the active log tree instead of as a raw multiline text block.
- Added regression coverage for tree-style `help()` output.
- Refined boxed-header output assertions to match the current tree end marker behavior.

## 0.3.0

- Added `show_root` to `begin_root()` so the implicit top-level `main()` scope can be shown or hidden as needed.
- Hidden-root mode is now the default, so tree output starts at the first real user scope.
- Top-level `info()` / `val()` / progress output before the first visible scope no longer shows orphan tree markers.

## 0.2.0

- Added built-in sound hooks to rootlogger lifecycle.
- Mapped START sound to `begin_root()` and SUCCESS sound to `end_root()`.
- Added ERROR sound playback on error-level logging APIs.
- Added `enable_sound` option to `begin_root()` to disable all sounds.
- Added runtime tests for sound hook behavior and sound disable mode.

## 0.1.0

- Runtime state refactor to context-aware model.
- Core API split into focused internal modules.
- Async support added to exception decorator.
- Non-TTY-safe progress output behavior added.
- Initial test suite for runtime, output, and decorator behavior.
- Added README, migration guide, packaging metadata, and license.
