from io import StringIO

import pytest
from tqdm import tqdm


class ShapedIterable:
    shape = (7, 2)

    def __iter__(self):
        return iter(("a", "b", "c"))

    def __len__(self):
        return 3


@pytest.mark.parametrize("disable", [False, True])
@pytest.mark.parametrize("total", [None, 10, float("inf")])
def test_len_uses_sized_iterable_even_with_explicit_total(disable, total):
    with tqdm(range(4), total=total, disable=disable, file=StringIO()) as progress:
        assert len(progress) == 4


def test_len_prefers_first_shape_dimension_to_iterable_length():
    with tqdm(ShapedIterable(), total=12, file=StringIO()) as progress:
        assert len(progress) == 7


@pytest.mark.parametrize("disable", [False, True])
def test_len_uses_explicit_total_for_unsized_iterable(disable):
    source = (item for item in ("a", "b", "c"))
    with tqdm(source, total=8, disable=disable, file=StringIO()) as progress:
        assert len(progress) == 8
        assert tuple(progress) == ("a", "b", "c")


@pytest.mark.parametrize("total", [None, float("inf")])
@pytest.mark.parametrize("manual", [False, True])
def test_len_raises_type_error_when_length_is_unknown(total, manual):
    source = None if manual else iter(range(3))
    with tqdm(source, total=total, file=StringIO()) as progress:
        with pytest.raises(TypeError):
            len(progress)


@pytest.mark.parametrize("total", [0, 5])
def test_len_returns_manual_total(total):
    with tqdm(total=total, file=StringIO()) as progress:
        assert len(progress) == total


def test_len_keeps_original_length_after_iterator_advances():
    with tqdm(range(3), file=StringIO()) as progress:
        iterator = iter(progress)
        assert next(iterator) == 0
        assert len(progress) == 3
        assert tuple(iterator) == (1, 2)


def test_iteration_preserves_item_identity_order_and_duplicates():
    first = object()
    second = object()
    with tqdm([first, second, first], file=StringIO()) as progress:
        iterator = iter(progress)
        assert next(iterator) is first
        assert next(iterator) is second
        assert next(iterator) is first
        with pytest.raises(StopIteration):
            next(iterator)


@pytest.mark.parametrize("disable", [True, None])
def test_disabled_bar_yields_values_without_writing_to_non_tty(disable):
    output = StringIO()
    with tqdm(range(3), disable=disable, file=output) as progress:
        assert tuple(progress) == (0, 1, 2)

    assert output.getvalue() == ""


def test_custom_format_displays_initial_count_and_inferred_total():
    output = StringIO()
    with tqdm(
        range(5),
        desc="Import",
        initial=2,
        unit="rows",
        bar_format="{desc}|{n}/{total}|{unit}",
        file=output,
        disable=False,
    ) as progress:
        assert len(progress) == 5
        assert "Import|2/5|rows" in output.getvalue()
