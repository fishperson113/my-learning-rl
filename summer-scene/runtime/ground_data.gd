extends RefCounted

static func dual_image(states: PackedByteArray, grid: Vector2i) -> Image:
	# A display tile straddles four simulation cells. Clamp its corners at world edges.
	var width := grid.x + 1
	var pixels := PackedByteArray()
	pixels.resize(width * (grid.y+1) * 4)
	for y in range(grid.y+1):
		var north := maxi(y-1,0) * grid.x
		var south := mini(y,grid.y-1) * grid.x
		for x in width:
			var west := maxi(x-1,0)
			var east := mini(x,grid.x-1)
			var i := (y*width+x)*4
			pixels[i] = states[north+west]
			pixels[i+1] = states[north+east]
			pixels[i+2] = states[south+west]
			pixels[i+3] = states[south+east]
	return Image.create_from_data(width,grid.y+1,false,Image.FORMAT_RGBA8,pixels)


static func terrain_mask(cells: Array, grid: Vector2i) -> Image:
	var terrain := PackedByteArray(cells)
	for y in range(1,grid.y-1):
		for x in grid.x:
			var i := y*grid.x+x
			if terrain[i]==0 and int(cells[i-grid.x])==1 and int(cells[i+grid.x])==1:
				terrain[i] = 4
	return dual_image(terrain,grid)


static func bake(cells: Array, grid: Vector2i) -> Dictionary:
	var outcrops := PackedInt32Array()
	for i in cells.size():
		if int(cells[i]) == 3:
			outcrops.append(i)
	return {"mask":terrain_mask(cells,grid),"outcrops":outcrops,"ridges":_ridges(cells,grid),
		"river_channels":_river_channels(PackedByteArray(cells),grid)}


static func _river_channels(terrain: PackedByteArray, grid: Vector2i) -> Image:
	# The valley rivers run north to south. Store the nearest channel's centre
	# and half-width, in map cells, so the surface can bend around each bank.
	var channels := Image.create(grid.x,grid.y,false,Image.FORMAT_RGF)
	for y in grid.y:
		var spans: Array[Vector2] = []
		var x := 0
		while x < grid.x:
			if terrain[y*grid.x+x] not in [1,4]:
				x += 1
				continue
			var start := x
			while x < grid.x and terrain[y*grid.x+x] in [1,4]:
				x += 1
			spans.append(Vector2((start+x)*.5,(x-start)*.5))
		var nearest := 0
		for col in grid.x:
			if spans.is_empty():
				channels.set_pixel(col,y,Color(col+.5,1.,0.))
				continue
			while nearest+1 < spans.size() and col+.5 > (spans[nearest].x+spans[nearest+1].x)*.5:
				nearest += 1
			channels.set_pixel(col,y,Color(spans[nearest].x,spans[nearest].y,0.))
	return channels


static func _ridges(terrain: Array, grid: Vector2i) -> Array:
	var ridges := []
	var buckets := {}
	for y in range(grid.y):
		for x in range(grid.x):
			var index := y * grid.x + x
			var pattern := (x * 19 + y * 7 + x * y * 11) % 23
			if int(terrain[index]) != 2 or pattern >= 7:
				continue
			var point := Vector2(x, y) + Vector2(sin(index * 1.83), cos(index * 2.72)) * 0.36
			var close_peak := false
			var bucket := Vector2i((point / 3.).floor())
			for dy in range(-1,2):
				for dx in range(-1,2):
					for peak: Vector2 in buckets.get(bucket+Vector2i(dx,dy),[]):
						if peak.distance_squared_to(point) < 4.6:
							close_peak = true
			if close_peak:
				continue
			if not buckets.has(bucket):
				buckets[bucket] = []
			buckets[bucket].append(point)
			var extent := Vector2(3.20 + pattern * 0.30, 2.72 + pattern * 0.31)
			ridges.append(Rect2(point, extent))
	return ridges
