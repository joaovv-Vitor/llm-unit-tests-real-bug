from unittest.mock import Mock

import pytest

from tqdm.contrib import tenumerate


@pytest.mark.parametrize(
    ("items", "expected"),
    [
        ([], []),
        (["a"], [(0, "a")]),
        (["a", "b", "a"], [(0, "a"), (1, "b"), (2, "a")]),
    ],
)
def test_enumerates_lists(items, expected):
    assert list(tenumerate(items, disable=True)) == expected


def test_enumerates_generator_lazily():
    consumed = []

    def values():
        for value in ("a", "b"):
            consumed.append(value)
            yield value

    result = tenumerate(values(), disable=True)

    assert consumed == []
    assert next(result) == (0, "a")
    assert consumed == ["a"]
    assert list(result) == [(1, "b")]


def test_wraps_regular_iterable_before_enumerating():
    items = ["original"]
    wrapper = Mock(return_value=iter(["first", "second"]))

    result = tenumerate(
        items, start=7, tqdm_class=wrapper, desc="items", disable=True
    )

    wrapper.assert_called_once_with(items, 7, desc="items", disable=True)
    assert list(result) == [(0, "first"), (1, "second")]


@pytest.mark.parametrize(
    ("total", "expected_total"), [(None, 2), (0, 2), (10, 10)]
)
def test_enumerates_numpy_array_with_coordinate_tuples(total, expected_total):
    np = pytest.importorskip("numpy")
    array = np.array([[10, 20, 30], [40, 50, 60]])
    wrapper = Mock(side_effect=lambda iterable, **kwargs: iterable)

    result = tenumerate(array, total=total, tqdm_class=wrapper, disable=True)

    wrapper.assert_called_once()
    assert wrapper.call_args.kwargs == {"total": expected_total, "disable": True}
    assert list(result) == [
        ((0, 0), 10),
        ((0, 1), 20),
        ((0, 2), 30),
        ((1, 0), 40),
        ((1, 1), 50),
        ((1, 2), 60),
    ]
