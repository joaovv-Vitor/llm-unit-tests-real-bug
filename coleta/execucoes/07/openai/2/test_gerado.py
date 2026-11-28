import io
import re
import sys

import pytest
import tqdm
from tqdm import main


@pytest.fixture
def cli(monkeypatch):
    streams = []

    def prepare(args, data=b""):
        stdin = io.TextIOWrapper(io.BytesIO(data), encoding="utf-8", newline="")
        stdout_buffer = io.BytesIO()
        stdout = io.TextIOWrapper(stdout_buffer, encoding="utf-8", newline="")
        progress = io.StringIO()
        streams.extend((stdin, stdout, progress))

        monkeypatch.setattr(sys, "argv", ["tqdm", *args])
        monkeypatch.setattr(sys, "stdin", stdin)
        monkeypatch.setattr(sys, "stdout", stdout)

        def output():
            stdout.flush()
            return stdout_buffer.getvalue()

        return progress, output

    yield prepare

    for stream in streams:
        stream.close()


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help_prints_usage_and_exits_successfully(cli, flag):
    progress, output = cli([flag], b"entrada\n")

    with pytest.raises(SystemExit) as exc:
        main(fp=progress)

    assert exc.value.code == 0
    help_text = output().decode("utf-8")
    assert "Usage:" in help_text
    assert "tqdm [--help | options]" in help_text
    for option in ("total", "delim", "bytes", "buf_size"):
        assert re.search(rf"(?m)^\s+--{option}(?:[=\s]|$)", help_text)
    for option in ("iterable", "gui", "out", "file"):
        assert not re.search(rf"(?m)^\s+--{option}(?:[=\s]|$)", help_text)
    assert "entrada" not in help_text
    assert progress.getvalue() == ""


@pytest.mark.parametrize("flag", ["-v", "--version"])
def test_version_prints_package_version_and_exits_successfully(cli, flag):
    progress, output = cli([flag], b"entrada\n")

    with pytest.raises(SystemExit) as exc:
        main(fp=progress)

    assert exc.value.code == 0
    assert output() == (tqdm.__version__ + "\n").encode("utf-8")
    assert progress.getvalue() == ""


@pytest.mark.parametrize(
    ("mode_args", "data", "total"),
    [
        pytest.param([], b"one\n\nthree", 3, id="lines-with-blank-line-and-tail"),
        pytest.param([], b"one\ntwo\n", 2, id="lines-with-final-newline"),
        pytest.param([], b"", 0, id="empty-input"),
        pytest.param(
            ["--delim=,", "--buf_size=2"],
            b"abc,,def",
            3,
            id="delimiter-with-empty-record-and-tail",
        ),
        pytest.param(
            ["--delim=,", "--buf_size=2"],
            b"abc,def,",
            2,
            id="delimiter-with-final-separator",
        ),
        pytest.param(
            ["--bytes", "--buf_size=2", "--unit_scale=False"],
            b"abc\nxyz",
            7,
            id="bytes-with-partial-final-chunk",
        ),
    ],
)
def test_streams_input_and_reports_final_count(cli, mode_args, data, total):
    progress, output = cli(
        [f"--total={total}", "--bar_format={n_fmt}/{total_fmt}", *mode_args],
        data,
    )

    main(fp=progress)

    assert output() == data
    assert progress.getvalue().rstrip().endswith(f"\r{total}/{total}")


def test_disable_passes_input_through_without_progress(cli):
    data = "primeira linha\núltima linha".encode("utf-8")
    progress, output = cli(["--disable=True"], data)

    main(fp=progress)

    assert output() == data
    assert progress.getvalue() == ""


@pytest.mark.parametrize(
    ("option", "error_name", "message_fragment"),
    [
        ("--unknown_option=1", "TqdmKeyError", "unknown_option"),
        ("--file=output", "TqdmKeyError", "file"),
        ("--total=invalid", "TqdmTypeError", "invalid"),
        ("--disable=maybe", "TqdmTypeError", "maybe"),
    ],
)
def test_invalid_option_reports_usage_and_preserves_input(
    cli, option, error_name, message_fragment
):
    data = b"first\nlast"
    progress, output = cli([option], data)

    with pytest.raises((KeyError, TypeError)) as exc:
        main(fp=progress)

    assert type(exc.value).__name__ == error_name
    assert message_fragment in str(exc.value)
    assert "Error:" in progress.getvalue()
    assert "Usage:" in progress.getvalue()
    assert output() == data
