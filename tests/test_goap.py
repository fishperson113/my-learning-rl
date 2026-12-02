from god_model.core.goap import Action, plan


def facts(*values):
    return frozenset(values)


def test_chooses_cheapest_reachable_plan_and_rechecks_real_cargo():
    steps = (
        Action("buy", facts("coin"), facts("stored"), 8),
        Action("gather", facts("food"), facts("cargo"), 1, facts("food")),
        Action("deliver", facts("cargo"), facts("stored"), 2, facts("cargo")),
    )
    assert plan(facts("coin","food"), facts("stored"), steps) == ("gather","deliver")
    assert plan(facts("cargo"), facts("stored"), steps) == ("deliver",)
    assert plan(facts(), facts("stored"), steps) is None
    assert plan(facts("stored"), facts("stored"), steps) == ()


def test_deleted_facts_cannot_fulfil_next_step_and_cycles_terminate():
    steps = (
        Action("leave", facts("home"), facts("away"), 1, facts("home")),
        Action("return", facts("away"), facts("home"), 1, facts("away")),
        Action("invalid", facts("away","home"), facts("done")),
    )
    assert plan(facts("home"), facts("done"), steps) is None


def test_budget_and_deterministic_ties():
    steps = (Action("first", facts(), facts("ready")), Action("second", facts(), facts("ready")),
             Action("finish", facts("ready"), facts("done")))
    assert plan(facts(), facts("done"), steps, max_states=1) is None
    assert plan(facts(), facts("done"), steps) == ("first","finish")
