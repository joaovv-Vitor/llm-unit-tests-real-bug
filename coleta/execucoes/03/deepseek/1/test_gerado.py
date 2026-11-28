import io
import pytest
from tqdm import tqdm


def _make_file():
    return io.StringIO()


class TestTqdmIterable:
    def test_total_from_len(self):
        buf = _make_file()
        items = [1, 2, 3, 4, 5]
        pbar = tqdm(items, file=buf)
        assert pbar.total == len(items)
        pbar.close()

    def test_total_explicit(self):
        buf = _make_file()
        pbar = tqdm(total=100, file=buf)
        assert pbar.total == 100
        pbar.close()

    def test_total_inf_becomes_none(self):
        buf = _make_file()
        pbar = tqdm(total=float("inf"), file=buf)
        assert pbar.total is None
        pbar.close()

    def test_iteration_consumes_all(self):
        buf = _make_file()
        items = list(range(10))
        result = list(tqdm(items, file=buf))
        assert result == items

    def test_n_after_iteration(self):
        buf = _make_file()
        items = list(range(7))
        pbar = tqdm(items, file=buf)
        for _ in pbar:
            pass
        assert pbar.n == len(items)
        pbar.close()


class TestTqdmLen:
    def test_len_uses_iterable_len(self):
        buf = _make_file()
        items = [1, 2, 3]
        pbar = tqdm(items, file=buf)
        assert len(pbar) == 3
        pbar.close()

    def test_len_iterable_none_uses_total(self):
        buf = _make_file()
        pbar = tqdm(total=42, file=buf)
        assert len(pbar) == 42
        pbar.close()


class TestTqdmManualUpdate:
    def test_update_increments_n(self):
        buf = _make_file()
        pbar = tqdm(total=10, file=buf)
        pbar.update(3)
        assert pbar.n == 3
        pbar.update(4)
        assert pbar.n == 7
        pbar.close()

    def test_initial_sets_n(self):
        buf = _make_file()
        pbar = tqdm(total=10, initial=5, file=buf)
        assert pbar.n == 5
        assert pbar.last_print_n == 5
        pbar.close()


class TestTqdmDisabled:
    def test_disable_skips_display(self):
        buf = _make_file()
        pbar = tqdm(range(5), disable=True, file=buf)
        for _ in pbar:
            pass
        assert buf.getvalue() == ""

    def test_disable_preserves_attributes(self):
        buf = _make_file()
        pbar = tqdm(range(5), disable=True, file=buf)
        assert pbar.disable is True
        assert pbar.total == 5
        assert pbar.n == 0


class TestTqdmAttributes:
    def test_desc_default(self):
        buf = _make_file()
        pbar = tqdm(total=1, file=buf)
        assert pbar.desc == ""
        pbar.close()

    def test_desc_explicit(self):
        buf = _make_file()
        pbar = tqdm(total=1, desc="hello", file=buf)
        assert pbar.desc == "hello"
        pbar.close()

    def test_unit_default(self):
        buf = _make_file()
        pbar = tqdm(total=1, file=buf)
        assert pbar.unit == "it"
        pbar.close()

    def test_leave_default(self):
        buf = _make_file()
        pbar = tqdm(total=1, file=buf)
        assert pbar.leave is True
        pbar.close()


class TestTqdmErrors:
    def test_unknown_kwarg_raises(self):
        buf = _make_file()
        with pytest.raises(Exception):
            tqdm(total=1, file=buf, bogus_kwarg=123)


class TestTqdmPostfix:
    def test_postfix_dict(self):
        buf = _make_file()
        pbar = tqdm(total=1, postfix={"loss": 0.5}, file=buf)
        assert pbar.postfix is not None
        pbar.close()

    def test_set_postfix(self):
        buf = _make_file()
        pbar = tqdm(total=1, file=buf)
        pbar.set_postfix(foo="bar")
        assert pbar.postfix is not None
        pbar.close()


class TestTqdmContextManager:
    def test_context_manager_iterates(self):
        buf = _make_file()
        result = []
        with tqdm(total=3, file=buf) as pbar:
            for _ in range(3):
                result.append(1)
                pbar.update(1)
        assert len(result) == 3
        assert pbar.n == 3
