import io
import os
import pytest
from tqdm import tqdm


# ---------- Helpers ----------

class CaptureFile(io.StringIO):
    """StringIO with isatty=False so tqdm uses non-tty path."""
    def isatty(self):
        return False


@pytest.fixture
def capture_file():
    return CaptureFile()


# ---------- Tests: basic iteration ----------

def test_iterable_yields_all_items(capture_file):
    items = list(range(10))
    result = []
    for x in tqdm(items, file=capture_file, disable=False):
        result.append(x)
    assert result == items


def test_iterable_default_total_equals_len(capture_file):
    items = list(range(7))
    bar = tqdm(items, file=capture_file, disable=False)
    assert bar.total == 7


def test_iterable_total_none_when_no_len(capture_file):
    def gen():
        yield 1
        yield 2
    bar = tqdm(gen(), file=capture_file, disable=False)
    assert bar.total is None


def test_explicit_total_overrides_len(capture_file):
    items = list(range(5))
    bar = tqdm(items, total=100, file=capture_file, disable=False)
    assert bar.total == 100


# ---------- Tests: len() ----------

def test_len_uses_iterable_len(capture_file):
    items = [1, 2, 3, 4]
    bar = tqdm(items, file=capture_file, disable=False)
    assert len(bar) == 4


def test_len_uses_total_when_no_iterable(capture_file):
    bar = tqdm(total=42, file=capture_file, disable=False)
    assert len(bar) == 42


def test_len_uses_shape(capture_file):
    class Arr:
        shape = (3,)
        def __iter__(self):
            return iter([1, 2, 3])
    bar = tqdm(Arr(), file=capture_file, disable=False)
    assert len(bar) == 3


# ---------- Tests: manual update ----------

def test_manual_update_increments_n(capture_file):
    bar = tqdm(total=10, file=capture_file, disable=False)
    bar.update(3)
    assert bar.n == 3
    bar.update(2)
    assert bar.n == 5
    bar.close()


def test_update_default_step_is_one(capture_file):
    bar = tqdm(total=10, file=capture_file, disable=False)
    bar.update()
    assert bar.n == 1
    bar.close()


def test_initial_sets_n(capture_file):
    bar = tqdm(total=10, initial=4, file=capture_file, disable=False)
    assert bar.n == 4
    assert bar.last_print_n == 4
    bar.close()


# ---------- Tests: attributes from args ----------

def test_desc_default_empty(capture_file):
    bar = tqdm(total=1, file=capture_file, disable=False)
    assert bar.desc == ''
    bar.close()


def test_desc_is_stored(capture_file):
    bar = tqdm(total=1, desc="loading", file=capture_file, disable=False)
    assert bar.desc == "loading"
    bar.close()


def test_unit_default_is_it(capture_file):
    bar = tqdm(total=1, file=capture_file, disable=False)
    assert bar.unit == "it"
    bar.close()


def test_unit_scale_stored(capture_file):
    bar = tqdm(total=1, unit_scale=True, file=capture_file, disable=False)
    assert bar.unit_scale is True
    bar.close()


def test_postfix_set_via_dict(capture_file):
    bar = tqdm(total=1, postfix={"a": 1, "b": 2}, file=capture_file, disable=False)
    assert bar.postfix is not None
    assert bar.postfix.get("a") == 1
    assert bar.postfix.get("b") == 2
    bar.close()


# ---------- Tests: disable behavior ----------

def test_disable_true_returns_iterable(capture_file):
    items = [1, 2, 3]
    bar = tqdm(items, file=capture_file, disable=True)
    assert list(bar) == items


def test_disable_true_sets_n_to_initial(capture_file):
    bar = tqdm(total=10, initial=5, file=capture_file, disable=True)
    assert bar.n == 5
    assert bar.disable is True


def test_disable_none_non_tty_disables(capture_file):
    # capture_file.isatty() returns False
    bar = tqdm(total=10, file=capture_file, disable=None)
    assert bar.disable is True


def test_disable_none_tty_enables(capture_file, monkeypatch):
    monkeypatch.setattr(capture_file, "isatty", lambda: True)
    bar = tqdm(total=10, file=capture_file, disable=None)
    assert bar.disable is False
    bar.close()


# ---------- Tests: unknown kwargs ----------

def test_unknown_kwargs_raises_keyerror(capture_file):
    from tqdm import TqdmKeyError
    with pytest.raises(TqdmKeyError):
        tqdm(total=1, file=capture_file, disable=False, bogus_arg=123)


def test_nested_kwarg_raises_deprecation_warning(capture_file):
    from tqdm import TqdmDeprecationWarning
    with pytest.raises(TqdmDeprecationWarning):
        tqdm(total=1, file=capture_file, disable=False, nested=True)


# ---------- Tests: leaves counter / positions ----------

def test_close_is_safe(capture_file):
    bar = tqdm(total=1, file=capture_file, disable=False)
    bar.close()
    bar.close()  # idempotent


def test_iterable_consumed_after_iteration(capture_file):
    items = [1, 2, 3, 4, 5]
    bar = tqdm(items, file=capture_file, disable=False)
    taken = list(bar)
    assert taken == items
    assert bar.n == len(items)


# ---------- Tests: mininterval / miniters defaults ----------

def test_miniters_auto_adjusts_dynamic(capture_file):
    bar = tqdm(total=10, file=capture_file, disable=False)
    # When miniters not provided, dynamic_miniters is True and miniters is 0
    assert bar.dynamic_miniters is True
    assert bar.miniters == 0
    bar.close()


def test_explicit_miniters_disables_dynamic(capture_file):
    bar = tqdm(total=10, miniters=5, file=capture_file, disable=False)
    assert bar.dynamic_miniters is False
    assert bar.miniters == 5
    bar.close()


def test_default_mininterval(capture_file):
    bar = tqdm(total=10, file=capture_file, disable=False)
    assert bar.mininterval == 0.1
    bar.close()
