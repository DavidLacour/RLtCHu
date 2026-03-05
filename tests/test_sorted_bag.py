"""Tests for SortedBag implementation."""

import pytest
from tchu.game.sorted_bag import SortedBag, SortedBagBuilder


class TestSortedBagCreation:
    """Test SortedBag factory methods."""

    def test_empty_bag(self):
        bag = SortedBag()
        assert bag.is_empty()
        assert len(bag) == 0
        assert bag.size() == 0

    def test_of_single_element(self):
        bag = SortedBag.of("a")
        assert len(bag) == 1
        assert bag.count_of("a") == 1

    def test_of_multiple_elements(self):
        bag = SortedBag.of("a", "b", "a", "c", "a")
        assert len(bag) == 5
        assert bag.count_of("a") == 3
        assert bag.count_of("b") == 1
        assert bag.count_of("c") == 1

    def test_of_count(self):
        bag = SortedBag.of_count(5, "x")
        assert len(bag) == 5
        assert bag.count_of("x") == 5

    def test_of_count_zero(self):
        bag = SortedBag.of_count(0, "x")
        assert bag.is_empty()

    def test_of_count_negative_raises(self):
        with pytest.raises(ValueError):
            SortedBag.of_count(-1, "x")

    def test_from_iterable(self):
        bag = SortedBag.from_iterable(["a", "b", "a"])
        assert len(bag) == 3
        assert bag.count_of("a") == 2


class TestSortedBagQueries:
    """Test SortedBag query methods."""

    def test_contains(self):
        bag = SortedBag.of("a", "b", "c")
        assert "a" in bag
        assert "b" in bag
        assert "d" not in bag

    def test_contains_bag(self):
        big = SortedBag.of("a", "a", "b", "c")
        small = SortedBag.of("a", "b")
        empty = SortedBag()

        assert big.contains_bag(small)
        assert big.contains_bag(empty)
        assert not small.contains_bag(big)

    def test_get_index(self):
        bag = SortedBag.of("a", "b", "a", "c")  # sorted: a, a, b, c
        assert bag.get(0) == "a"
        assert bag.get(1) == "a"
        assert bag.get(2) == "b"
        assert bag.get(3) == "c"

    def test_get_index_out_of_range(self):
        bag = SortedBag.of("a", "b")
        with pytest.raises(IndexError):
            bag.get(2)
        with pytest.raises(IndexError):
            bag.get(-1)


class TestSortedBagIteration:
    """Test SortedBag iteration."""

    def test_iter(self):
        bag = SortedBag.of("c", "a", "b", "a")
        elements = list(bag)
        assert elements == ["a", "a", "b", "c"]  # sorted

    def test_unique(self):
        bag = SortedBag.of("c", "a", "b", "a")
        unique = list(bag.unique())
        assert unique == ["a", "b", "c"]  # sorted, no duplicates


class TestSortedBagOperations:
    """Test SortedBag set operations."""

    def test_union(self):
        bag1 = SortedBag.of("a", "b")
        bag2 = SortedBag.of("b", "c")
        union = bag1.union(bag2)
        assert len(union) == 4
        assert union.count_of("a") == 1
        assert union.count_of("b") == 2
        assert union.count_of("c") == 1

    def test_difference(self):
        bag1 = SortedBag.of("a", "a", "b", "c")
        bag2 = SortedBag.of("a", "c")
        diff = bag1.difference(bag2)
        assert len(diff) == 2
        assert diff.count_of("a") == 1
        assert diff.count_of("b") == 1
        assert diff.count_of("c") == 0

    def test_difference_empty_result(self):
        bag1 = SortedBag.of("a", "b")
        bag2 = SortedBag.of("a", "b", "c")
        diff = bag1.difference(bag2)
        assert diff.is_empty()

    def test_intersection(self):
        bag1 = SortedBag.of("a", "a", "b", "c")
        bag2 = SortedBag.of("a", "c", "c", "d")
        inter = bag1.intersection(bag2)
        assert len(inter) == 2
        assert inter.count_of("a") == 1
        assert inter.count_of("c") == 1


class TestSortedBagSubsets:
    """Test subset generation."""

    def test_subsets_of_size_0(self):
        bag = SortedBag.of("a", "b", "c")
        subsets = bag.subsets_of_size(0)
        assert len(subsets) == 1
        assert subsets[0].is_empty()

    def test_subsets_of_size_1(self):
        bag = SortedBag.of("a", "b", "c")
        subsets = bag.subsets_of_size(1)
        assert len(subsets) == 3

    def test_subsets_of_size_2(self):
        bag = SortedBag.of("a", "b", "c")
        subsets = bag.subsets_of_size(2)
        assert len(subsets) == 3  # ab, ac, bc

    def test_subsets_of_size_all(self):
        bag = SortedBag.of("a", "b", "c")
        subsets = bag.subsets_of_size(3)
        assert len(subsets) == 1
        assert subsets[0] == bag

    def test_subsets_of_size_too_large(self):
        bag = SortedBag.of("a", "b")
        subsets = bag.subsets_of_size(3)
        assert len(subsets) == 0

    def test_subsets_with_duplicates(self):
        bag = SortedBag.of("a", "a", "b")
        subsets = bag.subsets_of_size(2)
        # Should be: {a, a}, {a, b}
        assert len(subsets) == 2


class TestSortedBagConversions:
    """Test SortedBag conversion methods."""

    def test_to_list(self):
        bag = SortedBag.of("c", "a", "b")
        assert bag.to_list() == ["a", "b", "c"]

    def test_to_set(self):
        bag = SortedBag.of("a", "a", "b")
        assert bag.to_set() == {"a", "b"}


class TestSortedBagComparison:
    """Test SortedBag comparison and hashing."""

    def test_equality(self):
        bag1 = SortedBag.of("a", "b", "a")
        bag2 = SortedBag.of("a", "a", "b")
        assert bag1 == bag2

    def test_inequality(self):
        bag1 = SortedBag.of("a", "b")
        bag2 = SortedBag.of("a", "b", "b")
        assert bag1 != bag2

    def test_hash_equal_bags(self):
        bag1 = SortedBag.of("a", "b", "a")
        bag2 = SortedBag.of("a", "a", "b")
        assert hash(bag1) == hash(bag2)

    def test_usable_in_set(self):
        bag1 = SortedBag.of("a", "b")
        bag2 = SortedBag.of("a", "b")
        bag3 = SortedBag.of("a", "c")
        s = {bag1, bag2, bag3}
        assert len(s) == 2


class TestSortedBagBuilder:
    """Test SortedBagBuilder."""

    def test_empty_builder(self):
        builder = SortedBagBuilder()
        bag = builder.build()
        assert bag.is_empty()

    def test_add_single(self):
        builder = SortedBagBuilder()
        builder.add("a")
        builder.add("b")
        bag = builder.build()
        assert len(bag) == 2

    def test_add_with_count(self):
        builder = SortedBagBuilder()
        builder.add("a", 3)
        bag = builder.build()
        assert len(bag) == 3
        assert bag.count_of("a") == 3

    def test_add_all(self):
        builder = SortedBagBuilder()
        builder.add_all(["a", "b", "a"])
        bag = builder.build()
        assert len(bag) == 3

    def test_add_bag(self):
        existing = SortedBag.of("x", "y")
        builder = SortedBagBuilder()
        builder.add("a")
        builder.add_bag(existing)
        bag = builder.build()
        assert len(bag) == 3

    def test_chaining(self):
        bag = SortedBagBuilder().add("a").add("b", 2).add_all(["c"]).build()
        assert len(bag) == 4


class TestSortedBagStringRepresentation:
    """Test string representations."""

    def test_repr_empty(self):
        bag = SortedBag()
        assert repr(bag) == "SortedBag()"

    def test_str_empty(self):
        bag = SortedBag()
        assert str(bag) == "{}"

    def test_str_with_elements(self):
        bag = SortedBag.of("a", "a", "b")
        s = str(bag)
        assert "2xa" in s
        assert "b" in s
