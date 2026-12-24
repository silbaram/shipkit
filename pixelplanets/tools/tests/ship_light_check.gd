# Run in the battle example with a 32-heading fleet. Compare opposite sun directions
# against the normal and emission layers at the exact pixels of the sprite.
extends SceneTree

func _initialize():
	_check.call_deferred()

func _check():
	var vp := SubViewport.new()
	vp.size = Vector2i(320, 320)
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var sun := PointLight2D.new()
	var light := GradientTexture2D.new()
	light.gradient = Gradient.new()
	light.gradient.set_color(0, Color.WHITE)
	light.width = 1024
	light.height = 1024
	sun.texture = light
	sun.height = 100.0
	vp.add_child(sun)
	var checks := 0
	var correct := 0
	var lamps := 0
	var changed := 0
	for name in ["fighter_02", "fighter_03", "cruiser_02", "battleship_02"]:
		var ship = load("res://fleet/" + name + ".tscn").instantiate()
		ship.position = Vector2(160, 160)
		vp.add_child(ship)
		var normal: Image = ship.normal_map.get_image()
		var glow: Image = ship.material.get_shader_parameter("glow_map").get_image()
		for heading in [0.0, PI / 2]:
			ship.heading = heading
			var cell := Rect2i(ship.region_rect)
			for axis in [0, 1]:
				var before := Vector2i(correct, checks)
				var frames := []
				for side in [0, 1]:
					# Positive red points right, positive green points up (negative screen Y).
					var toward := Vector2.RIGHT if axis == 0 else Vector2.UP
					sun.position = ship.position + toward * (320.0 if side == 0 else -320.0)
					await RenderingServer.frame_post_draw
					await RenderingServer.frame_post_draw
					frames.append(vp.get_texture().get_image())
				for y in cell.size.y:
					for x in cell.size.x:
						var at := cell.position + Vector2i(x, y)
						var n := normal.get_pixelv(at)
						if n.a < 0.5:
							continue
						var screen := Vector2i(160, 160) + Vector2i(x, y) - cell.size / 2
						var delta: float = frames[0].get_pixelv(screen).get_luminance() - frames[1].get_pixelv(screen).get_luminance()
						if glow.get_pixelv(at).r > 0.5:
							lamps += 1
							changed += int(absf(delta) > 0.01)
						elif absf(n[axis] - 0.5) > 0.15 and absf(delta) > 0.01:
							checks += 1
							correct += int(delta * (n[axis] - 0.5) > 0)
				print(name, " axis ", axis, " ", Vector2i(correct, checks) - before)
		ship.free()
	print("LIGHT ", correct, "/", checks, " emission changes ", changed, "/", lamps)
	quit(0 if checks > 0 and lamps > 0 and correct >= checks * 0.99 and changed == 0 else 1)
