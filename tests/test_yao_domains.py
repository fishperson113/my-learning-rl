from god_model.env.scenario import build_world
from god_model.env.valley import make_scenario


def test_yao_claims_follow_owner_and_habitat():
    config, _ = make_scenario(1504, clustered=True)
    world = build_world(config, seed=1504)
    clan = world._cultivators
    claims = clan.update_domains(world.terrain)
    assert {c["site"] for c in claims} == {"mountain_cave", "plains_hold"}
    assert not clan.update_domains(world.terrain)
    king = claims[0]["id"]
    x, y, _ = clan.domains[king]
    world.terrain[y, x] = 1
    assert clan.update_domains(world.terrain) == [
        {"type": "yao_domain_lost", "id": king, "x": x, "y": y}
    ]
    other = claims[1]["id"]
    person = clan.people[other]
    events = clan._death(world.qi, other, "combat", person.energy)
    assert any(e["type"] == "yao_domain_lost" for e in events)
    assert other not in clan.domains and other not in clan.yao
