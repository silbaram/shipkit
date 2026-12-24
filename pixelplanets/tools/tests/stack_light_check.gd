# Three test voxels: two opposite normals and one emissive lamp.
extends SceneTree

const Stack = preload("res://tools/ships/stack_sprite.gd")

func _initialize():
	_verify.call_deferred()

func _verify():
	var vp := SubViewport.new()
	vp.size = Vector2i(160, 160)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var sun := DirectionalLight2D.new()
	sun.height = 0.15
	vp.add_child(sun)
	var color := Image.create(3, 1, false, Image.FORMAT_RGBA8)
	color.fill(Color(0.55, 0.48, 0.31, 1))
	var normals := Image.create(3, 1, false, Image.FORMAT_RGBA8)
	normals.set_pixel(0, 0, Color(0, 0.5, 0.5, 32.0 / 255))
	normals.set_pixel(1, 0, Color(1, 0.5, 0.5, 1))
	normals.set_pixel(2, 0, Color(1, 0.5, 0.5, 32.0 / 255))
	var obj := Stack.new()
	obj.atlas = ImageTexture.create_from_image(color)
	obj.surface = ImageTexture.create_from_image(normals)
	obj.stack_data = {"size": [3,1,1], "squash": 0.68, "columns": 1, "bounds": [[0,0,3,1]],
			"center_m": [0,0,0], "voxels_per_metre": 1.0, "metres_per_pixel": 1.0, "sockets_m": {}}
	obj.position = Vector2(80, 80)
	obj.scale = Vector2.ONE * 30
	vp.add_child(obj)
	var lamp := -1.0
	var failures := 0
	for pose in 4:
		obj.heading = pose * PI / 2
		var axis := obj.fire_vector() * 30
		for side in [-1, 1]:
			sun.rotation = obj.heading + side * PI / 2
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var image := vp.get_texture().get_image()
			var toward := image.get_pixelv(Vector2i(obj.position + axis * side)).get_luminance()
			var away := image.get_pixelv(Vector2i(obj.position - axis * side)).get_luminance()
			var current := image.get_pixel(80, 80).get_luminance()
			if lamp < 0:
				lamp = current
			if toward < away + 0.1 or current < 0.4 or absf(current - lamp) > 0.005:
				print(pose, " side ", side, " toward ", toward, " away ", away, " lamp ", current)
				failures += 1
	print("STACK LIGHT 8 checks, failures ", failures)
	quit(0 if failures == 0 else 1)
