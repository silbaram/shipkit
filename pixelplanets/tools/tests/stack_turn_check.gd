# Run with a fighter cache, initial angle and name. Measure visible area at game size.
extends "res://tools/ships/stack_view.gd"

func _open():
	super._open()
	root.size = Vector2i(720, 440)
	root.transparent_bg = true
	actual = 1.0
	var last := 0.0
	var changes := []
	var first := PackedByteArray()
	for degree in range(361):
		angle = deg_to_rad(degree)
		_refresh()
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image().get_region(Rect2i(328, 188, 64, 64))
		var area := 0.0
		for y in 64:
			for x in 64:
				area += image.get_pixel(x, y).a
		if area < 20 or area > 2000 or (degree == 360 and image.get_data() != first):
			push_error("Unexpected fighter at %s degrees, area %s" % [degree, area])
			quit(1)
			return
		if degree == 0:
			first = image.get_data()
		else:
			changes.append(absf(area - last))
		last = area
	changes.sort()
	print("TURN ", name_tag, " median ", changes[180], " p95 ", changes[341], " max ", changes.back())
	await _resolved_nozzles()

func _resolved_nozzles():
	# Inspect the final scaled image on the dark background, not the internal buffer.
	root.transparent_bg = false
	var stationary := await _sweep([1, 2, 4], false)
	var moving := await _sweep([0.5, 1.0, 1.2, 1.44, 1.728, 2.0, 2.48832, 4.0], true)
	quit(0 if stationary and moving else 1)

func _sweep(zooms: Array, moving: bool) -> bool:
	var missed := 0
	var samples := 0
	for factor in zooms:
		actual = float(factor)
		for degree in range(225, 316):
			angle = deg_to_rad(degree)
			_refresh()
			if moving:
				stack.position += Vector2(fposmod(degree * 0.37, 1.0), fposmod(degree * 0.19, 1.0))
			sun.enabled = false
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var image := root.get_texture().get_image()
			for key in stack.sockets:
				if not key.begins_with("socket_engine_"):
					continue
				var point := composite.position + stack.to_global(stack.socket_position(key))
				var p := Vector2i(point.floor())
				var peak := 0.0
				for dx in range(-1, 2):
					for dy in range(-1, 2):
						peak = maxf(peak, image.get_pixelv(p + Vector2i(dx, dy)).v)
				samples += 1
				if peak <= 0.53:
					if missed < 5:
						print("Dim nozzle ", key, " zoom ", factor, " angle ", degree, " peak ", peak)
					missed += 1
	print("RESOLVED ", name_tag, " moving ", moving, " samples ", samples, " dark nozzles ", missed)
	return samples > 0 and missed == 0
