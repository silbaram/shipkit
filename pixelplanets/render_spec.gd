# Renders a PlanetSpec JSON to a PNG spritesheet (see examples/ and text-to-spec.md).
# Needs a real renderer (e.g. xvfb + opengl3), not the --headless dummy one:
#   godot --path . --rendering-driver opengl3 --rendering-method gl_compatibility -s res://render_spec.gd -- spec.json out.png
extends SceneTree

const SCENES = {
	"Terran Wet": "res://Planets/Rivers/Rivers.tscn",
	"Terran Dry": "res://Planets/DryTerran/DryTerran.tscn",
	"Islands": "res://Planets/LandMasses/LandMasses.tscn",
	"No atmosphere": "res://Planets/NoAtmosphere/NoAtmosphere.tscn",
	"Gas giant 1": "res://Planets/GasPlanet/GasPlanet.tscn",
	"Gas giant 2": "res://Planets/GasPlanetLayers/GasPlanetLayers.tscn",
	"Ice World": "res://Planets/IceWorld/IceWorld.tscn",
	"Lava World": "res://Planets/LavaWorld/LavaWorld.tscn",
	"Asteroid": "res://Planets/Asteroids/Asteroid.tscn",
	"Black Hole": "res://Planets/BlackHole/BlackHole.tscn",
	"Galaxy": "res://Planets/Galaxy/Galaxy.tscn",
	"Star": "res://Planets/Star/Star.tscn",
}

func _initialize():
	var args = OS.get_cmdline_user_args()
	var spec = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var out_path = args[1]
	_render(spec, out_path)

func _render(spec, out_path):
	var px = int(spec.get("pixels", 100))
	var vp = SubViewport.new()
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var planet = load(SCENES[spec["type"]]).instantiate()
	vp.add_child(planet)
	await process_frame  # let _ready() run
	var scale = planet.relative_scale
	vp.size = Vector2i(px * scale, px * scale)
	planet.set_pixels(px)
	# same placement as the app's GUI: the scenes are centred on their own anchors
	planet.position = px * 0.5 * (scale - 1) * Vector2(1, 1)
	planet.extended_seed = spec.get("extended_seed", false)
	planet.set_seed(int(spec.get("seed", 0)))
	var l = spec.get("light", [0.39, 0.39])
	planet.set_light(Vector2(l[0], l[1]))
	planet.set_rotates(float(spec.get("rotation", 0.0)))
	planet.set_dither(bool(spec.get("dither", true)))
	if spec.has("colors"):
		var cols = PackedColorArray()
		for c in spec["colors"]:
			cols.append(Color(c))
		planet.set_colors(cols)
	# "lighting": "flat" bakes no light direction into the colours, for use with a
	# normal map and real lights in the game: light from the front, no shadow side.
	if spec.get("lighting", "flat" if spec.get("normal_map", false) else "baked") == "flat":
		planet.set_light(Vector2(0.5, 0.5))
		for ch in planet.get_children():
			if ch.material == null:
				continue
			for u in ch.material.shader.get_shader_uniform_list():
				if u["name"] in ["light_border_1", "light_border_2", "light_border"]:
					ch.material.set_shader_parameter(u["name"], 2.0)
	for layer in spec.get("extra", {}):
		var node = planet.get_node(layer)
		for k in spec["extra"][layer]:
			node.material.set_shader_parameter(k, spec["extra"][layer][k])
	for layer in spec.get("layers", {}):
		planet.get_node(layer).visible = bool(spec["layers"][layer])

	var ex = spec.get("export", {"frames": 1, "columns": 1, "margin": 0})
	var frames = int(ex.get("frames", 1)); var cols_n = int(ex.get("columns", 1)); var rows = ceili(frames / float(cols_n))
	var cell = int(px * scale)
	var sheet = Image.create(cell * cols_n, cell * rows, false, Image.FORMAT_RGBA8)
	planet.override_time = true
	for i in range(frames):
		planet.set_custom_time(i / float(frames))
		await RenderingServer.frame_post_draw
		var img = vp.get_texture().get_image()
		sheet.blit_rect(img, Rect2i(0, 0, cell, cell), Vector2i((i % cols_n) * cell, (i / cols_n) * cell))
	quit(sheet.save_png(out_path))
