extends ColorRect
## Derive the atmospheric pass from replay time so pausing and seeking stay exact.
var previous_regions: Array
var field: ImageTexture
var ice_key := ""
var ice_texture: ImageTexture

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	z_index = 4
	material = ShaderMaterial.new()
	material.shader = preload("res://runtime/valley_weather.gdshader")
	hide()

func present(board, fraction: float) -> void:
	var state: Dictionary = board.current_frame.get("weather",{})
	visible = not state.is_empty() and board.mode == "world"
	var months := ["spring","summer","autumn","winter"]
	var index := months.find(state.get("season",""))
	var weights := Vector4.ZERO
	if index >= 0 and visible:
		var blend := float(state.get("season_blend",1.))
		weights[(index+3)%4] = 1.-blend
		weights[index] = blend
	var sky := str(state.get("weather",""))
	if state.get("snowfall",false) and sky != "blizzard":
		sky = "snow"
	var strength := float(state.get("intensity",1. if sky=="storm" else 0.))
	var centre: Array = state.get("storm_center",[0,0])
	var bolt: Variant = state.get("lightning")
	material.set_shader_parameter("strength",strength)
	var origin: Array = state.get("storm_from",centre)
	var wind: Array = state.get("wind",[1,0])
	material.set_shader_parameter("front_wind",Vector2(wind[0],wind[1]))
	material.set_shader_parameter("centre",Vector2(origin[0],origin[1]).lerp(Vector2(centre[0],centre[1]),fraction)+Vector2(.5,.5))
	material.set_shader_parameter("bolt",Vector2(bolt.x+.5,bolt.y+.5) if bolt is Dictionary else Vector2(-100.,-100.))
	material.set_shader_parameter("surge",1.-fraction if bolt is Dictionary else 0.)
	var pack := float(state.get("snowpack",0))/12. if visible else 0.
	board.ground_material.set_shader_parameter("seasons",weights)
	board.ground_material.set_shader_parameter("cover",pack)
	var ice: String = state.get("surface_ice","") if visible else ""
	if ice != ice_key:
		ice_key = ice
		if not ice.is_empty():
			var pixels := Marshalls.base64_to_raw(ice)
			var img := Image.create_from_data(board.grid.x,board.grid.y,false,Image.FORMAT_L8,pixels)
			ice_texture = ImageTexture.create_from_image(img)
			board.ground_material.set_shader_parameter("ice_field",ice_texture)
	board.ground_material.set_shader_parameter("has_ice",not ice.is_empty())
	board.ground_material.set_shader_parameter("wetness",float(state.get("wetness",0.)) if visible else 0.)
	board.ground_material.set_shader_parameter("hot",float(visible and sky=="heat"))
	board.ground_material.set_shader_parameter("wind_force",float(visible) * (1. if sky=="wind" else strength if sky in ["storm","dust_storm","blizzard"] else 0.))
	board.ground_material.set_shader_parameter("sun_angle",sin(float(board.current_frame.get("tick",0)+fraction)*TAU/96.) if visible and index>=0 else 0.)
	if board.batch:
		board.batch.palette.set_shader_parameter("seasons",weights)
		board.batch.palette.set_shader_parameter("snow_cover",pack)
	material.set_shader_parameter("front",["clear","cloudy","rain","storm","fog","wind","heat","snow","blizzard","dust_storm"].find(sky))
	if not visible:
		return
	position = board.view_rect.position
	size = board.view_rect.size
	var regions: Array = state.rain
	if field == null or field.get_size() != Vector2(board.grid) or previous_regions != regions:
		var img := Image.create_empty(board.grid.x,board.grid.y,false,Image.FORMAT_L8)
		for storm in regions:
			var r: Array = storm.region
			img.fill_rect(Rect2i(int(r[0]),int(r[1]),int(r[2]),int(r[3])),Color.WHITE)
		field = ImageTexture.create_from_image(img)
		material.set_shader_parameter("rain_field",field)
		previous_regions = regions.duplicate(true)
	material.set_shader_parameter("grid",Vector2(board.grid))
	material.set_shader_parameter("view_size",size)
	material.set_shader_parameter("world_offset",position-board.map_origin)
	material.set_shader_parameter("tile",board.cell_size)
	material.set_shader_parameter("daylight",lerpf(state.daylight,state.next_light,fraction))
	material.set_shader_parameter("clock_ticks",float(board.current_frame.tick)+fraction)
