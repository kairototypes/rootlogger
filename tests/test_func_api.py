import rootlogger as rl
import pytest


def test_public_api_exposes_scope_only() -> None:
    assert hasattr(rl, "scope")
    assert not hasattr(rl, "func")


def test_scope_decorator_default_show_args_is_true_for_bare_decorator(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.DEBUG):

        @rl.scope
        def target(alpha: int, beta: int = 2) -> None:
            rl.info("body")

        target(1, beta=3)

    out = capsys.readouterr().out
    assert "args[0] alpha" in out
    assert "args[1] beta" in out


def test_scope_decorator_default_show_args_is_true_for_parenthesized_decorator(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.DEBUG):

        @rl.scope()
        def target(alpha: int) -> None:
            rl.info("body")

        target(10)

    out = capsys.readouterr().out
    assert "args[0] alpha" in out


def test_scope_decorator_args_are_visible_at_info_by_default(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):

        @rl.scope
        def target(alpha: int) -> None:
            rl.info("body")

        target(7)

    out = capsys.readouterr().out
    assert "body" in out
    assert "args[0] alpha" not in out


def test_scope_decorator_show_args_can_be_disabled(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.DEBUG):

        @rl.scope(show_args=False)
        def target(alpha: int) -> None:
            rl.info("body")

        target(7)

    out = capsys.readouterr().out
    assert "body" in out
    assert "args[0] alpha" not in out


def test_scope_decorator_show_args_can_be_enabled_explicitly(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.DEBUG):

        @rl.scope(show_args=True)
        def target(alpha: int) -> None:
            rl.info("body")

        target(7)

    out = capsys.readouterr().out
    assert "args[0] alpha" in out


def test_scope_decorator_show_args_level_is_configurable_via_configure(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.configure(show_args_level=rl.LogLevel.DEBUG)

        @rl.scope
        def target(alpha: int) -> None:
            rl.info("body")

        target(7)
        rl.configure()

    out = capsys.readouterr().out
    assert "args[0] alpha" not in out


def test_scope_decorator_show_args_level_can_override_per_decorator(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):

        @rl.scope(show_args_level=rl.LogLevel.DEBUG)
        def hidden_args(alpha: int) -> None:
            rl.info("hidden")

        @rl.scope(show_args_level=rl.LogLevel.INFO)
        def visible_args(beta: int) -> None:
            rl.info("visible")

        hidden_args(1)
        visible_args(2)

    out = capsys.readouterr().out
    assert "hidden" in out
    assert "visible" in out
    assert "args[0] alpha" not in out
    assert "args[0] beta" in out


def test_scope_context_manager_default_show_args_is_false(capsys) -> None:
    def caller(alpha: int) -> None:
        with rl.scope():
            rl.info("inside")
            _ = alpha

    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.DEBUG):
        caller(5)

    out = capsys.readouterr().out
    assert "inside" in out
    assert "args[0] alpha" not in out


def test_scope_header_keeps_file_and_line_at_debug_for_begin_scope(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.DEBUG):
        rl.begin_scope(name="scope_header_debug_explicit_name")
        rl.end_scope()

    out = capsys.readouterr().out
    header_line = next(line for line in out.splitlines() if "scope_header_debug_explicit_name" in line)
    assert ".py:" in header_line
    assert " - scope_header_debug_explicit_name" in header_line


def test_scope_header_hides_file_and_line_at_info_for_begin_scope(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.begin_scope(name="scope_header_info_explicit_name")
        rl.end_scope()

    out = capsys.readouterr().out
    header_line = next(line for line in out.splitlines() if "scope_header_info_explicit_name" in line)
    assert ".py:" not in header_line
    assert " - scope_header_info_explicit_name" not in header_line
    assert header_line.rstrip().endswith("scope_header_info_explicit_name")


def test_scope_header_hides_file_and_line_at_info_for_scope_context_manager(capsys) -> None:
    def context_scope_header_info_caller() -> None:
        with rl.scope():
            rl.info("inside")

    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        context_scope_header_info_caller()

    out = capsys.readouterr().out
    header_line = next(line for line in out.splitlines() if "context_scope_header_info_caller()" in line)
    assert ".py:" not in header_line
    assert " - context_scope_header_info_caller()" not in header_line


def test_scope_header_hides_file_and_line_at_info_for_scope_decorator(capsys) -> None:
    @rl.scope
    def decorator_scope_header_info_target() -> None:
        rl.info("inside")

    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        decorator_scope_header_info_target()

    out = capsys.readouterr().out
    header_line = next(line for line in out.splitlines() if "decorator_scope_header_info_target()" in line)
    assert ".py:" not in header_line
    assert " - decorator_scope_header_info_target()" not in header_line


def test_scope_decorator_name_override_uses_explicit_header_name(capsys) -> None:
    @rl.scope(name="test")
    def decorator_scope_name_override_target() -> None:
        rl.info("inside")

    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        decorator_scope_name_override_target()

    out = capsys.readouterr().out
    header_line = next(line for line in out.splitlines() if "test" in line)
    assert "decorator_scope_name_override_target()" not in header_line
    assert header_line.rstrip().endswith("test")


def test_scope_decorator_without_name_keeps_inferred_function_name(capsys) -> None:
    @rl.scope()
    def decorator_scope_name_default_target() -> None:
        rl.info("inside")

    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        decorator_scope_name_default_target()

    out = capsys.readouterr().out
    header_line = next(line for line in out.splitlines() if "decorator_scope_name_default_target()" in line)
    assert header_line.rstrip().endswith("decorator_scope_name_default_target()")


def test_scope_header_hides_file_and_line_at_info_for_with_line(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.begin_scope(name="scope_header_info_with_line_name", with_line=True)
        rl.end_scope()

    out = capsys.readouterr().out
    header_line = next(line for line in out.splitlines() if "scope_header_info_with_line_name" in line)
    assert ".py:" not in header_line
    assert " - scope_header_info_with_line_name" not in header_line


def test_scope_context_manager_positional_name_is_rejected() -> None:
    with pytest.raises(TypeError, match="no longer accepts a positional name argument"):
        rl.scope("my_task()")


def test_scope_context_manager_name_kwarg_is_rejected() -> None:
    with pytest.raises(TypeError, match="decorator usage"):
        with rl.scope(name="my_task"):
            pass


def test_scope_context_manager_show_args_kwargs_are_rejected() -> None:
    with pytest.raises(TypeError, match="decorator usage"):
        with rl.scope(show_args=False):
            pass

    with pytest.raises(TypeError, match="decorator usage"):
        with rl.scope(show_args_level=rl.LogLevel.INFO):
            pass


def test_scope_show_args_level_type_validation() -> None:
    with pytest.raises(TypeError, match="show_args_level must be a LogLevel"):
        rl.scope(show_args_level="INFO")


def test_val_rejects_removed_unit_kwarg() -> None:
    with pytest.raises(TypeError, match="unexpected keyword argument 'unit'"):
        rl.val("latency", 12.3, unit="ms")  # type: ignore[call-arg]


def test_val_rejects_removed_symbol_kwarg() -> None:
    with pytest.raises(TypeError, match="unexpected keyword argument 'symbol'"):
        rl.val("latency", 12.3, symbol="=")  # type: ignore[call-arg]


def test_table_rejects_removed_symbol_kwarg() -> None:
    with pytest.raises(TypeError, match="unexpected keyword argument 'symbol'"):
        rl.table({"k": 1}, symbol="=")  # type: ignore[call-arg]


def test_line_rejects_removed_suffix_kwarg() -> None:
    with pytest.raises(TypeError, match="unexpected keyword argument 'suffix'"):
        rl.line(suffix=" section")  # type: ignore[call-arg]


def test_line_rejects_removed_surfix_kwarg() -> None:
    with pytest.raises(TypeError, match="unexpected keyword argument 'surfix'"):
        rl.line(surfix=" section")  # type: ignore[call-arg]


def test_line_rejects_positional_text_argument() -> None:
    with pytest.raises(TypeError, match="takes 0 positional arguments"):
        rl.line(" section")  # type: ignore[arg-type]


def test_configure_val_symbol_applies_to_val_and_resets_with_configure(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.configure(val_symbol="=")
        rl.val("x", 1)
        rl.configure()
        rl.val("y", 2)

    out = capsys.readouterr().out
    lines = out.splitlines()
    assert any(("x" in line) and (" = 1" in line) for line in lines)
    assert any(("y" in line) and (" : 2" in line) for line in lines)


def test_to_output_keeps_colon_and_arrow_even_if_val_symbol_is_changed(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.configure(val_symbol="=")
        rl.to("status", "queued", "done")
        rl.configure()

    out = capsys.readouterr().out
    lines = out.splitlines()
    assert any(("status" in line) and (" : queued" in line) for line in lines)
    assert any(" -> done" in line for line in lines)


def test_configure_to_symbol_applies_to_to_and_resets_with_configure(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.configure(to_symbol="=>")
        rl.to("status", "queued", "done")
        rl.configure()
        rl.to("state", "open", "closed")

    out = capsys.readouterr().out
    lines = out.splitlines()
    assert any(("status" in line) and (" => queued" in line) for line in lines)
    assert any(("state" in line) and (" : open" in line) for line in lines)
    assert any(" -> done" in line for line in lines)
    assert any(" -> closed" in line for line in lines)


def test_info_multiline_keeps_line_start_alignment(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.info("line1\nline2")

    out = capsys.readouterr().out
    lines = out.splitlines()
    line1 = next(line for line in lines if "line1" in line)
    line2 = next(line for line in lines if "line2" in line)
    assert line1.index("line1") == line2.index("line2")


def test_val_multiline_keeps_value_start_alignment(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.val("alpha", "first\nsecond")

    out = capsys.readouterr().out
    lines = out.splitlines()
    first_line = next(line for line in lines if "alpha" in line and "first" in line)
    second_line = next(line for line in lines if "second" in line)
    assert first_line.index("first") == second_line.index("second")


def test_to_multiline_keeps_value_start_alignment(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.to("status", "before1\nbefore2", "after1\nafter2")

    out = capsys.readouterr().out
    lines = out.splitlines()

    before1_line = next(line for line in lines if "status" in line and "before1" in line)
    before2_line = next(line for line in lines if "before2" in line)
    assert before1_line.index("before1") == before2_line.index("before2")

    after1_line = next(line for line in lines if "after1" in line)
    after2_line = next(line for line in lines if "after2" in line)
    assert after1_line.index("after1") == after2_line.index("after2")


def test_table_multiline_keeps_value_start_alignment(capsys) -> None:
    with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
        rl.table({"key": "v1\nv2"})

    out = capsys.readouterr().out
    lines = out.splitlines()
    first_line = next(line for line in lines if "key" in line and "v1" in line)
    second_line = next(line for line in lines if "v2" in line)
    assert first_line.index("v1") == second_line.index("v2")


def test_multiline_keep_alignment_can_be_disabled_with_configure(capsys) -> None:
    rl.configure(multiline_keep_alignment=False)
    try:
        with rl.root(save_log=False, enable_sound=False, log_level=rl.LogLevel.INFO):
            rl.info("ab\ncd")
            rl.val("k", "x\ny")
    finally:
        rl.configure()

    out = capsys.readouterr().out
    lines = out.splitlines()
    assert any("abcd" in line for line in lines)
    assert any(("k" in line) and ("xy" in line) for line in lines)
    assert not any(line.strip() == "cd" for line in lines)
    assert not any(line.strip() == "y" for line in lines)
