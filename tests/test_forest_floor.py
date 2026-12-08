from god_model.env.valley import make_scenario


def test_forest_edges_and_fertility_match_the_seeded_display():
    old, original = make_scenario(16, clustered=True)
    new, floor = make_scenario(16, clustered=True, forest_wfc=True)
    assert floor == make_scenario(16, clustered=True, forest_wfc=True)[1]
    assert original != floor
    assert old["terrain"] == new["terrain"] and old["qi"] == new["qi"]
    width = len(new["terrain"][0])
    for i, soil in enumerate(floor):
        y, x = divmod(i, width)
        if original[i] <= 0:
            assert soil == original[i]
        if new["terrain"][y][x] == 0:
            assert new["trees"]["soil_fertility"][y][x] == 4 + abs(soil) // 8
        for j in (i - width if y else i, i - 1 if x else i):
            assert abs(max(soil, 0) - max(floor[j], 0)) <= 34
