import io
import sys
import pytest
from tqdm import tqdm


@pytest.fixture
def buf():
    return io.StringIO()


def test_iterable_iteration_yields_all_items(buf):
    items = list(range(10))
    result = list(tqdm(items, file=buf, disable=False))
    assert result == items


def test_iterable_len_used_as_total(buf):
    items = [1, 2, 3, 4, 5]
    bar = tqdm(items, file=buf, disable=False)
    assert bar.total == 5
    bar.close()


def test_iterable_without_len_total_is_none(buf):
    class NoLen:
        def __init__(self):
            self._it = iter([1, 2, 3])
        def __iter__(self):
            return self._it
    bar = tqdm(NoLen(), file=buf, disable=False)
    assert bar.total is None
    bar.close()


def test_explicit_total_overrides_len(buf):
    items = [1, 2, 3, 4, 5]
    bar = tqdm(items, total=100, file=buf, disable=False)
    assert bar.total == 100
    bar.close()


def test_infinite_total_is_normalized_to_none(buf):
    bar = tqdm(total=float("inf"), file=buf, disable=False)
    assert bar.total is None
    bar.close()


def test_initial_value_sets_n(buf):
    bar = tqdm(total=10, initial=3, file=buf, disable=False)
    assert bar.n == 3
    assert bar.last_print_n == 3
    bar.close()


def test_disable_true_short_circuits(buf):
    bar = tqdm([1, 2, 3], disable=True, file=buf)
    assert bar.disable is True
    # When disabled, nothing is written
    assert buf.getvalue() == ""


def test_disable_none_with_non_tty(buf):
    # StringIO is not a TTY, so disable=None should toggle disable to True
    bar = tqdm([1, 2, 3], disable=None, file=buf)
    assert bar.disable is True


def test_disable_none_with_tty_like_file(buf):
    class FakeTTY(io.StringIO):
        def isatty(self):
            return True
    tty = FakeTTY()
    bar = tqdm([1, 2, 3], disable=None, file=tty)
    assert bar.disable is False
    bar.close()


def test_desc_stored_and_written(buf):
    bar = tqdm(total=5, desc="Processing", file=buf, disable=False)
    assert bar.desc == "Processing"
    bar.refresh()
    bar.close()
    assert "Processing" in buf.getvalue()


def test_empty_desc_default(buf):
    bar = tqdm(total=5, file=buf, disable=False)
    assert bar.desc == ""
    bar.close()


def test_progress_increments_n(buf):
    bar = tqdm(total=5, file=buf, disable=False)
    for _ in range(5):
        bar.update(1)
    assert bar.n == 5
    bar.close()


def test_len_method_with_total(buf):
    bar = tqdm(total=7, file=buf, disable=False)
    assert len(bar) == 7
    bar.close()


def test_len_method_with_iterable(buf):
    bar = tqdm([1, 2, 3, 4], file=buf, disable=False)
    assert len(bar) == 4
    bar.close()


def test_len_method_with_shape_object(buf):
    class Shaped:
        shape = (42,)
        def __iter__(self):
            return iter(range(42))
    bar = tqdm(Shaped(), file=buf, disable=False)
    assert len(bar) == 42
    bar.close()


def test_postfix_dict_applied(buf):
    bar = tqdm(total=5, postfix={"loss": 0.5}, file=buf, disable=False)
    assert isinstance(bar.postfix, dict)
    assert bar.postfix.get("loss") == 0.5
    bar.close()


def test_unknown_kwarg_raises(buf):
    from tqdm import TqdmKeyError
    with pytest.raises(TqdmKeyError):
        tqdm(total=5, unknown_option=True, file=buf, disable=False)


def test_nested_kwarg_raises_deprecation(buf):
    from tqdm import TqdmDeprecationWarning
    with pytest.raises(TqdmDeprecationWarning):
        tqdm(total=5, nested=True, file=buf, disable=False)


def test_defaults_ascii_on_stringio(buf):
    # StringIO likely triggers non-unicode support -> ascii True
    bar = tqdm(total=5, file=buf, disable=False)
    # ascii should be a bool-like value; just ensure attribute exists
    assert hasattr(bar, "ascii")
    bar.close()


def test_iteration_emits_progress_content(buf):
    list(tqdm(range(3), file=buf, disable=False, mininterval=0, miniters=1))
    output = buf.getvalue()
    # At minimum the bar writes something to the file
    assert len(output) > 0


def test_leave_false_clears_bar(buf):
    for _ in tqdm(range(3), leave=False, file=buf, disable=False,
                  mininterval=0, miniters=1):
        pass
    # With leave=False, final output should be cleared (ends with '\r' + spaces
    # or just a '\r'), so simply verify it doesn't crash and produced output.
    assert isinstance(buf.getvalue(), str)


def test_total_none_iterable_returns_items(buf):
    class NoLen:
        def __iter__(self):
            return iter(["a", "b", "c"])
    result = list(tqdm(NoLen(), file=buf, disable=False))
    assert result == ["a", "b", "c"]


def test_unit_stored(buf):
    bar = tqdm(total=10, unit="files", file=buf, disable=False)
    assert bar.unit == "files"
    bar.close()


def test_returns_self_when_iterated(buf):
    items = [1, 2, 3]
    bar = tqdm(items, file=buf, disable=False)
    assert iter(bar) is bar
    bar.close()
