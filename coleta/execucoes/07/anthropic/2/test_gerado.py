import logging
import sys
from io import StringIO

import pytest

from tqdm import main
from tqdm._main import cast, posix_pipe, TqdmTypeError, TqdmKeyError


# ----------------------------------------------------------------- helpers
class FakeStdin(StringIO):
    """StringIO que também é iterável por linhas (como sys.stdin)."""


@pytest.fixture
def cli(monkeypatch):
    """Executa main() com argv/stdin simulados e devolve (stdout, stderr)."""

    def run(args, stdin_text=""):
        out, err = StringIO(), StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm"] + list(args))
        monkeypatch.setattr(sys, "stdin", FakeStdin(stdin_text))
        monkeypatch.setattr(sys, "stdout", out)
        try:
            main(fp=err)
        finally:
            logging.getLogger().handlers[:] = [
                h for h in logging.getLogger().handlers
                if not isinstance(h, logging.StreamHandler)
                or getattr(h, "stream", None) in (sys.__stderr__, sys.stderr)
                and False
            ]
        return out.getvalue(), err.getvalue()

    return run


# -------------------------------------------------------------------- cast
class TestCast:
    def test_int(self):
        assert cast("5", "int") == 5

    def test_float(self):
        assert cast("2.5", "float") == 2.5

    def test_str(self):
        assert cast("abc", "str") == "abc"

    @pytest.mark.parametrize("val", ["True", ""])
    def test_bool_true(self, val):
        assert cast(val, "bool") is True

    def test_bool_false(self):
        assert cast("False", "bool") is False

    def test_bool_invalid(self):
        with pytest.raises(TqdmTypeError):
            cast("maybe", "bool")

    def test_invalid_int(self):
        with pytest.raises(TqdmTypeError):
            cast("abc", "int")

    def test_or_picks_first_success(self):
        assert cast("3", "int or float") == 3
        assert isinstance(cast("3", "int or float"), int)

    def test_or_falls_through(self):
        assert cast("3.5", "int or float") == 3.5

    def test_or_all_fail(self):
        with pytest.raises(TqdmTypeError):
            cast("x", "int or float")

    def test_bool_or_int(self):
        assert cast("True", "bool or int") is True
        assert cast("7", "bool or int") == 7

    def test_chr_escape(self):
        assert cast("\\n", "chr") == "\n"
        assert cast("\\t", "chr") == "\t"


# --------------------------------------------------------------- posix_pipe
class TestPosixPipe:
    def test_delim_newline(self):
        fin, fout, calls = StringIO("a\nb\nc\n"), StringIO(), []
        posix_pipe(fin, fout, "\n", 4, calls.append)
        assert fout.getvalue() == "a\nb\nc\n"
        assert sum(calls) == 3

    def test_trailing_partial_counts_one(self):
        fin, fout, calls = StringIO("a\nb"), StringIO(), []
        posix_pipe(fin, fout, "\n", 256, calls.append)
        assert fout.getvalue() == "a\nb"
        assert sum(calls) == 2

    def test_custom_delim(self):
        fin, fout, calls = StringIO("x;y;z;"), StringIO(), []
        posix_pipe(fin, fout, ";", 2, calls.append)
        assert fout.getvalue() == "x;y;z;"
        assert sum(calls) == 3

    def test_no_delim_counts_chars(self):
        fin, fout, calls = StringIO("abcdefg"), StringIO(), []
        posix_pipe(fin, fout, "", 3, calls.append)
        assert fout.getvalue() == "abcdefg"
        assert sum(calls) == 7
        assert calls == [3, 3, 1]

    def test_empty_input(self):
        fout, calls = StringIO(), []
        posix_pipe(StringIO(""), fout, "\n", 8, calls.append)
        assert fout.getvalue() == ""
        assert calls == []

    def test_flush_called(self):
        class Out(StringIO):
            flushed = False

            def flush(self):
                Out.flushed = True

        posix_pipe(StringIO("a\n"), Out(), "\n", 8, lambda n: None)
        assert Out.flushed

    def test_out_without_flush(self):
        class W:
            def __init__(self):
                self.data = []

            def write(self, s):
                self.data.append(s)

        w = W()
        posix_pipe(StringIO("a\nb\n"), w, "\n", 8, lambda n: None)
        assert "".join(w.data) == "a\nb\n"


# --------------------------------------------------------------------- main
class TestMain:
    def test_version(self, cli):
        with pytest.raises(SystemExit) as e:
            cli(["--version"])
        assert e.value.code == 0

    def test_version_short(self, cli):
        with pytest.raises(SystemExit) as e:
            cli(["-v"])
        assert e.value.code == 0

    def test_help_output(self, cli):
        with pytest.raises(SystemExit) as e:
            cli(["--help"])
        assert e.value.code == 0

    def test_help_content(self, monkeypatch):
        out = StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm", "-h"])
        monkeypatch.setattr(sys, "stdout", out)
        with pytest.raises(SystemExit):
            main(fp=StringIO())
        text = out.getvalue()
        assert "Usage:" in text
        assert "--desc=<desc>" in text
        assert "--total=<total>" in text
        assert "--bytes" not in text.split("Options:")[0]
        for unsupported in ("--iterable=", "--gui=", "--out=", "--file="):
            assert unsupported not in text

    def test_passthrough_lines(self, cli):
        data = "one\ntwo\nthree\n"
        out, err = cli([], data)
        assert out == data

    def test_progress_written_to_fp(self, cli):
        out, err = cli(["--desc=job"], "a\nb\n")
        assert out == "a\nb\n"
        assert "job" in err

    def test_total_option(self, cli):
        out, err = cli(["--total=2"], "a\nb\n")
        assert out == "a\nb\n"
        assert "2/2" in err

    def test_bytes_mode(self, cli):
        data = "hello world"
        out, err = cli(["--bytes"], data)
        assert out == data
        assert "B" in err

    def test_bytes_with_buf_size(self, cli):
        data = "x" * 1000
        out, err = cli(["--bytes", "--buf_size=100"], data)
        assert out == data

    def test_custom_delim(self, cli):
        data = "a;b;c;"
        out, err = cli(["--delim=;"], data)
        assert out == data

    def test_custom_delim_total(self, cli):
        out, err = cli(["--delim=;", "--total=3"], "a;b;c;")
        assert out == "a;b;c;"
        assert "3/3" in err

    def test_unknown_option_raises(self, cli):
        with pytest.raises(TqdmKeyError):
            cli(["--nonexistent=1"], "data\n")

    def test_unknown_option_echoes_stdin_and_usage(self, monkeypatch):
        out, err = StringIO(), StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm", "--bogus=1"])
        monkeypatch.setattr(sys, "stdin", StringIO("keep\nme\n"))
        monkeypatch.setattr(sys, "stdout", out)
        with pytest.raises(TqdmKeyError):
            main(fp=err)
        assert "Usage:" in err.getvalue()
        assert out.getvalue() == "keep\nme\n"

    def test_invalid_value_type_raises(self, cli):
        with pytest.raises(TqdmTypeError):
            cli(["--total=abc"], "x\n")

    @pytest.mark.parametrize("opt", ["--gui=True", "--file=x", "--out=x"])
    def test_unsupported_options_rejected(self, cli, opt):
        with pytest.raises((TqdmKeyError, TqdmTypeError)):
            cli([opt], "x\n")

    def test_log_option_accepted(self, cli):
        out, err = cli(["--log", "INFO"], "a\n")
        assert out == "a\n"

    def test_empty_stdin(self, cli):
        out, err = cli([], "")
        assert out == ""
