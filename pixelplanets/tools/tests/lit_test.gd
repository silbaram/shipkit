# Lights a planet spritesheet with an orbiting PointLight2D, using its normal map.
# godot --path . -s res://lit_test.gd -- color.png normal.png cell frames cols out_dir [use_normal]
extends SceneTree
func _initialize():
	var a = OS.get_cmdline_user_args()
	var col = Image.load_from_file(a[0]); var nrm = Image.load_from_file(a[1])
	var cell = int(a[2]); var frames = int(a[3]); var cols = int(a[4]); var out = a[5]
	var use_normal = a.size() < 7 or a[6] == "1"
	var vp = SubViewport.new(); vp.size = Vector2i(300, 300); vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var ct = CanvasTexture.new(); ct.diffuse_texture = ImageTexture.create_from_image(col)
	if use_normal: ct.normal_texture = ImageTexture.create_from_image(nrm)
	var s = Sprite2D.new(); s.texture = ct; s.region_enabled = true
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	s.scale = Vector2(240.0 / cell, 240.0 / cell); s.position = Vector2(150, 150)
	vp.add_child(s)
	var cm = CanvasModulate.new(); cm.color = Color(0.18, 0.18, 0.24); vp.add_child(cm)
	var gt = GradientTexture2D.new(); gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5); gt.fill_to = Vector2(1, 0.5); gt.width = 512; gt.height = 512
	var g = Gradient.new(); g.set_color(0, Color(1, 1, 1)); g.set_color(1, Color(1, 1, 1, 0)); gt.gradient = g
	var l = PointLight2D.new(); l.texture = gt; l.texture_scale = 2.0; l.energy = 1.6; l.height = 60.0
	l.color = Color(1.0, 0.95, 0.85)
	vp.add_child(l)
	DirAccess.make_dir_recursive_absolute(out)
	var n = 48
	for i in range(n):
		var f = i % frames
		s.region_rect = Rect2((f % cols) * cell, (f / cols) * cell, cell, cell)
		var ang = TAU * i / n
		l.position = Vector2(150, 150) + Vector2(cos(ang), sin(ang)) * 170.0
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%03d.png" % [out, i])
	quit()
