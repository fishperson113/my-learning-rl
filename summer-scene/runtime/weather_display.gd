extends RefCounted
## Shared presentation data for the weather menu, status line and atmospheric pass.

# Add one entry per front, in menu order. Keep shader and atlas slots stable for
# existing replays and art. Seasonal restrictions mirror the simulation rules.
const FRONTS := {
	"rain": {"label":"Mưa", "shader":2, "icon":0},
	"clear": {"label":"Trời quang", "short":"Quang", "shader":0, "icon":1},
	"cloudy": {"label":"Nhiều mây", "shader":1, "icon":2},
	"storm": {"label":"Giông", "shader":3, "icon":3, "storm_wind":true, "seasons":["summer","autumn"]},
	"fog": {"label":"Sương mù", "shader":4, "icon":4},
	"wind": {"label":"Gió mạnh", "shader":5, "icon":5, "wind":1.0},
	"heat": {"label":"Nắng nóng", "shader":6, "icon":6},
	"snow": {"label":"Tuyết", "shader":7, "icon":7},
	"blizzard": {"label":"Bão tuyết", "shader":8, "icon":7, "storm_wind":true, "seasons":["winter"]},
	"dust_storm": {"label":"Bão bụi", "shader":9, "icon":5, "storm_wind":true, "seasons":["spring","winter"]},
}

static func choices(season: String) -> Dictionary:
	var options := {}
	for key in FRONTS:
		var front: Dictionary = FRONTS[key]
		if not front.has("seasons") or season in front.seasons:
			options[key] = front.label
	return options

static func caption(key: String) -> String:
	var front: Dictionary = FRONTS.get(key,{})
	return front.get("short",front.get("label",key))

static func icon_slot(key: String) -> int:
	if key == "change_weather":
		return 8
	return FRONTS.get(key,{}).get("icon",-1)

static func wind_force(key: String, strength: float) -> float:
	var front: Dictionary = FRONTS.get(key,{})
	return strength if front.get("storm_wind",false) else float(front.get("wind",0.))
