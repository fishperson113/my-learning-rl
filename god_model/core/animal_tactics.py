"""Short plans for a grounded pursuit or retreat already selected by utility AI."""

from .goap import Action, plan


def _action(name, requirement, effect, cost=1):
    return Action(name, frozenset([requirement]), frozenset([effect]), cost)


HUNT = (
    _action("pursue", "trail", "in_range", 2),
    _action("take_flank", "open_flank", "in_range"),
    _action("strike", "in_range", "hit"),
)
ESCAPE = (
    _action("scatter", "crowded", "opening"),
    _action("regroup", "herd_nearby", "opening", 2),
    _action("retreat", "clear_route", "opening", 3),
    _action("escape", "opening", "safer"),
)


def escape_step(choices, by_position, origin):
    """Only choose among legal flee steps that increase distance to nearby threats."""
    routes = {}
    for option in choices:
        if option.action != "flee":
            continue
        y, x = option.step
        density = len(by_position.get(option.step, ()))
        company = sum(len(by_position.get(cell, ())) for cell in
                      ((y-1,x), (y,x-1), (y,x+1), (y+1,x)) if cell != origin)
        routes[option.step] = density, company
    facts = {"clear_route"}
    if len(by_position.get(origin, ())) >= 3 or min(d for d, _ in routes.values()) < max(d for d, _ in routes.values()):
        facts.add("crowded")
    if any(company for _, company in routes.values()):
        facts.add("herd_nearby")
    sequence = plan(frozenset(facts), frozenset(["safer"]), ESCAPE)
    if sequence[0] == "regroup":
        step = max(routes, key=lambda cell: routes[cell][1] - 2 * routes[cell][0])
    else:
        step = min(routes, key=lambda cell: routes[cell][0])
    return step, sequence
