extends ColorRect
## Derive the atmospheric pass from replay time so pausing and seeking stay exact.
var previous_regions: Array
var field: ImageTexture

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	z_index = 4
	material = ShaderMaterial.new()
	material.shader = preload("res://runtime/valley_weather.gdshader")
	hide()

func present(board, fraction: float) -> void:
	var state: Dictionary = board.current_frame.get("weather",{})
	visible = not state.is_empty() and board.mode == "world"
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
