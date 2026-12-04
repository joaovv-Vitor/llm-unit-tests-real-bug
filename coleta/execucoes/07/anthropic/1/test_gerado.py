import io
import logging
import sys

import pytest

from tqdm import main
from tqdm._main import cast, posix_pipe, TqdmTypeError, TqdmKeyError


class FakeStdin(io.StringIO):
    """StringIO que também pode ser iterado por linhas."""


@pytest.fixture
def run_main(monkeypatch):
    """Executa main() com argv/stdin simulados e devolve (stdout, stderr)."""
    def _run(args, stdin_text=""):
        out = io.StringIO()
        err = io.StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm"] + list(args))
        monkeypatch.setattr(sys, "stdin", FakeStdin(stdin_text))
        monkeypatch.setattr(sys, "stdout", out)
        main(fp=err)
        return out.getvalue(), err.getvalue()
    return _run


@pytest.fixture(autouse=True)
def _reset_logging():
    yield
    logging.getLogger().setLevel(logging.WARNING)


# ---------------- cast ----------------

class TestCast:
    def test_bool_true(self):
        assert cast("True", "bool") is True

    def test_bool_empty_is_true(self):
        assert cast("", "bool") is True

    def test_bool_false(self):
        assert cast("False", "bool") is False

    def test_bool_invalid(self):
        with pytest.raises(TqdmTypeError):
            cast("maybe", "bool")

    def test_int(self):
        assert cast("42", "int") == 42

    def test_float(self):
        assert cast("1.5", "float") == 1.5

    def test_str(self):
        assert cast("abc", "str") == "abc"

    def test_int_invalid(self):
        with pytest.raises(TqdmTypeError):
            cast("abc", "int")

    def test_or_picks_first_valid(self):
        assert cast("5", "int or float") == 5
        assert isinstance(cast("5", "int or float"), int)

    def test_or_falls_back(self):
        assert cast("5.5", "int or float") == 5.5

    def test_or_all_fail(self):
        with pytest.raises(TqdmTypeError):
            cast("x", "int or float")

    def test_bool_or_int(self):
        assert cast("True", "bool or int") is True
        assert cast("3", "bool or int") == 3

    def test_chr_escape(self):
        assert cast("\\n", "chr") == "\n"
        assert cast("\\t", "chr") == "\t"


# ---------------- posix_pipe ----------------

class TestPosixPipe:
    def test_delim_lines(self):
        fin, fout, calls = io.StringIO("a\nb\nc\n"), io.StringIO(), []
        posix_pipe(fin, fout, "\n", 4, calls.append)
        assert fout.getvalue() == "a\nb\nc\n"
        assert sum(calls) == 3

    def test_trailing_without_delim(self):
        fin, fout, calls = io.StringIO("a\nb"), io.StringIO(), []
        posix_pipe(fin, fout, "\n", 256, calls.append)
        assert fout.getvalue() == "a\nb"
        assert sum(calls) == 2

    def test_custom_delim(self):
        fin, fout, calls = io.StringIO("a,b,c,"), io.StringIO(), []
        posix_pipe(fin, fout, ",", 2, calls.append)
        assert fout.getvalue() == "a,b,c,"
        assert sum(calls) == 3

    def test_multichar_delim_across_buffers(self):
        fin, fout, calls = io.StringIO("a||b||c"), io.StringIO(), []
        posix_pipe(fin, fout, "||", 256, calls.append)
        assert fout.getvalue() == "a||b||c"
        assert sum(calls) == 3

    def test_no_delim_counts_chars(self):
        fin, fout, calls = io.StringIO("abcdefg"), io.StringIO(), []
        posix_pipe(fin, fout, "", 3, calls.append)
        assert fout.getvalue() == "abcdefg"
        assert sum(calls) == 7
        assert calls == [3, 3, 1]

    def test_empty_input(self):
        fin, fout, calls = io.StringIO(""), io.StringIO(), []
        posix_pipe(fin, fout, "\n", 4, calls.append)
        assert fout.getvalue() == ""
        assert calls == []

    def test_fout_without_flush(self):
        class W:
            def __init__(self):
                self.data = ""

            def write(self, s):
                self.data += s

        w = W()
        posix_pipe(io.StringIO("x\ny\n"), w, "\n", 2)
        assert w.data == "x\ny\n"


# ---------------- main ----------------

class TestMain:
    def test_passthrough_lines(self, run_main):
        out, err = run_main([], "a\nb\nc\n")
        assert out == "a\nb\nc\n"
        assert "3" in err

    def test_empty_stdin(self, run_main):
        out, _ = run_main([], "")
        assert out == ""

    def test_version(self, run_main):
        from tqdm import __version__
        for flag in ("-v", "--version"):
            with pytest.raises(SystemExit) as e:
                run_main([flag])
            assert e.value.code == 0

    def test_version_output(self, monkeypatch):
        from tqdm import __version__
        out = io.StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm", "--version"])
        monkeypatch.setattr(sys, "stdout", out)
        with pytest.raises(SystemExit):
            main(fp=io.StringIO())
        assert out.getvalue().strip() == __version__

    def test_help(self, monkeypatch):
        out = io.StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm", "--help"])
        monkeypatch.setattr(sys, "stdout", out)
        with pytest.raises(SystemExit) as e:
            main(fp=io.StringIO())
        assert e.value.code == 0
        text = out.getvalue()
        assert "Usage:" in text
        assert "--desc=<desc>" in text
        assert "--total=<total>" in text
        for unsupported in ("--iterable", "--gui=", "--out=", "--file="):
            assert unsupported not in text

    def test_short_help(self, monkeypatch):
        out = io.StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm", "-h"])
        monkeypatch.setattr(sys, "stdout", out)
        with pytest.raises(SystemExit):
            main(fp=io.StringIO())
        assert "Usage:" in out.getvalue()

    def test_desc_and_total(self, run_main):
        out, err = run_main(["--desc=myjob", "--total=3"], "a\nb\nc\n")
        assert out == "a\nb\nc\n"
        assert "myjob" in err
        assert "3/3" in err

    def test_space_separated_option(self, run_main):
        out, err = run_main(["--desc", "spaced"], "a\n")
        assert out == "a\n"
        assert "spaced" in err

    def test_bytes_mode(self, run_main):
        data = "x" * 2048
        out, err = run_main(["--bytes=True", "--total=2048"], data)
        assert out == data
        assert "KiB" in err or "B" in err
        assert "2.00k" in err or "2048" in err

    def test_bytes_flag_without_value(self, run_main):
        data = "hello world"
        out, _ = run_main(["--bytes"], data)
        assert out == data

    def test_custom_delim(self, run_main):
        out, err = run_main(["--delim=,", "--total=3"], "a,b,c,")
        assert out == "a,b,c,"
        assert "3/3" in err

    def test_buf_size(self, run_main):
        out, _ = run_main(["--delim=,", "--buf_size=2"], "aa,bb,cc,")
        assert out == "aa,bb,cc,"

    def test_log_option_not_passed_to_tqdm(self, run_main):
        out, _ = run_main(["--log", "DEBUG"], "a\n")
        assert out == "a\n"

    def test_unknown_option_raises_and_echoes_stdin(self, monkeypatch):
        out, err = io.StringIO(), io.StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm", "--bogus=1"])
        monkeypatch.setattr(sys, "stdin", FakeStdin("l1\nl2\n"))
        monkeypatch.setattr(sys, "stdout", out)
        with pytest.raises(TqdmKeyError):
            main(fp=err)
        assert "Usage" in err.getvalue()
        assert out.getvalue() == "l1\nl2\n"

    def test_invalid_value_raises(self, monkeypatch):
        out, err = io.StringIO(), io.StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm", "--total=notanumber"])
        monkeypatch.setattr(sys, "stdin", FakeStdin("a\n"))
        monkeypatch.setattr(sys, "stdout", out)
        with pytest.raises(TqdmTypeError):
            main(fp=err)
        assert "Error" in err.getvalue()
        assert out.getvalue() == "a\n"

    @pytest.mark.parametrize("opt", ["--file=x", "--gui=True", "--out=x",
                                     "--iterable=x"])
    def test_unsupported_options_rejected(self, monkeypatch, opt):
        out, err = io.StringIO(), io.StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm", opt])
        monkeypatch.setattr(sys, "stdin", FakeStdin(""))
        monkeypatch.setattr(sys, "stdout", out)
        with pytest.raises(TqdmKeyError):
            main(fp=err)
