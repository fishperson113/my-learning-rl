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


static func bake(cells: Array, grid: Vector2i) -> Dictionary:
	var outcrops := PackedInt32Array()
	var terrain := PackedByteArray(cells)
	for y in range(grid.y):
		for x in range(grid.x):
			var i := y * grid.x + x
			var id := int(cells[i])
			if id == 3:
				outcrops.append(i)
			var ford := id == 0 and y > 0 and y + 1 < grid.y and int(cells[i-grid.x]) == 1 and int(cells[i+grid.x]) == 1
			if ford:
				terrain[i] = 4
	return {"mask":dual_image(terrain,grid),"outcrops":outcrops,"ridges":_ridges(cells,grid)}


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
