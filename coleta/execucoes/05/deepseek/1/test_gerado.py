# test_tqdm.py
import io
import sys
import pytest
from tqdm import tqdm


class TestTqdmBasicBehavior:
    def test_iterable_wrapping_yields_all_items(self):
        bar = tqdm([1, 2, 3, 4, 5], disable=True)
        assert list(bar) == [1, 2, 3, 4, 5]

    def test_total_inferred_from_list(self):
        bar = tqdm([1, 2, 3, 4, 5], disable=True)
        assert bar.total == 5
        assert len(bar) == 5

    def test_total_inferred_from_tuple(self):
        bar = tqdm((10, 20, 30), disable=True)
        assert bar.total == 3

    def test_explicit_total_overrides_inference(self):
        bar = tqdm([1, 2, 3], total=100, disable=True)
        assert bar.total == 100

    def test_total_none_for_unsized_iterator(self):
        gen = (x for x in range(5))
        bar = tqdm(gen, disable=True)
        assert bar.total is None

    def test_iteration_with_manual_total(self):
        items = []
        with tqdm(total=10, disable=True) as bar:
            for i in range(10):
                items.append(i)
                bar.update(1)
        assert items == list(range(10))


class TestTqdmDisable:
    def test_disable_true_sets_disable_attribute(self):
        bar = tqdm(range(3), disable=True)
        assert bar.disable is True

    def test_disable_false_keeps_bar_enabled(self):
        buf = io.StringIO()
        bar = tqdm(range(3), disable=False, file=buf, mininterval=0, miniters=1)
        assert bar.disable is False
        bar.close()

    def test_disable_true_no_output(self):
        buf = io.StringIO()
        bar = tqdm([1, 2, 3], disable=True, file=buf)
        for _ in bar:
            pass
        bar.close()
        assert buf.getvalue() == ""

    def test_disable_none_with_non_tty_disables(self):
        # StringIO has isatty() returning False
        buf = io.StringIO()
        bar = tqdm([1, 2, 3], disable=None, file=buf)
        assert bar.disable is True
        bar.close()


class TestTqdmAttributes:
    def test_desc_stored(self):
        bar = tqdm([1], desc="my bar", disable=True)
        assert bar.desc == "my bar"

    def test_desc_default_empty(self):
        bar = tqdm([1], disable=True)
        assert bar.desc == ""

    def test_unit_stored(self):
        bar = tqdm([1], unit="bytes", disable=True)
        assert bar.unit == "bytes"

    def test_unit_default(self):
        bar = tqdm([1], disable=True)
        assert bar.unit == "it"

    def test_unit_divisor_stored(self):
        bar = tqdm([1], unit_divisor=1024, disable=True)
        assert bar.unit_divisor == 1024

    def test_unit_divisor_default(self):
        bar = tqdm([1], disable=True)
        assert bar.unit_divisor == 1000

    def test_initial_value_sets_n(self):
        bar = tqdm([1, 2], initial=7, disable=True)
        assert bar.n == 7

    def test_initial_default_zero(self):
        bar = tqdm([1], disable=True)
        assert bar.n == 0

    def test_initial_beyond_total(self):
        bar = tqdm([1, 2, 3], initial=10, disable=True)
        assert bar.n == 10
        assert bar.total == 3

    def test_mininterval_stored(self):
        bar = tqdm([1], mininterval=0.5, disable=True)
        assert bar.mininterval == 0.5

    def test_maxinterval_stored(self):
        bar = tqdm([1], maxinterval=5.0, disable=True)
        assert bar.maxinterval == 5.0

    def test_smoothing_stored(self):
        bar = tqdm([1], smoothing=0.5, disable=True)
        assert bar.smoothing == 0.5

    def test_leave_stored(self):
        bar = tqdm([1], leave=False, disable=True)
        assert bar.leave is False

    def test_leave_default_true(self):
        bar = tqdm([1], disable=True)
        assert bar.leave is True

    def test_ascii_stored(self):
        bar = tqdm([1], ascii=True, disable=True)
        assert bar.ascii is True

    def test_iterable_stored(self):
        data = [1, 2, 3]
        bar = tqdm(data, disable=True)
        assert bar.iterable is data


class TestTqdmUpdate:
    def test_update_increments_n(self):
        bar = tqdm(total=10, disable=True)
        assert bar.n == 0
        bar.update(1)
        assert bar.n == 1
        bar.update(3)
        assert bar.n == 4
        bar.close()

    def test_update_with_default_one(self):
        bar = tqdm(total=5, disable=True)
        bar.update()
        assert bar.n == 1
        bar.close()

    def test_update_negative(self):
        bar = tqdm(total=5, initial=5, disable=True)
        bar.update(-2)
        assert bar.n == 3
        bar.close()

    def test_n_advances_during_iteration(self):
        bar = tqdm([1, 2, 3], disable=True)
        seen = []
        for _ in bar:
            seen.append(bar.n)
        assert seen == [1, 2, 3]


class TestTqdmSetPostfix:
    def test_set_postfix_dict_style(self):
        bar = tqdm([1], disable=True)
        bar.set_postfix(loss=0.5, acc=0.9)
        assert bar.postfix is not None
        assert "loss" in bar.postfix
        assert "acc" in bar.postfix

    def test_set_postfix_string(self):
        bar = tqdm([1], disable=True)
        bar.set_postfix(ordered_dict={"loss": 0.5})
        assert bar.postfix is not None

    def test_postfix_via_constructor_dict(self):
        bar = tqdm([1], postfix={"loss": 0.1}, disable=True)
        assert bar.postfix is not None

    def test_postfix_via_constructor_string(self):
        bar = tqdm([1], postfix="msg", disable=True)
        assert bar.postfix is not None


class TestTqdmContextManager:
    def test_context_manager_returns_self(self):
        bar = tqdm(total=3, disable=True)
        with bar as b:
            assert b is bar
            b.update(1)
        assert bar.n == 1

    def test_context_manager_iteration(self):
        results = []
        with tqdm([1, 2, 3], disable=True) as bar:
            for x in bar:
                results.append(x)
        assert results == [1, 2, 3]


class TestTqdmClose:
    def test_close_does_not_raise(self):
        bar = tqdm([1], disable=True)
        bar.close()  # should not raise

    def test_close_idempotent(self):
        bar = tqdm([1], disable=True)
        bar.close()
        bar.close()


class TestTqdmFormat:
    def test_format_dict_contents(self):
        bar = tqdm([1], disable=True)
        d = bar.format_dict
        assert "n" in d
        assert "total" in d
        assert d["n"] == 0

    def test_format_meter_returns_string(self):
        bar = tqdm(total=10, disable=True)
        s = bar.format_meter(n=5, total=10, elapsed=1.0)
        assert isinstance(s, str)
        assert "50%" in s or " 50" in s

    def test_format_meter_zero_total(self):
        bar = tqdm(total=0, disable=True)
        s = bar.format_meter(n=0, total=0, elapsed=0.0)
        assert isinstance(s, str)

    def test_repr_returns_string(self):
        bar = tqdm(total=10, disable=True)
        r = repr(bar)
        assert isinstance(r, str)


class TestTqdmErrorsAndEdgeCases:
    def test_unknown_kwargs_raises_key_error(self):
        with pytest.raises(Exception):
            tqdm([1], totally_unknown_kwarg=True)

    def test_nested_kwarg_deprecated(self):
        with pytest.raises(Exception):
            tqdm([1], nested=True)

    def test_empty_iterable(self):
        bar = tqdm([], disable=True)
        assert bar.total == 0
        assert list(bar) == []

    def test_string_iterable(self):
        bar = tqdm("abc", disable=True)
        assert bar.total == 3
        assert list(bar) == ["a", "b", "c"]

    def test_range_iterable(self):
        bar = tqdm(range(10), disable=True)
        assert bar.total == 10
        assert len(bar) == 10

    def test_dict_iterable(self):
        d = {"a": 1, "b": 2, "c": 3}
        bar = tqdm(d, disable=True)
        assert bar.total == 3

    def test_none_iterable_with_total(self):
        bar = tqdm(total=5, disable=True)
        assert bar.total == 5
        assert bar.iterable is None
        bar.update(3)
        assert bar.n == 3
        bar.close()

    def test_bool_disable(self):
        assert tqdm([1], disable=True).disable is True
        buf = io.StringIO()
        b = tqdm([1], disable=False, file=buf, mininterval=0)
        assert b.disable is False
        b.close()
