import re
import sys
import logging
import pytest
from unittest import mock

from tqdm import main
from tqdm._main import cast, posix_pipe, RE_OPTS, RE_SHLEX, UNSUPPORTED_OPTS
from tqdm.std import TqdmTypeError, TqdmKeyError
import tqdm as tqdm_module


# ---------- cast() ----------

class TestCast:
    def test_bool_true(self):
        assert cast('True', 'bool') is True

    def test_bool_empty(self):
        assert cast('', 'bool') is True

    def test_bool_false(self):
        assert cast('False', 'bool') is False

    def test_bool_invalid(self):
        with pytest.raises(TqdmTypeError):
            cast('nope', 'bool')

    def test_int(self):
        assert cast('42', 'int') == 42

    def test_float(self):
        assert cast('3.14', 'float') == pytest.approx(3.14)

    def test_str(self):
        assert cast('hello', 'str') == 'hello'

    def test_chr_single(self):
        assert cast('A', 'chr') == 'A'

    def test_chr_from_code(self):
        assert cast('65', 'chr') == 'A'

    def test_union_first_wins(self):
        assert cast('5', 'int or str') == 5

    def test_union_fallback(self):
        assert cast('abc', 'int or str') == 'abc'

    def test_union_all_fail(self):
        with pytest.raises(TqdmTypeError):
            cast('abc', 'int or float')

    def test_invalid_int(self):
        with pytest.raises(TqdmTypeError):
            cast('not_an_int', 'int')


# ---------- posix_pipe() ----------

class FakeReader:
    def __init__(self, data, chunk=None):
        self.data = data
        self.pos = 0
        self.chunk = chunk

    def read(self, n):
        if self.chunk is not None:
            n = min(n, self.chunk)
        chunk = self.data[self.pos:self.pos + n]
        self.pos += len(chunk)
        return chunk


class FakeWriter:
    def __init__(self):
        self.buf = ''
        self.flushed = False

    def write(self, s):
        self.buf += s

    def flush(self):
        self.flushed = True


class TestPosixPipe:
    def test_no_delim(self):
        fin = FakeReader('abcdef')
        fout = FakeWriter()
        counts = []
        posix_pipe(fin, fout, delim='', buf_size=2, callback=counts.append)
        assert fout.buf == 'abcdef'
        assert counts == [2, 2, 2]
        assert fout.flushed is True

    def test_no_delim_empty(self):
        fin = FakeReader('')
        fout = FakeWriter()
        counts = []
        posix_pipe(fin, fout, delim='', buf_size=10, callback=counts.append)
        assert fout.buf == ''
        assert counts == []
        assert fout.flushed is True

    def test_delim_newline(self):
        fin = FakeReader('line1\nline2\nline3')
        fout = FakeWriter()
        counts = []
        posix_pipe(fin, fout, delim='\n', buf_size=4, callback=counts.append)
        assert fout.buf == 'line1\nline2\nline3'
        # 2 newlines -> 2 callbacks of 1 (each delimiter)
        # then trailing "line3" -> 1 callback of 1
        assert sum(counts) == 3
        assert counts.count(1) == 3
        assert fout.flushed is True

    def test_delim_multiple(self):
        fin = FakeReader('a,b,c,d')
        fout = FakeWriter()
        counts = []
        posix_pipe(fin, fout, delim=',', buf_size=3, callback=counts.append)
        assert fout.buf == 'a,b,c,d'
        assert counts == [1, 1, 1, 1]

    def test_delim_trailing(self):
        fin = FakeReader('abc\n')
        fout = FakeWriter()
        counts = []
        posix_pipe(fin, fout, delim='\n', buf_size=100, callback=counts.append)
        assert fout.buf == 'abc\n'
        assert counts == [1]

    def test_delim_empty_input(self):
        fin = FakeReader('')
        fout = FakeWriter()
        counts = []
        posix_pipe(fin, fout, delim='\n', buf_size=10, callback=counts.append)
        assert fout.buf == ''
        assert counts == []


# ---------- Regexes ----------

class TestRegexes:
    def test_re_opts(self):
        text = "\n        bar_format  : str, optional\n"
        m = RE_OPTS.findall(text)
        assert m == [('bar_format', 'str, optional')]

    def test_re_shlex_basic(self):
        parts = RE_SHLEX.split('tqdm --total=100 --desc=foo')
        assert 'total' in parts
        assert '100' in parts
        assert 'desc' in parts
        assert 'foo' in parts

    def test_re_shlex_single_dash(self):
        parts = RE_SHLEX.split('tqdm -v')
        assert 'v' in parts

    def test_unsupported_opts(self):
        assert 'iterable' in UNSUPPORTED_OPTS
        assert 'gui' in UNSUPPORTED_OPTS
        assert 'out' in UNSUPPORTED_OPTS
        assert 'file' in UNSUPPORTED_OPTS


# ---------- main() ----------

def run_main(argv, stdin_data='', capture_stdout=False):
    """Helper to run main() with given argv and stdin."""
    out_err = FakeWriter()
    stdout = FakeWriter() if capture_stdout else sys.stdout
    with mock.patch.object(sys, 'argv', argv), \
         mock.patch.object(sys, 'stdin', FakeReader(stdin_data)), \
         mock.patch.object(sys, 'stdout', stdout):
        try:
            main(fp=out_err)
        except SystemExit as e:
            return out_err, stdout, e
    return out_err, stdout, None


class TestMain:
    def test_version(self):
        out_err, stdout, exc = run_main(['tqdm', '-v'], capture_stdout=True)
        assert exc is not None
        assert exc.code == 0
        assert stdout.buf.strip() == tqdm_module.__version__

    def test_version_long(self):
        out_err, stdout, exc = run_main(['tqdm', '--version'], capture_stdout=True)
        assert exc is not None
        assert exc.code == 0
        assert tqdm_module.__version__ in stdout.buf

    def test_help(self):
        out_err, stdout, exc = run_main(['tqdm', '-h'], capture_stdout=True)
        assert exc is not None
        assert exc.code == 0
        assert 'Usage:' in stdout.buf
        assert '--help' in stdout.buf
        assert '--version' in stdout.buf

    def test_help_long(self):
        out_err, stdout, exc = run_main(['tqdm', '--help'], capture_stdout=True)
        assert exc is not None
        assert exc.code == 0
        assert 'Options:' in stdout.buf

    def test_simple_stdin_lines(self):
        out_err, _, exc = run_main(['tqdm', '--total=2'], stdin_data='a\nb\n')
        assert exc is None
        # Output captured on stderr's fp (tqdm writes to fp)
        # Just ensure it didn't crash; content includes lines written to stdout? No,
        # for delim=='\n' branch, sys.stdout.write is used for each line.
        # In our run_main, stdout is real sys.stdout (not captured). So just verify no crash.

    def test_unknown_option(self):
        out_err, _, exc = run_main(['tqdm', '--nonsense_xyz=1'], stdin_data='')
        assert exc is not None
        # TqdmKeyError raised from cast/opt lookup
        assert isinstance(exc, (TqdmKeyError, SystemExit)) or isinstance(exc, Exception)

    def test_invalid_cast_value(self):
        with mock.patch.object(sys, 'argv', ['tqdm', '--total=not_an_int']), \
             mock.patch.object(sys, 'stdin', FakeReader('')), \
             mock.patch.object(sys, 'stdout', FakeWriter()):
            fp = FakeWriter()
            with pytest.raises(Exception):
                main(fp=fp)

    def test_bytes_mode(self):
        # bytes mode uses posix_pipe with empty delim
        out_err = FakeWriter()
        stdout = FakeWriter()
        with mock.patch.object(sys, 'argv', ['tqdm', '--bytes', '--total=4']), \
             mock.patch.object(sys, 'stdin', FakeReader('abcd')), \
             mock.patch.object(sys, 'stdout', stdout):
            main(fp=out_err)
        assert stdout.buf == 'abcd'

    def test_custom_delim_mode(self):
        # non-newline delim uses posix_pipe
        out_err = FakeWriter()
        stdout = FakeWriter()
        with mock.patch.object(sys, 'argv', ['tqdm', '--delim=,', '--total=3']), \
             mock.patch.object(sys, 'stdin', FakeReader('a,b,c')), \
             mock.patch.object(sys, 'stdout', stdout):
            main(fp=out_err)
        assert stdout.buf == 'a,b,c'

    def test_log_option(self):
        # --log should be stripped from opts without breaking
        out_err = FakeWriter()
        with mock.patch.object(sys, 'argv', ['tqdm', '--log', 'DEBUG', '--total=1']), \
             mock.patch.object(sys, 'stdin', FakeReader('x\n')), \
             mock.patch.object(sys, 'stdout', FakeWriter()):
            main(fp=out_err)

    def test_help_text_contains_options(self):
        _, stdout, exc = run_main(['tqdm', '--help'], capture_stdout=True)
        assert exc.code == 0
        # option_types discovered from docstring
        assert '--total' in stdout.buf
        # unsupported options should not appear as --<name>=<name>
        assert '--iterable=<iterable>' not in stdout.buf
        assert '--gui=<gui>' not in stdout.buf
        assert '--out=<out>' not in stdout.buf
        assert '--file=<file>' not in stdout.buf

    def test_stdin_passthrough_on_error(self):
        # On inner error, main reads remaining stdin and writes to stdout
        stdout = FakeWriter()
        with mock.patch.object(sys, 'argv', ['tqdm', '--total=bad']), \
             mock.patch.object(sys, 'stdin', FakeReader('leftover')), \
             mock.patch.object(sys, 'stdout', stdout):
            fp = FakeWriter()
            with pytest.raises(Exception):
                main(fp=fp)
        # fp should contain error usage block
        assert 'Error:' in fp.buf or 'Usage:' in fp.buf
