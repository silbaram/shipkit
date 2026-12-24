# Run in a battle comparison pack at its native 960 x 540 resolution.
# Compare two copies of one hull against the same frozen sky, without engine or firing FX.
extends SceneTree

const SKY := Vector2i(190, 145)
const PLANET := Vector2i(760, 375)
const HALF := Vector2i(150, 140)
const THRESHOLD := 24.0 / 255.0

func _initialize():
	_review.call_deferred()

func _capture() -> Image:
	for frame in 3:
		await RenderingServer.frame_post_draw
	return root.get_texture().get_image()

func _changed(a: Color, b: Color) -> bool:
	return maxf(absf(a.r - b.r), maxf(absf(a.g - b.g), absf(a.b - b.b))) >= THRESHOLD

func _review():
	root.size = Vector2i(960, 540)
	var game = load("res://battle.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	if not game.comparison:
		push_error("Expected a stack and oblique comparison pack")
		quit(1)
		return
	game.set_time(1.8)
	for s in game.ships:
		s.node.free()
	game.ships.clear()
	game.comparison.hide()
	var failures := 0
	for mode in ["fleet", "sheets"]:
		game._select(mode == "fleet")
		var layer: Node = game.stack_view if mode == "fleet" else game
		var path: String = "res://" + mode + "/"
		var background := await _capture()
		for row in game._read_index(path + "ships.json").ships:
			for pos in [SKY, PLANET]:
				game._spawn(layer, path + row.scene, 0)
				var ship = game.ships.back()
				ship.node.position = pos
				ship.node.heading = PI / 8
				ship.fx.hide()
			var shot := await _capture()
			var sky := 0
			var planet := 0
			var union_pixels := 0
			var clipped := false
			for y in range(-HALF.y, HALF.y):
				for x in range(-HALF.x, HALF.x):
					var a := SKY + Vector2i(x, y)
					var b := PLANET + Vector2i(x, y)
					var dark := _changed(shot.get_pixelv(a), background.get_pixelv(a))
					var bright := _changed(shot.get_pixelv(b), background.get_pixelv(b))
					if dark or bright:
						union_pixels += 1
						sky += int(dark)
						planet += int(bright)
						if x == -HALF.x or x == HALF.x - 1 or y == -HALF.y or y == HALF.y - 1:
							clipped = true
			print("CONTRAST ", mode, " ", row.name, " ", sky, " ", planet, " ", union_pixels)
			if clipped or not sky or not planet:
				failures += 1
			for s in game.ships:
				s.node.free()
			game.ships.clear()
	print("READABILITY failures ", failures)
	quit(int(failures > 0))
