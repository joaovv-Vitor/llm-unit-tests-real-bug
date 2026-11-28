"""
Unit tests for tqdm._main CLI interface.

Tests cover:
- version (-v/--version) and help (-h/--help) flags
- stdin -> stdout passthrough (newline delimiter, custom delimiter, byte mode)
- option parsing and type casting
- error handling for invalid options / values
- posix_pipe behavior via CLI
"""

import io
import sys
import logging
from contextlib import contextmanager

import pytest
from tqdm import main as tqdm_main
from tqdm import _main as tqdm__main


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class FakeStdin:
    """Simple file-like object with `read(size)` and iteration support."""

    def __init__(self, data):
        self._buf = io.StringIO(data)

    def read(self, size=-1):
        return self._buf.read(size)

    def __iter__(self):
        return iter(self._buf)

    def __next__(self):
        return next(self._buf)


@contextmanager
def cli(argv, stdin_data="", stderr_target=None):
    """
    Run tqdm cli (`main`) with given argv and stdin, capturing stdout/stderr.

    Yields an object exposing `.stdout`, `.stderr_fp`, `.exception`.
    """
    old_argv = sys.argv
    old_stdin = sys.stdin
    old_stdout = sys.stdout

    out = io.StringIO()
    err_fp = stderr_target if stderr_target is not None else io.StringIO()
    sys.stdin = FakeStdin(stdin_data)
    sys.stdout = out
    sys.argv = ["tqdm"] + list(argv)

    holder = type("Holder", (), {})()
    holder.stdout = out
    holder.stderr_fp = err_fp
    holder.exception = None
    try:
        try:
            tqdm_main(fp=err_fp)
        except SystemExit as e:
            holder.exception = e
        except BaseException as e:  # noqa: BLE001
            holder.exception = e
        yield holder
    finally:
        sys.argv = old_argv
        sys.stdin = old_stdin
        sys.stdout = old_stdout


# ---------------------------------------------------------------------------
# version / help
# ---------------------------------------------------------------------------

class TestVersionAndHelp:
    def test_version_short(self):
        with cli(["-v"]) as r:
            assert isinstance(r.exception, SystemExit)
            assert r.exception.code == 0
            from tqdm import __version__
            assert r.stdout.getvalue() == __version__ + "\n"

    def test_version_long(self):
        with cli(["--version"]) as r:
            assert isinstance(r.exception, SystemExit)
            assert r.exception.code == 0
            from tqdm import __version__
            assert r.stdout.getvalue() == __version__ + "\n"

    def test_help_short(self):
        with cli(["-h"]) as r:
            assert isinstance(r.exception, SystemExit)
            assert r.exception.code == 0
            text = r.stdout.getvalue()
            assert "Usage:" in text
            assert "--help" in text
            assert "--version" in text

    def test_help_long(self):
        with cli(["--help"]) as r:
            assert isinstance(r.exception, SystemExit)
            assert r.exception.code == 0
            assert "Usage:" in r.stdout.getvalue()

    def test_help_lists_parseable_options(self):
        """Help output should show --opt=<opt> style options."""
        with cli(["--help"]) as r:
            text = r.stdout.getvalue()
        # Some known tqdm options should appear in a parseable form
        assert "--desc=<desc>" in text
        assert "--total=<total>" in text

    def test_help_excludes_unsupported(self):
        """Unsupported options should not appear in help."""
        with cli(["--help"]) as r:
            text = r.stdout.getvalue()
        for bad in ("iterable", "gui"):
            assert "--{}=<".format(bad) not in text
        # 'out' and 'file' are also in UNSUPPORTED_OPTS
        assert "--out=<" not in text
        assert "--file=<" not in text


# ---------------------------------------------------------------------------
# stdin passthrough (default delimiter = "\n")
# ---------------------------------------------------------------------------

class TestPassthrough:
    def test_simple_passthrough(self):
        data = "line1\nline2\nline3\n"
        with cli([], stdin_data=data) as r:
            assert r.exception is None
            assert r.stdout.getvalue() == data

    def test_empty_stdin(self):
        with cli([], stdin_data="") as r:
            assert r.exception is None
            assert r.stdout.getvalue() == ""

    def test_no_trailing_newline(self):
        data = "abc"
        with cli([], stdin_data=data) as r:
            assert r.exception is None
            assert r.stdout.getvalue() == data

    def test_single_line(self):
        with cli([], stdin_data="hello\n") as r:
            assert r.stdout.getvalue() == "hello\n"


# ---------------------------------------------------------------------------
# custom newline-delimited content
# ---------------------------------------------------------------------------

class TestCustomDelim:
    def test_custom_delim(self):
        # Use ';' as delimiter
        data = "a;b;c;"
        with cli(["--delim=;"], stdin_data=data) as r:
            assert r.exception is None
            assert r.stdout.getvalue() == data

    def test_custom_delim_no_trailing(self):
        data = "x,y,z"
        with cli(["--delim=,"], stdin_data=data) as r:
            assert r.exception is None
            assert r.stdout.getvalue() == data

    def test_bytes_mode_passthrough(self):
        data = "hello world"
        with cli(["--bytes"], stdin_data=data) as r:
            assert r.exception is None
            assert r.stdout.getvalue() == data


# ---------------------------------------------------------------------------
# options that should not affect output
# ---------------------------------------------------------------------------

class TestCosmeticOptions:
    @pytest.mark.parametrize("argv", [
        ["--total=3"],
        ["--desc=working"],
        ["--unit=items"],
        ["--ncols=80"],
        ["--mininterval=0.1"],
        ["--ascii"],
        ["--nobar"],
        ["--unit_scale"],
        ["--disable"],
        ["--desc=t", "--total=3"],
    ])
    def test_cosmetic_opts_preserve_stdout(self, argv):
        data = "a\nb\nc\n"
        with cli(argv, stdin_data=data) as r:
            assert r.exception is None
            assert r.stdout.getvalue() == data

    def test_disable_outputs_only_data(self):
        data = "one\ntwo\n"
        with cli(["--disable"], stdin_data=data) as r:
            assert r.stdout.getvalue() == data


# ---------------------------------------------------------------------------
# error handling
# ---------------------------------------------------------------------------

class TestErrorHandling:
    def test_unknown_option_raises_key_error(self):
        with cli(["--not_a_real_option=1"]) as r:
            assert isinstance(r.exception, Exception)
            # Error message written to fp (stderr)
            err = r.stderr_fp.getvalue()
            assert "Error:" in err
            assert "Usage:" in err

    def test_invalid_bool_value(self):
        with cli(["--ascii=maybe"]) as r:
            assert isinstance(r.exception, Exception)
            err = r.stderr_fp.getvalue()
            assert "Error:" in err

    def test_invalid_int_value(self):
        with cli(["--total=notanint"]) as r:
            assert isinstance(r.exception, Exception)
            err = r.stderr_fp.getvalue()
            assert "Error:" in err

    def test_invalid_value_reports_usage(self):
        with cli(["--total=xyz"]) as r:
            assert isinstance(r.exception, Exception)
            assert "tqdm [--help | options]" in r.stderr_fp.getvalue()


# ---------------------------------------------------------------------------
# cast() unit tests
# ---------------------------------------------------------------------------

class TestCast:
    def test_cast_bool_true(self):
        assert tqdm__main.cast("True", "bool") is True

    def test_cast_bool_false(self):
        assert tqdm__main.cast("False", "bool") is False

    def test_cast_bool_empty_is_true(self):
        assert tqdm__main.cast("", "bool") is True

    def test_cast_bool_invalid(self):
        with pytest.raises(tqdm__main.TqdmTypeError):
            tqdm__main.cast("yes", "bool")

    def test_cast_int(self):
        assert tqdm__main.cast("42", "int") == 42

    def test_cast_float(self):
        assert tqdm__main.cast("3.14", "float") == pytest.approx(3.14)

    def test_cast_str(self):
        assert tqdm__main.cast("hello", "str") == "hello"

    def test_cast_chr(self):
        assert tqdm__main.cast("X", "chr") == "X"

    def test_cast_or_int_first(self):
        assert tqdm__main.cast("7", "int or float") == 7

    def test_cast_or_fallback(self):
        assert tqdm__main.cast("2.5", "int or float") == pytest.approx(2.5)

    def test_cast_or_all_fail(self):
        with pytest.raises(tqdm__main.TqdmTypeError):
            tqdm__main.cast("xyz", "int or float")


# ---------------------------------------------------------------------------
# posix_pipe unit tests
# ---------------------------------------------------------------------------

class TestPosixPipe:
    def test_posix_pipe_basic(self):
        fin = io.StringIO("a\nb\nc")
        fout = io.StringIO()
        counts = []
        tqdm__main.posix_pipe(fin, fout, "\n", 256, counts.append)
        assert fout.getvalue() == "a\nb\nc"
        # 2 delimiters in stream + 1 leftover chunk counted as 1 + newlines in buf
        assert sum(counts) >= 2

    def test_posix_pipe_no_delim(self):
        fin = io.StringIO("abcdef")
        fout = io.StringIO()
        lengths = []
        tqdm__main.posix_pipe(fin, fout, "", 2, lengths.append)
        assert fout.getvalue() == "abcdef"
        # Each chunk read of size 2 -> 3 chunks
        assert lengths == [2, 2, 2]

    def test_posix_pipe_custom_delim(self):
        fin = io.StringIO("a;b;c")
        fout = io.StringIO()
        counts = []
        tqdm__main.posix_pipe(fin, fout, ";", 256, counts.append)
        assert fout.getvalue() == "a;b;c"
        assert sum(counts) >= 2

    def test_posix_pipe_empty(self):
        fin = io.StringIO("")
        fout = io.StringIO()
        counts = []
        tqdm__main.posix_pipe(fin, fout, "\n", 256, counts.append)
        assert fout.getvalue() == ""
        assert counts == []


# ---------------------------------------------------------------------------
# argv / log option handling
# ---------------------------------------------------------------------------

class TestLogOption:
    def test_log_option_removed_before_tqdm(self):
        data = "a\nb\n"
        with cli(["--log=WARNING"], stdin_data=data) as r:
            assert r.exception is None
            assert r.stdout.getvalue() == data

    def test_log_option_does_not_break_passthrough(self):
        data = "x\ny\n"
        with cli(["--log=DEBUG", "--desc=test"], stdin_data=data) as r:
            assert r.exception is None
            assert r.stdout.getvalue() == data
