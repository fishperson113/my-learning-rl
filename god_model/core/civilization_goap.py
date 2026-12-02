"""Ground short GOAP plans in actual valley stores, plants, people and sects."""
from .goap import Action, plan
from .settlement_life import faction
from .utility import Choice


SUPPLY = (
    Action("reach_tree", frozenset({"food_tree"}), frozenset({"at_tree"}), removes=frozenset({"at_store"})),
    Action("harvest_food", frozenset({"at_tree","food_tree"}), frozenset({"cargo"})),
    Action("reach_store", frozenset({"store"}), frozenset({"at_store"}), removes=frozenset({"at_tree"})),
    Action("deposit_food", frozenset({"at_store","store","cargo"}), frozenset({"supplied"})),
)
SITE_GOALS = {"village_burn", "sect_raid", "demonic_drain", "fight", "recover", "village_defend", "found_sect"}


def supply_order(world, person, key, paths, trees, risks):
    if (not world.config.village_food_growth or not world.civ.has_surplus(world, person)
            or trees is None or trees.food is None):
        return None
    stores = [(spot,site) for spot,site in world.villages.items() if spot in paths
              and site not in world.civ.repair_at and
              world.village_food.get(spot,0) < 8 * world.config.village_food_growth]
    if not stores:
        return None
    carrying = world.civ.cargo.get(key, 0) > 0
    last = world.civ.routes.get(key)
    home, site = min(stores, key=lambda pair: (not last or last[0] != pair[1],
                                                paths[pair[0]][0], pair[0]))
    tree = None
    if not carrying:
        plants = [spot for spot in paths if trees.food[spot] and
                  abs(spot[0]-home[0]) + abs(spot[1]-home[1]) <= 4]
        if not plants:
            return None
        tree = min(plants, key=lambda spot: (not last or last[1] != int(trees.ids[spot]),
                                              paths[spot][0] + risks[spot], spot))
    target = home if carrying else tree
    score = (1.15 if carrying else .90) - .06 * paths[target][0] - risks[target]
    return Choice("supply_village", score, target_id=site), home, tree


def ground_supply(world, key, pos, order, paths, trees):
    goal, home, tree = order
    cargo = world.civ.cargo.get(key,0)
    facts = {"store"}
    if cargo:
        facts.add("cargo")
    if tree is not None and trees.ids[tree] and trees.food[tree]:
        facts.add("food_tree")
        if pos == tree:
            facts.add("at_tree")
    if pos == home:
        facts.add("at_store")
    sequence = plan(frozenset(facts), frozenset({"supplied"}), SUPPLY)
    if not sequence:
        return Choice("idle",0)
    stage = sequence[0]
    world.civ.routes[key] = (goal.target_id, int(trees.ids[tree]) if tree is not None else None)
    world.civ.plans[key] = (goal.action, stage, goal.target_id)
    if stage in ("reach_tree", "reach_store"):
        move = paths[tree if stage == "reach_tree" else home][1]
        return Choice(stage, goal.score, step=move, target_id=goal.target_id)
    return Choice(stage, goal.score, target_id=goal.target_id)


def ground_site(world, key, choice, pos, paths, acted, width):
    action, target_id = choice.action, choice.target_id
    if action not in SITE_GOALS:
        return choice
    if action == "found_sect":
        site = divmod(-target_id - 1, width)
        reach = 0
    elif action in ("fight", "demonic_drain"):
        if target_id not in world.people or (action == "fight" and target_id in acted):
            return Choice("idle",0)
        target = world.people[target_id]
        site = target.y, target.x
        reach = world.melee_range if action == "fight" else 1
    else:
        sites = world.villages if action in ("village_burn","village_defend") else {}
        site = next((point for point, site_id in sites.items() if site_id == target_id), None)
        if site is None and action in ("recover", "sect_raid"):
            site = next((point for point,(site_id,_) in world.sects.items() if site_id == target_id), None)
            if site is None and action == "recover":
                site = next((point for point,site_id in world.villages.items() if site_id == target_id), None)
        reach = 0
    if site not in paths:
        return Choice("idle",0)
    facts = {"target"}
    if paths[site][0] <= reach:
        facts.add("in_range")
    actions = (Action("reach_site", frozenset({"target"}), frozenset({"in_range"})),
               Action(action, frozenset({"target","in_range"}), frozenset({"done"})))
    # If the guard can already see the raider at the alarmed village, intercept now.
    intercept = None
    if action == "village_defend":
        for other_id,other in world.people.items():
            if other.realm is None or other_id in acted or faction(other_id) != "demonic":
                continue
            near_village = abs(other.y - site[0]) + abs(other.x - site[1]) <= 2
            in_reach = abs(other.y - pos[0]) + abs(other.x - pos[1]) <= world.melee_range
            if near_village and in_reach:
                intercept = other_id
                facts.add("interceptable")
                break
        if intercept is not None:
            actions = (Action("intercept", frozenset({"interceptable"}), frozenset({"done"})),) + actions
    sequence = plan(frozenset(facts),frozenset({"done"}),actions)
    if not sequence:
        return Choice("idle",0)
    stage = sequence[0]
    world.civ.plans[key] = (action, stage, target_id)
    if stage == "intercept":
        return Choice("fight",choice.score,target_id=intercept)
    return Choice(action,choice.score,paths[site][1] if stage == "reach_site" else None,
                  target_id,choice.use_mana)
