"""Build a fresh frozen-core world from a JSON-compatible scenario."""

from god_model.core import CultivatorConfig, GridCore, HerbivoreRules, PredatorRules, TerrainRules, TreeRules


def build_world(config, *, seed):
    if config == {"generator": "idle-valley-v1"}:
        from .valley import make_scenario
        config, _ = make_scenario(seed)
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
    unknown = config.keys() - constructors.keys() - {"terrain", "qi"}
    if unknown:
        raise ValueError(f"Unknown world configuration: {sorted(unknown)}")
    layers = {
        name: constructor(**config[name])
        for name, constructor in constructors.items()
        if config.get(name) is not None
    }
    return GridCore(config["terrain"], config["qi"], seed=seed, **layers)
