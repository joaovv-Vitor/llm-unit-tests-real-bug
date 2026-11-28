import io
import re
import sys

import pytest
from tqdm import __version__, main


@pytest.fixture
def cli(monkeypatch):
    def configure(args, data=""):
        stdin = io.StringIO(data)
        stdout = io.StringIO()
        progress = io.StringIO()
        monkeypatch.setattr(sys, "argv", ["tqdm", *args])
        monkeypatch.setattr(sys, "stdin", stdin)
        monkeypatch.setattr(sys, "stdout", stdout)
        return stdin, stdout, progress

    return configure


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help_prints_usage_and_exits(cli, flag):
    stdin, stdout, progress = cli([flag], "entrada\n")

    with pytest.raises(SystemExit) as exc:
        main(fp=progress)

    assert exc.value.code == 0
    help_text = stdout.getvalue()
    assert "Usage:" in help_text
    assert "tqdm [--help | options]" in help_text
    assert "--version" in help_text
    for option in ("total", "delim", "buf_size", "bytes"):
        assert re.search(r"(?m)^\s+--" + option + r"=", help_text)
    for option in ("iterable", "gui", "out", "file"):
        assert not re.search(r"(?m)^\s+--" + option + r"=", help_text)
    assert stdin.tell() == 0
    assert progress.getvalue() == ""


@pytest.mark.parametrize("args", [["-v"], ["--version"], ["--help", "--version"]])
def test_version_prints_installed_version_and_exits(cli, args):
    stdin, stdout, progress = cli(args, "entrada\n")

    with pytest.raises(SystemExit) as exc:
        main(fp=progress)

    assert exc.value.code == 0
    assert stdout.getvalue() == __version__ + "\n"
    assert stdin.tell() == 0
    assert progress.getvalue() == ""


@pytest.mark.parametrize(
    ("extra_args", "data", "total"),
    [
        ([], "", 0),
        ([], "alfa\n\nbeta", 3),
        ([], "alfa\nbeta\n", 2),
        (["--delim", ";", "--buf_size", "2"], "abc;;def;ghi", 4),
        (["--delim=;", "--buf_size=1"], "a;b;", 2),
        (["--bytes", "--buf_size=2"], "ab\ncdef", 7),
        (["--bytes=False", "--buf_size=2"], "ab\ncdef", 2),
    ],
)
def test_passes_input_through_and_reports_final_count(cli, extra_args, data, total):
    args = [
        "--total", str(total),
        "--disable=False",
        "--bar_format=contagem={n_fmt}/{total_fmt}",
        *extra_args,
    ]
    _, stdout, progress = cli(args, data)

    main(fp=progress)

    assert stdout.getvalue() == data
    frames = [frame for frame in progress.getvalue().splitlines() if frame.strip()]
    assert frames
    assert frames[-1].strip() == "contagem={0}/{0}".format(total)


@pytest.mark.parametrize("flag", [["--disable"], ["--disable=True"]])
def test_disable_suppresses_progress_and_preserves_output(cli, flag):
    data = "alfa\nbeta"
    _, stdout, progress = cli(flag, data)

    main(fp=progress)

    assert stdout.getvalue() == data
    assert progress.getvalue() == ""


@pytest.mark.parametrize(
    ("args", "error_type", "error_detail"),
    [
        (["--unknown-option=1"], "TqdmKeyError", "unknown-option"),
        (["--file=saida.txt"], "TqdmKeyError", "file"),
        (["--total=abc"], "TqdmTypeError", "abc"),
        (["--disable=maybe"], "TqdmTypeError", "maybe"),
    ],
)
def test_invalid_options_report_error_and_forward_input(
    cli, args, error_type, error_detail
):
    data = "alfa\n\nbeta"
    _, stdout, progress = cli(args, data)
    expected_base = KeyError if error_type == "TqdmKeyError" else TypeError

    with pytest.raises(expected_base) as exc:
        main(fp=progress)

    assert type(exc.value).__name__ == error_type
    assert error_detail in str(exc.value)
    assert stdout.getvalue() == data
    assert "Error:" in progress.getvalue()
    assert "Usage:" in progress.getvalue()
    assert "tqdm [--help | options]" in progress.getvalue()
