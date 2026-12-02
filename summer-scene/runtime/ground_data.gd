extends RefCounted

static func bake(cells: Array, grid: Vector2i) -> Dictionary:
	var outcrops := PackedInt32Array()
	var mask := Image.create_empty(grid.x, grid.y, false, Image.FORMAT_RGB8)
	for y in range(grid.y):
		for x in range(grid.x):
			var i := y * grid.x + x
			var id := int(cells[i])
			if id == 3:
				outcrops.append(i)
			var ford := id == 0 and y > 0 and y + 1 < grid.y and int(cells[i-grid.x]) == 1 and int(cells[i+grid.x]) == 1
			mask.set_pixel(x, y, Color(float(id == 1), float(id >= 2), float(ford)))
	return {"mask":mask,"outcrops":outcrops,"ridges":_ridges(cells,grid)}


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
			var extent := Vector2(2.65 + pattern * 0.26, 2.35 + pattern * 0.28)
			ridges.append(Rect2(point, extent))
	return ridges
