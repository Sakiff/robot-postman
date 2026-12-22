"""Energy-aware search, independent of HTTP and storage."""

from collections import deque
from dataclasses import dataclass

NO_ROUTE = "Çatdırılma üçün mümkün marşrut yoxdur"


@dataclass
class MapData:
    chargers: set[str]
    roads: dict[str, list[tuple[str, int]]]


def plan(city: MapData, start: str, end: str, energy: int, capacity: int) -> dict:
    """Search in number-of-roads order. Inputs are validated by the caller."""
    first = (start, capacity if start in city.chargers and start != end else energy)
    queue = deque([first])
    # A predecessor and arrival charge are enough to reconstruct each stop.
    previous = {first: None}
    arrival = {first: energy}
    while queue:
        state = queue.popleft()
        node, remaining = state
        if node == end:
            stops = []
            while state is not None:
                place, departure = state
                stops.append({"node": place, "arrival": arrival[state], "departure": departure})
                state = previous[state]
            stops.reverse()
            return {
                "route": [s["node"] for s in stops],
                "stops": stops,
                "charging_stops": [s["node"] for s in stops if s["departure"] > s["arrival"]],
                "message": None,
            }

        for target, cost in city.roads[node]:
            if cost > remaining:
                continue
            left = remaining - cost
            next_state = (target, capacity if target in city.chargers and target != end else left)
            if next_state in previous:
                continue
            previous[next_state] = state
            arrival[next_state] = left
            queue.append(next_state)

    return {"route": [], "stops": [], "charging_stops": [], "message": NO_ROUTE}
