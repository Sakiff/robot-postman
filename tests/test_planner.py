from app.planner import NO_ROUTE, MapData, plan


def city(last_cost=15, alternative=False):
    roads = {"A": [("B", 12), ("C", 10)], "B": [], "C": [("B", last_cost)]}
    if alternative:
        roads["A"].append(("D", 8))
        roads["D"] = [("B", 18)]
    return MapData({"C", "D"} & roads.keys(), roads)


def test_s1_exact_energy():
    result = plan(MapData(set(), {"A": [("B", 10)], "B": []}), "A", "B", 10, 20)
    assert result["route"] == ["A", "B"]
    assert result["stops"][-1]["arrival"] == 0


def test_s2_recharge_after_arriving_empty():
    result = plan(city(), "A", "B", 10, 20)
    assert result["route"] == ["A", "C", "B"]
    assert result["charging_stops"] == ["C"]
    assert result["stops"][1] == {"node": "C", "arrival": 0, "departure": 20}
    assert result["stops"][-1]["arrival"] == 5


def test_s3_cannot_reach_charger():
    result = plan(city(), "A", "B", 9, 20)
    assert result == {"route": [], "stops": [], "charging_stops": [], "message": NO_ROUTE}


def test_s4_full_battery_is_insufficient():
    result = plan(city(last_cost=21), "A", "B", 10, 20)
    assert result["route"] == []
    assert result["message"] == NO_ROUTE


def test_s5_alternative_charger():
    result = plan(city(last_cost=21, alternative=True), "A", "B", 10, 20)
    assert result["route"] == ["A", "D", "B"]
    assert result["charging_stops"] == ["D"]
    assert result["stops"][1]["arrival"] == result["stops"][2]["arrival"] == 2


def test_revisit_junction_with_more_energy():
    roads = {"A": [("J", 2)], "J": [("C", 1), ("B", 8)], "C": [("J", 1)], "B": []}
    assert plan(MapData({"C"}, roads), "A", "B", 4, 10)["route"] == ["A", "J", "C", "J", "B"]


def test_zero_distance():
    assert plan(city(), "A", "A", 0, 20)["route"] == ["A"]


def test_starting_at_charger():
    result = plan(city(), "C", "B", 0, 20)
    assert result["charging_stops"] == ["C"]
    assert result["stops"][0]["departure"] == 20
