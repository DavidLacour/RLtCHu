"""SortedBag - An immutable sorted multiset implementation."""

from __future__ import annotations
from collections import Counter
from typing import TypeVar, Generic, Iterator, Iterable, Callable, List, Set, Optional
from functools import total_ordering
import itertools

T = TypeVar('T')


@total_ordering
class SortedBag(Generic[T]):
    """
    An immutable sorted multiset (bag with multiplicities).

    Elements are stored sorted and can appear multiple times.
    All operations return new instances, never modifying the original.
    """

    __slots__ = ('_counts', '_size', '_sorted_keys')

    def __init__(self, counts: Optional[Counter[T]] = None):
        """
        Private constructor. Use factory methods instead.

        Args:
            counts: Counter of elements to multiplicities
        """
        if counts is None:
            counts = Counter()
        # Filter out zero/negative counts and create sorted keys
        self._counts: Counter[T] = Counter({k: v for k, v in counts.items() if v > 0})
        self._size: int = sum(self._counts.values())
        # Sort keys for consistent ordering
        try:
            self._sorted_keys: tuple = tuple(sorted(self._counts.keys()))
        except TypeError:
            # If elements aren't comparable, use insertion order
            self._sorted_keys = tuple(self._counts.keys())

    # === Factory Methods ===

    @classmethod
    def of(cls, *elements: T) -> SortedBag[T]:
        """Create a SortedBag from the given elements.

        If a single dict is passed, it's interpreted as element -> count mapping.
        Otherwise, elements are counted individually.
        """
        if len(elements) == 1 and isinstance(elements[0], dict):
            # Interpret dict as element -> count mapping
            return cls(Counter(elements[0]))
        return cls(Counter(elements))

    @classmethod
    def of_count(cls, count: int, element: T) -> SortedBag[T]:
        """Create a SortedBag with 'count' copies of 'element'."""
        if count < 0:
            raise ValueError("count must be non-negative")
        if count == 0:
            return cls()
        return cls(Counter({element: count}))

    @classmethod
    def from_iterable(cls, iterable: Iterable[T]) -> SortedBag[T]:
        """Create a SortedBag from an iterable."""
        return cls(Counter(iterable))

    @classmethod
    def of_list(cls, elements: List[T]) -> SortedBag[T]:
        """Create a SortedBag from a list (alias for from_iterable for Java compatibility)."""
        return cls(Counter(elements))

    # === Basic Queries ===

    def __len__(self) -> int:
        """Return the total number of elements (counting multiplicities)."""
        return self._size

    def size(self) -> int:
        """Return the total number of elements (counting multiplicities)."""
        return self._size

    def is_empty(self) -> bool:
        """Return True if the bag contains no elements."""
        return self._size == 0

    def count_of(self, element: T) -> int:
        """Return the number of occurrences of the element."""
        return self._counts.get(element, 0)

    def __contains__(self, element: T) -> bool:
        """Return True if the element is in the bag."""
        return element in self._counts

    def contains_bag(self, other: SortedBag[T]) -> bool:
        """Return True if this bag contains all elements of the other bag."""
        for elem, count in other._counts.items():
            if self._counts.get(elem, 0) < count:
                return False
        return True

    # === Element Access ===

    def get(self, index: int) -> T:
        """Return the element at the given index (considering multiplicities)."""
        if index < 0 or index >= self._size:
            raise IndexError(f"index {index} out of range for bag of size {self._size}")

        current = 0
        for key in self._sorted_keys:
            count = self._counts[key]
            if current + count > index:
                return key
            current += count

        raise IndexError("index out of range")  # Should never reach here

    def __getitem__(self, index: int) -> T:
        """Return the element at the given index."""
        return self.get(index)

    # === Iteration ===

    def __iter__(self) -> Iterator[T]:
        """Iterate over all elements (repeating by multiplicity)."""
        for key in self._sorted_keys:
            for _ in range(self._counts[key]):
                yield key

    def unique(self) -> Iterator[T]:
        """Iterate over unique elements (each appearing once)."""
        return iter(self._sorted_keys)

    # === Set Operations ===

    def union(self, other: SortedBag[T]) -> SortedBag[T]:
        """Return a new bag containing all elements from both bags."""
        new_counts = self._counts + other._counts
        return SortedBag(new_counts)

    def difference(self, other: SortedBag[T]) -> SortedBag[T]:
        """Return a new bag with elements of other removed from this bag."""
        new_counts = self._counts - other._counts
        return SortedBag(new_counts)

    def intersection(self, other: SortedBag[T]) -> SortedBag[T]:
        """Return a new bag with the minimum count of each element."""
        new_counts = self._counts & other._counts
        return SortedBag(new_counts)

    # === Subset Generation ===

    def subsets_of_size(self, size: int) -> List[SortedBag[T]]:
        """
        Generate all subsets of the given size.

        Args:
            size: The exact size of subsets to generate

        Returns:
            List of all possible subsets of the given size
        """
        if size < 0:
            raise ValueError("size must be non-negative")
        if size > self._size:
            return []
        if size == 0:
            return [SortedBag()]

        # Convert to list with repetitions for combination generation
        elements = list(self)

        # Use set to avoid duplicates (since elements can repeat)
        seen: Set[tuple] = set()
        result: List[SortedBag[T]] = []

        for combo in itertools.combinations(elements, size):
            # Create a hashable key for the combination
            combo_tuple = tuple(sorted(combo))
            if combo_tuple not in seen:
                seen.add(combo_tuple)
                result.append(SortedBag.of(*combo))

        return result

    def subsets(self) -> List[SortedBag[T]]:
        """Generate all possible subsets of this bag."""
        result: List[SortedBag[T]] = []
        for size in range(self._size + 1):
            result.extend(self.subsets_of_size(size))
        return result

    # === Conversions ===

    def to_list(self) -> List[T]:
        """Convert to a list (with repetitions)."""
        return list(self)

    def to_set(self) -> Set[T]:
        """Convert to a set (unique elements only)."""
        return set(self._sorted_keys)

    def to_counter(self) -> Counter[T]:
        """Return a copy of the internal Counter."""
        return Counter(self._counts)

    # === Comparison ===

    def __eq__(self, other: object) -> bool:
        """Return True if both bags have the same elements with same multiplicities."""
        if not isinstance(other, SortedBag):
            return NotImplemented
        return self._counts == other._counts

    def __lt__(self, other: SortedBag[T]) -> bool:
        """Compare bags lexicographically."""
        if not isinstance(other, SortedBag):
            return NotImplemented
        return list(self) < list(other)

    def __hash__(self) -> int:
        """Return hash based on contents."""
        return hash(tuple(sorted(self._counts.items())))

    # === String Representation ===

    def __repr__(self) -> str:
        """Return a string representation."""
        if self.is_empty():
            return "SortedBag()"
        elements = ", ".join(repr(e) for e in self)
        return f"SortedBag.of({elements})"

    def __str__(self) -> str:
        """Return a human-readable string."""
        if self.is_empty():
            return "{}"
        parts = []
        for key in self._sorted_keys:
            count = self._counts[key]
            if count == 1:
                parts.append(str(key))
            else:
                parts.append(f"{count}x{key}")
        return "{" + ", ".join(parts) + "}"


class SortedBagBuilder(Generic[T]):
    """Builder for creating SortedBag instances incrementally."""

    def __init__(self):
        self._counts: Counter[T] = Counter()

    def add(self, element: T, count: int = 1) -> SortedBagBuilder[T]:
        """Add 'count' copies of the element."""
        if count < 0:
            raise ValueError("count must be non-negative")
        if count > 0:
            self._counts[element] += count
        return self

    def add_all(self, elements: Iterable[T]) -> SortedBagBuilder[T]:
        """Add all elements from the iterable."""
        self._counts.update(elements)
        return self

    def add_bag(self, bag: SortedBag[T]) -> SortedBagBuilder[T]:
        """Add all elements from another bag."""
        self._counts.update(bag._counts)
        return self

    def size(self) -> int:
        """Return the current size of the builder."""
        return sum(self._counts.values())

    def build(self) -> SortedBag[T]:
        """Build and return the SortedBag."""
        return SortedBag(Counter(self._counts))
