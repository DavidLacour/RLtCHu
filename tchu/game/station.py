"""Station class representing a railway station."""

from dataclasses import dataclass
from functools import total_ordering


@total_ordering
@dataclass(frozen=True, slots=True)
class Station:
    """
    An immutable railway station in the tCHu network.

    Attributes:
        id: Unique non-negative station identifier
        name: Human-readable station name
    """

    id: int
    name: str

    def __post_init__(self):
        """Validate station data after initialization."""
        if self.id < 0:
            raise ValueError(f"Station id must be non-negative, got {self.id}")

    def __lt__(self, other: 'Station') -> bool:
        """Compare stations by id for sorting."""
        if not isinstance(other, Station):
            return NotImplemented
        return self.id < other.id

    def __str__(self) -> str:
        """Return the station name."""
        return self.name

    def __repr__(self) -> str:
        """Return a detailed representation."""
        return f"Station({self.id}, {self.name!r})"
