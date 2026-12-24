# Check a bundle in a Godot project: put the bundles under res://planets/earth and
# res://planets/ringed, then run: godot --path . -s res://bundle_check.gd
extends SceneTree
var out = {}
func _initialize():
	_run()
func _run():
	await process_frame
	var cam = Camera2D.new(); cam.position = Vector2(0, 0); root.add_child(cam); cam.make_current()
	var cm = CanvasModulate.new(); cm.color = Color(0.25,0.25,0.3); root.add_child(cm)
	var light = PointLight2D.new()
	var g = GradientTexture2D.new(); g.fill = GradientTexture2D.FILL_RADIAL; g.fill_from = Vector2(0.5,0.5); g.fill_to = Vector2(1,0.5); g.width = 256; g.height = 256
	var gr = Gradient.new(); gr.set_color(0, Color.WHITE); gr.set_color(1, Color(1,1,1,0)); g.gradient = gr
	light.texture = g; light.texture_scale = 3.0; light.energy = 1.6; light.height = 40; light.position = Vector2(-120, -60)
	root.add_child(light)
	var earth = load("res://planets/earth/earth.tscn").instantiate(); earth.position = Vector2(-60, 0); root.add_child(earth)
	var ring = load("res://planets/ringed/ringed.tscn").instantiate(); ring.position = Vector2(70, 0); root.add_child(ring)
	var rows = []
	for z in [1.0, 2.0, 3.0, 5.0]:
		cam.zoom = Vector2(z, z)
		cam.position = earth.position if z > 1.5 else Vector2.ZERO
		var regions = []
		for k in 4:
			await create_timer(0.25).timeout
			regions.append(earth.region_rect.position)
		rows.append({"zoom": z, "size_index": earth.current_size_index(), "scale": earth.scale.x, "regions": str(regions)})
		root.get_texture().get_image().save_png("res://shot_zoom%d.png" % int(z))
	print(JSON.stringify(rows))
	for automatic in [true, false]:
		earth.auto_size = automatic
		for size in [60.0, 75.0]:
			earth.diameter = size
			await process_frame
			await process_frame
			if not is_equal_approx(earth.region_rect.size.x * earth.scale.x, size):
				push_error("Diameter change ignored within a sheet")
				quit(1)
				return
	quit()
