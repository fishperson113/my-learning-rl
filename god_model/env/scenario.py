"""Build a fresh frozen-core world from a JSON-compatible scenario."""

from god_model.core import CultivatorConfig, GridCore, HerbivoreRules, PredatorRules, TerrainRules, TreeRules


def build_world(config, *, seed):
    if config in ({"generator": "idle-valley-v1"}, {"generator": "idle-valley-v2"}):
        from .valley import make_scenario
        config, _ = make_scenario(seed, clustered=config["generator"] == "idle-valley-v2")
    elif config in ({"generator": "resource-valley-v1"}, {"generator": "resource-valley-v2"}):
        from .valley import make_scenario
        current_layout = config["generator"] == "resource-valley-v2"
        config, _ = make_scenario(seed, clustered=True, forest_wfc=current_layout)
        config["cultivators"]["settlement_resources"] = True
        config["cultivators"]["village_siting"] = current_layout
    elif config == {"generator": "stewardship-valley-v1"}:
        from .valley import make_stewardship_scenario
        config = make_stewardship_scenario(seed)
    constructors = {
        "rules": TerrainRules,
        "trees": TreeRules,
        "herbivores": HerbivoreRules,
        "predators": PredatorRules,
        "cultivators": CultivatorConfig,
    }
    unknown = config.keys() - constructors.keys() - {"terrain", "qi", "elevation"}
    if unknown:
        raise ValueError(f"Unknown world configuration: {sorted(unknown)}")
    layers = {
        name: constructor(**config[name])
        for name, constructor in constructors.items()
        if config.get(name) is not None
    }
    return GridCore(config["terrain"], config["qi"], seed=seed, elevation=config.get("elevation"), **layers)
