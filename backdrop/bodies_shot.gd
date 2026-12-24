extends SceneTree
# Stars, planets and moons you can fly to and click (sky_body.gd: PixelPlanets sprites) at real places in front of the
# smooth sky (made with --hide-sun: the star is a body, and the light comes from it), with a small shipkit fleet
# (fleet.gd), inside a `shipkit.py bench` project. bodies_test.py sets it up.
# args: SKY_DIR BODIES_DIR OUT_PREFIX [--texel=2] [--ships=a,b,c]
#   BODIES_DIR: star.json, gas.json, terran.json, moon.json from shipkit.py pixel render with "pixels": [..] (+ images)
#   --texel: screen pixels a sprite pixel covers at least (2: the owner's pick; 4: coarse pixel look, 1: nearly smooth)
# Writes OUT_PREFIX_0..3.png (far: behind the fleet, the planets ahead lit from the side; star: from the fleet towards
# the star; mid: 6 radii from the terran planet; near: 2 radii, a frigate by the camera in both) and prints
# "BODIES_SHOT {json}": per view and body the sprite size drawn, the disc on screen (across), picking (rays through
# the disc's centre and through points at .9 and 1.15 of the way to the sphere's true outline towards the screen's
# centre: hit, hit, miss; "covered" when a nearer body is in front), what a mouse click on its centre selects (the
# viewport's physics picking: the body's Area3D, or a ship in front of it); draw calls in the far view without and
# with the bodies; the sprite size drawn flying in to the terran planet from 60 to 1.2 radii.

const Fleet := preload("res://backdrop/fleet.gd")
const Body := preload("res://backdrop/sky_body.gd")
# name: [direction from the fleet, distance m, radius m]; the moon circles the terran planet
const LAYOUT := {
	"star": [Vector3(0.85, 0.15, 0.10), 150000.0, 6000.0],
	"gas": [Vector3(0.385, 0.125, -0.92), 55000.0, 5000.0],
	"terran": [Vector3(-0.485, -0.092, -0.87), 12000.0, 1800.0],
}
const MOON := [Vector3(2880, 1060, 815), 350.0]
const VIEWS := ["far", "star", "mid", "near"]

var bodies := {}
var clicked: Node = null

func _initialize() -> void:
	var args: Array[String] = []
	var names: Array = Fleet.SHIPS.duplicate()
	var texel := 2.0
	for x in OS.get_cmdline_user_args():
		if x.begins_with("--ships="):
			names = Array(x.trim_prefix("--ships=").split(",", false))
		elif x.begins_with("--texel="):
			texel = float(x.trim_prefix("--texel="))
		else:
			args.append(x)
	var sky_dir := args[0]
	var bd := args[1]
	root.size = Vector2i(1280, 720)
	# sky (smooth) and the star's light
	var p: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(sky_dir.path_join("params.json")))
	var mat := ShaderMaterial.new()
	mat.shader = load("res://backdrop/skybox_faces.gdshader")
	for f in ["front", "back", "left", "right", "top", "bottom"]:
		mat.set_shader_parameter("f_" + f, ImageTexture.create_from_image(Image.load_from_file(sky_dir.path_join(f + ".png"))))
	var sky := Sky.new()
	sky.sky_material = mat
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.45
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	var sun_col := Color(1, 1, 1)
	if p.get("sun") != null:
		sun_col = Color(p.sun.color[0], p.sun.color[1], p.sun.color[2])
	var star_dir: Vector3 = LAYOUT.star[0].normalized()
	var light := DirectionalLight3D.new()
	light.light_color = sun_col.lerp(Color.WHITE, 0.5)
	light.light_energy = 1.3
	root.add_child(light)
	light.look_at_from_position(Vector3.ZERO, -star_dir, Vector3.UP)
	# bodies
	for n in LAYOUT:
		var b := _body(bd.path_join(n + ".json"), LAYOUT[n][0].normalized() * LAYOUT[n][1], LAYOUT[n][2], texel)
		if n == "star":
			b.set("glow_color", sun_col.lerp(Color.WHITE, 0.35))
		bodies[n] = b
	bodies["moon"] = _body(bd.path_join("moon.json"), bodies.terran.position + MOON[0], MOON[1], texel)
	for n in bodies:
		root.add_child(bodies[n])
	root.physics_object_picking = true
	# the fleet, and a frigate to fly by the camera in the close views
	var placed := Fleet.build(root, names)
	var near_ship: Array = Fleet.ship("frigate_01")
	if not near_ship.is_empty():
		root.add_child(near_ship[0])
		near_ship[0].visible = false
	var cam := Camera3D.new()
	cam.fov = 55.0
	cam.near = 0.1
	cam.far = 400000.0
	root.add_child(cam)
	cam.current = true
	await process_frame       # the root enters the tree after _initialize: the bodies' _ready (their Pick areas) ran now
	for n in bodies:
		var area: Area3D = bodies[n].get_node("Pick")
		area.input_event.connect(_on_click.bind(bodies[n]))
	var box := Fleet.bounds(root.get_node("Fleet")) if not placed.is_empty() else AABB(Vector3.ZERO, Vector3.ONE * 50)
	var c := box.get_center()
	var r := box.size.length() * 0.5
	var terran: Node3D = bodies.terran
	var v := (-terran.position.normalized() - star_dir * 0.15).normalized()   # from the fleet's side: lit from the right
	var result := {"texel": texel, "views": {}}
	for i in VIEWS.size():
		if i == 0:
			var d := Vector3(0, -0.05, -1).normalized()
			cam.position = c - d * r * 2.0 + Vector3.UP * r * 0.25
			cam.look_at(c, Vector3.UP)
		elif i == 1:
			cam.position = c - star_dir * r * 1.6 + Vector3.UP * r * 0.2
			cam.look_at(c + star_dir * r * 0.5, Vector3.UP)
		else:
			var R: float = LAYOUT.terran[2]
			cam.position = terran.position + v * R * (6.0 if i == 2 else 2.0)
			cam.look_at(terran.position + Vector3.UP * R * 0.15, Vector3.UP)
			if not near_ship.is_empty():      # a frigate flying past, 60 m ahead, heading for the planet
				var s: Node3D = near_ship[0]
				var b := cam.global_basis
				s.position = cam.position - b.z * 60.0 - b.x * 14.0 - b.y * 7.0
				s.look_at(terran.position, Vector3.UP)
				s.visible = true
		if i == 0:
			result["draws"] = await _draws()
		for k in 4:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(args[2] + "_%d.png" % i)
		await physics_frame
		result.views[VIEWS[i]] = await _picks(cam)
	# flying in to the terran planet: the sprite size drawn at these distances (in radii)
	var R: float = LAYOUT.terran[2]
	if not near_ship.is_empty():
		near_ship[0].visible = false
	result["approach"] = []
	for k in [60.0, 40.0, 25.0, 16.0, 10.0, 6.0, 4.0, 3.0, 2.0, 1.5, 1.2]:
		cam.position = terran.position + v * R * k
		cam.look_at(terran.position, Vector3.UP)
		await process_frame
		result.approach.append([k, terran.get("size_px"), snappedf(terran.get("disc_px"), 0.1)])
	print("BODIES_SHOT ", JSON.stringify(result))
	quit()

func _body(sprites: String, pos: Vector3, radius: float, texel: float) -> Node3D:
	var b := Node3D.new()
	b.set_script(Body)
	b.set("sprites", sprites)
	b.set("radius_m", radius)
	b.set("px_per_texel", texel)
	b.position = pos
	b.name = sprites.get_file().get_basename()
	return b

# draw calls, objects, primitives with the bodies hidden and shown
func _draws() -> Dictionary:
	var out := {}
	for shown in [false, true]:
		for n in bodies:
			bodies[n].visible = shown
		for k in 4:
			await process_frame
		out["with bodies" if shown else "without"] = {
				"draws": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
				"objects": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
				"primitives": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)}
	return out

func _on_click(_cam: Node, event: InputEvent, _at: Vector3, _normal: Vector3, _shape: int, body: Node) -> void:
	if event is InputEventMouseButton and event.pressed:
		clicked = body

# per body on screen: sprite size, disc, rays (areas only) through its centre and .9 and 1.15 of the way to the
# sphere's outline towards the screen's centre: hit, hit, miss ("covered": a nearer body took the ray, "WRONG: ...");
# and a mouse click on its centre
func _picks(cam: Camera3D) -> Dictionary:
	var space := root.world_3d.direct_space_state
	var vp := Vector2(root.size)
	var out := {}
	for n in bodies:
		var b: Node3D = bodies[n]
		if cam.is_position_behind(b.global_position):
			continue
		var at := cam.unproject_position(b.global_position)
		var toward := (vp * 0.5 - at).normalized() if (vp * 0.5 - at).length() > 1.0 else Vector2.RIGHT
		# the outline: where rays from the camera touch the sphere, on the side towards the screen's centre
		var e := cam.global_position
		var u := (b.global_position - e).normalized()
		var dist := e.distance_to(b.global_position)
		var r: float = b.get("radius_m")
		var w := cam.project_position(at + toward * 10.0, dist) - b.global_position
		w = (w - u * w.dot(u)).normalized()
		var ca := sqrt(1.0 - pow(r / dist, 2.0))
		var edge := cam.unproject_position(e + u * dist * ca * ca + w * r * ca)
		var hits := []
		for k in [0.0, 0.9, 1.15]:
			var px: Vector2 = at + (edge - at) * k
			if px.x < 0 or px.y < 0 or px.x >= vp.x or px.y >= vp.y:
				hits.append("off screen")
				continue
			var o := cam.project_ray_origin(px)
			var q := PhysicsRayQueryParameters3D.create(o, o + cam.project_ray_normal(px) * 400000.0)
			q.collide_with_areas = true
			q.collide_with_bodies = false
			var h := space.intersect_ray(q)
			var got: Node = h.collider.get_meta("body") if h and h.collider.has_meta("body") else null
			if got == b:
				hits.append("hit" if k < 1.0 else "WRONG: hit")
			elif got and e.distance_to(got.global_position) < dist:
				hits.append("covered")      # a nearer body in front of it: right
			else:
				hits.append("miss" if k > 1.0 else "WRONG: miss")
		if hits[0] == "off screen":
			continue
		out[n] = {"sprite_px": b.get("size_px"), "disc_px": snappedf(b.get("disc_px"), 0.1), "picks": hits,
				"edge_px": snappedf((edge - at).length(), 0.1), "click": await _click(at)}
	return out

# what a left click at px selects through the viewport's physics picking: a body's name, a ship's, or ""
func _click(px: Vector2) -> String:
	clicked = null
	var ship := ""
	for pressed in [true, false]:
		var ev := InputEventMouseButton.new()
		ev.button_index = MOUSE_BUTTON_LEFT
		ev.pressed = pressed
		ev.position = px
		ev.global_position = px
		root.push_input(ev)
		await physics_frame
		await process_frame
	if clicked:
		return clicked.name
	# not a body: was it a ship in front? (a ray against bodies only, as the picking does)
	var q := PhysicsRayQueryParameters3D.create(root.get_camera_3d().project_ray_origin(px),
			root.get_camera_3d().project_ray_origin(px) + root.get_camera_3d().project_ray_normal(px) * 400000.0)
	var h := root.world_3d.direct_space_state.intersect_ray(q)
	if h:
		ship = "ship " + str(h.collider.get_parent().name)
	return ship
