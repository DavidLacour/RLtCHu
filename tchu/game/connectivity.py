"""StationConnectivity protocol for checking station connectivity."""

from typing import Protocol
from .station import Station


class StationConnectivity(Protocol):
    """
    Protocol for checking if two stations are connected.

    This is implemented by StationPartition to determine
    if a player's routes connect two stations.
    """

    def connected(self, s1: Station, s2: Station) -> bool:
        """
        Check if two stations are connected.

        Args:
            s1: First station
            s2: Second station

        Returns:
            True if the stations are connected, False otherwise
        """
        ...
