"""Short plans for a grounded pursuit or retreat already selected by utility AI."""

import random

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


def escape_step(choices, by_position, origin, *, variation=None):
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
    scores = {cell: (company if sequence[0] == "regroup" else 0) -
              (2 if sequence[0] == "regroup" else 1) * density
              for cell, (density, company) in routes.items()}
    best_score = max(scores.values())
    tied = [cell for cell, score in scores.items() if score == best_score]
    step = tied[0]
    if variation is not None:
        rng = random.Random(variation)
        if sequence[0] == "scatter":
            # A companion can take the same opening; heavily occupied routes still lose.
            openings = sorted(cell for cell, score in scores.items() if score >= best_score-1)
            step = rng.choices(openings, weights=[3 if scores[c] == best_score else 1 for c in openings])[0]
        elif len(tied) > 1:
            step = rng.choice(sorted(tied))
    return step, sequence
