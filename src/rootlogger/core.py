from . import _helpers, _state
from ._api_context import configure, copy_logging_context, progress, root, scope, table
from ._api_decorators import catch_exception
from ._api_introspection import defines, functions, variables
from ._api_levels import critical, debug, error, exception, get_log_level, info, set_log_level, warning
from ._api_structure import begin_root, begin_scope, end_root, end_scope, line, nl, progress_end, progress_start, progress_update, to, val
from ._state import LogLevel


__all__ = [
    "LogLevel",
    "begin_root",
    "begin_scope",
    "catch_exception",
    "configure",
    "copy_logging_context",
    "critical",
    "debug",
    "defines",
    "end_root",
    "end_scope",
    "error",
    "exception",
    "functions",
    "get_log_level",
    "help",
    "info",
    "line",
    "nl",
    "progress",
    "progress_end",
    "progress_start",
    "progress_update",
    "scope",
    "root",
    "set_log_level",
    "table",
    "to",
    "val",
    "variables",
    "warning",
]

def help(
)->None:

    """
    Display library usage in tree format.
    """

    help_sections = [
        (
            "Lifecycle (context manager recommended)",
            [
                "* Recommended: use 'with' statements for automatic management",
                "with rl.root(log_level=LogLevel.INFO) as log_path:",
                "    with rl.scope():",
                "        ...  # end_root / end_scope are called automatically",
                "",
                "> Manual (legacy style):",
                "begin_root() : initialize runtime (creates log file, sets log level)",
                "end_root()   : finalize runtime",
                "begin_scope() : start a scope (auto-measures elapsed time)",
                "end_scope()   : end a scope (prints elapsed time)",
                "",
                "begin_root options:",
                "  log_level=LogLevel.INFO : log level filter (DEBUG/INFO/WARNING/ERROR/CRITICAL)",

                "  color=None       : None=auto on TTY, True=always, False=disabled",
                "  save_log=True    : set False to skip log file creation",
            ],
        ),
        (
            "Scope decorator",
            [
                "@rl.scope                    : wrap a function with begin/end_scope",
                "@rl.scope(name='task')       : override scope header name",
                "@rl.scope(show_args=False)   : disable function argument logging",
                "@rl.scope(show_args_level=LogLevel.DEBUG): override argument log level per function",
                "@rl.scope(with_line=True)    : boxed header style",
                "* show_args/show_args_level are decorator-only (not supported in with rl.scope())",
                "* Default argument level is LogLevel.INFO",
                "* configure(show_args_level=...) changes the global default",
                "",
                "Example:",
                "  @rl.scope",
                "  def process(src, dest, dry_run=False):",
                "      rl.val('result', 'ok')",
            ],
        ),
        (
            "Log levels",
            [
                "debug()    : DEBUG level (dark gray log text when color enabled)",
                "info()     : INFO level (default color)",
                "warning()  : WARNING level (yellow log text)",
                "error()    : ERROR level (red log text) -- add exc_info=True for traceback",
                "critical() : CRITICAL level (magenta log text)",
                "exception(): log current exception as ERROR with traceback",
                "",
                "* Tree guide lines stay default color.",
                "* ANSI colors are applied when color=True or running in a TTY.",
            ],
        ),
        (
            "Value display",
            [
                "val(title, value)  : display as 'title : value' with auto-alignment",
                "val(value)         : infer title from source (heuristic)",
                "to(title, v1, v2)  : display as 'title : v1 -> v2' (transitions/moves)",
                "table(dict)        : display all dict entries (equivalent to multiple val() calls)",
                "* val/table symbols are controlled globally by configure(val_symbol=...)",
                "* to() key-value separator is controlled by configure(to_symbol=...)",
                "",
                "Examples:",
                "  rl.val('user', 'alice')",
                "  rl.to('path', 'src/a.txt', 'dst/a.txt')",
                "  rl.table({'user': 'alice', 'job_id': 42, 'mode': 'batch'})",
            ],
        ),
        (
            "Progress display",
            [
                "* Recommended: for item in rl.progress(iterable, prefix='done', suffix=' files'):",
                "    - automatically calls progress_start / update / end",
                "    - total is auto-detected when len() is available",
                "    - pass total=N explicitly for generators",
                "",
                "> Manual:",
                "  progress_start(prefix, suffix) : configure display",
                "  progress_update(n, total)      : update counter (overwrites in TTY)",
                "  progress_end(n, total)         : finalize with newline",
            ],
        ),
        (
            "Visual helpers",
            [
                "nl()           : newline with proper indentation",
                "line()         : 100-char separator line",
                "info('title')  : add a label line when needed",
            ],
        ),
        (
            "Log level control",
            [
                "set_log_level(LogLevel.WARNING) : show only WARNING and above",
                "get_log_level()                 : return current log level",
            ],
        ),
        (
            "Decorator",
            [
                "@catch_exception(reraise=False) : automatically log exceptions",
                "  - supports both sync and async functions",
                "  - reraise=True (default): re-raise after logging",
                "  - reraise=False         : log only, return None",
                "",
                "Example:",
                "  @rl.catch_exception(reraise=False)",
                "  def risky():",
                "      ...",
            ],
        ),
        (
            "Introspection",
            [
                "@rl.scope : auto-display function arguments",
                "defines()   : list constants (uppercase variables) in the caller's module",
                "variables() : list variables in the caller's module",
                "functions() : list functions and methods in the caller's file",
            ],
        ),
        (
            "Customize",
            [
                "configure(tree_start='>', tree_line_char='-', val_symbol='=', to_symbol='=>', ...)",
                "  - tree_start    : scope open symbol  (default: \u250c)",
                "  - tree_inside   : branch symbol      (default: \u251c)",
                "  - tree_vertical : vertical line      (default: \u2502)",
                "  - tree_line_char: horizontal char    (default: \u2500)",
                "  - tree_end      : scope close symbol (default: \u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500)",
                "  - show_args_level: @rl.scope args level (default: LogLevel.INFO)",
                "  - val_symbol   : val/table separator symbol (default: :)",
                "  - to_symbol    : to() key-value separator symbol (default: :)",
            ],
        ),
        (
            "Quick example (recommended style)",
            [
                "import rootlogger as rl",
                "",
                "with rl.root(log_level=rl.LogLevel.INFO):",
                "",
                "    @rl.scope",
                "    def process(src, dest, dry_run=False):",
                "        rl.table({'src': src, 'dest': dest})",
                "        for item in rl.progress(range(100), prefix='processed'):",
                "            pass",
                "",
                "    process('a.csv', 'b.csv')",
            ],
        ),
    ]

    def _emit_help_line(text:str)->None:
        _helpers._clear_carriage_return_if_needed()
        item_prefix = _helpers._get_tree_item_prefix()
        now_print = f"{item_prefix}{text}"
        _helpers._print(now_print)
        _helpers._update_prev_print(now_print)

    begin_scope(name="rootlogger::help()")
    _emit_help_line("rootlogger - hierarchical tree logger")

    for section_title, items in help_sections:
        nl()
        _emit_help_line(f"[{section_title}]")
        for item in items:
            _emit_help_line(item)

    end_scope()

