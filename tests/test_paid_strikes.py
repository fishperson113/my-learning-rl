from types import SimpleNamespace

from god_model.core.combat import record_qi_strike
from god_model.core.cultivation import Realm


def test_attack_aura_records_each_paying_actor_at_contact():
    actor = SimpleNamespace(x=2, y=5, realm=Realm.FOUNDATION)
    defender = SimpleNamespace(x=3, y=5)
    event = {"type": "attack"}
    record_qi_strike(event, 12, actor, 0)
    assert "qi_strikes" not in event
    record_qi_strike(event, 12, actor, 4)
    record_qi_strike(event, 14, defender, 2)
    assert event["qi_strikes"] == [
        dict(id=12, x=2, y=5, realm="foundation", amount=4),
        dict(id=14, x=3, y=5, realm="", amount=2),
    ]
