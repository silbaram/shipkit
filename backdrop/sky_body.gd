extends Node3D
# A star, planet or moon you can fly to and click. The kit uses a rotating sphere sampled
# on a pixel grid. External PixelPlanets packs still use the original sprite materials.
# - a quad through its centre facing the camera's position (not its view plane), as big as the sphere's outline seen
#   from the camera (an impostor: the cone of rays touching a sphere of radius R at distance d cuts that plane in a
#   circle of radius R / sqrt(1 - (R/d)^2), more than R up close), so the drawn disc is the sphere's outline anywhere
#   on screen (a view-plane billboard stays round while the sphere stretches towards the screen's edges);
# - an Area3D sphere of the same radius (input_ray_pickable) for clicks and rays;
# - the sprite size picked each frame from the disc's size on screen: the largest size whose pixels still cover
#   px_per_texel screen pixels each (shipkit.py pixel render with "pixels": [..] writes NAME.json and one image per size);
# - lit sprites (rendered with "normal_map": true) take the scene's DirectionalLight; stars get an additive halo.
# Sprites inside the project (res://, e.g. the benchmark's backdrop/bodies) load as imported textures (so an exported
# game has them); other paths (the trials' output folders) are read from the files at run time.

@export var sprites := ""                    # the NAME.json from shipkit.py pixel render, its images beside it
@export var radius_m := 1000.0
@export var px_per_texel := 2.0              # 2: the owner's pick; 4: coarse pixel look, 1: nearly smooth
@export var glow_color := Color(0, 0, 0, 0)  # stars: the halo's colour (alpha 0: none)
@export var glow_radius := 8.0               # the halo's reach in body radii
@export var sun_direction := Vector3(0.85, 0.15, 0.10)
@export var motion_speed := 1.0

# Shader index, seconds per turn, axis tilt about world X and Z in degrees.
const SURFACES := {
	"terran": [0, 480.0, 7.0, -19.0],
	"gas": [1, 320.0, 20.0, 13.0],
	"moon": [2, 1200.0, -3.0, -5.0],
	"star": [3, 210.0, 8.0, 11.0],
	"ice": [4, 680.0, 10.0, 8.0],
	"desert": [5, 530.0, 9.0, 12.0],
	"ocean": [6, 420.0, 7.0, -12.0],
	"lava": [7, 780.0, 5.0, 7.0],
}

var spec: Dictionary = {}
# Assigned from the layout even for sprite-only moons, which have no shadow casters.
var moon_host_kind := ""
var moon_number := 0
var blockers: Array = []
var light_tint := Color.WHITE
var sizes: Array = []        # NAME.json "sizes", smallest first: {pixels, cell, image, normal_map}
var size_px := 0             # the sprite size drawn now
var disc_px := 0.0           # the disc's diameter on screen (across; it stretches towards the screen's edges)
var _tex := {}
var _mat: StandardMaterial3D
var _quad: MeshInstance3D
var _glow: MeshInstance3D
var _surface: ShaderMaterial
var _phase := 0.0
var _period := 0.0
var _margin := 1.0
var _atmosphere := false
var _axis := Basis.IDENTITY
var _belt: MultiMeshInstance3D
var _rock_material: ShaderMaterial
var _belt_dust: MeshInstance3D
var _dust_material: ShaderMaterial
var _lane_starts := Vector3.ZERO
# Radii in planet radii, periods in seconds. The middle lane follows Belt
# itself. Its neighbours drift in the vertex shader within the same draw.
const BELT_RADII := [2.31, 2.12, 2.51]
const BELT_PERIODS := [960.0, 840.0, 1080.0]
const BELT_COUNT := 320
var _loops: MeshInstance3D
var _plasma: ShaderMaterial
var _seconds := 0.0

func _ready() -> void:
	var meta: Dictionary = _json(sprites)
	sizes = meta.sizes
	var asset := String(meta.get("surface", ""))
	var kind := String(spec.get("kind", asset)) if not asset.is_empty() else ""
	if SURFACES.has(kind):
		var cfg: Array = SURFACES[kind]
		_period = spec.get("period_s", cfg[1])
		var tilt: Array = spec.get("tilt_deg", [cfg[2], cfg[3]])
		_axis = Basis(Vector3.BACK, deg_to_rad(tilt[1])) * Basis(Vector3.RIGHT, deg_to_rad(tilt[0]))
		_atmosphere = asset == "terran"
		_margin = 1.14 if _atmosphere else (1.65 if kind == "star" else 1.055)
		_surface = ShaderMaterial.new()
		_surface.shader = preload("celestial.gdshader")
		_surface.set_shader_parameter("kind", cfg[0])
		_surface.set_shader_parameter("light_tint", Vector3(light_tint.r, light_tint.g, light_tint.b))
		_surface.set_shader_parameter("axis", _axis)
		var seed_text := String(meta.get("body_seed", "shipkit-1"))
		if kind == "star":
			_make_prominences(seed_text)
		if kind in ["terran","gas","ocean","desert","ice"]:
			_make_weather(seed_text,kind)
		if kind == "moon" and spec.has("orbit_m"):
			var material_id: int = {"rock":0, "ice":1, "volcanic":2}[spec.get("material","rock")]
			_surface.set_shader_parameter("moon_material", material_id)
			_surface.set_shader_parameter("meridian", float((seed_text + "/" + String(name)).hash() % 65536) / 65536.0)
		if kind == "gas" and meta.has("storm"):
			var s: Array = meta.storm
			_surface.set_shader_parameter("storm_center", Vector3(s[0], s[1], s[2]))
		if spec.has("ring") or (spec.is_empty() and kind == "gas"):
			var ring: Dictionary = spec.get("ring", {})
			var c: Array = ring.get("tint", [1,1,1])
			_surface.set_shader_parameter("ring_tint", Vector3(c[0],c[1],c[2]))
			_surface.set_shader_parameter("ring_width", float(ring.get("width",1.0)))
			_surface.set_shader_parameter("ring_opacity", float(ring.get("opacity",1.0)))
			_make_belt(seed_text if kind == "gas" else seed_text + "/" + kind)
		var field: String = spec.get("field", asset)
		_surface.set_shader_parameter("field", _load(sprites.get_base_dir().path_join(field + "_field.png")))
		_surface.set_shader_parameter("sun_direction", sun_direction.normalized())
		_quad = _add_quad(_surface)
	else:
		_make_sprite()
	if glow_color.a > 0.0:
		_make_glow()
	_make_pick()
	_use(sizes[0])

func _make_weather(seed_text: String, kind: String) -> void:
	var random := RandomNumberGenerator.new()
	random.seed = (seed_text + "/weather/" + kind).hash()
	var fronts := PackedVector4Array()
	var origin := random.randf()
	for i in 3:
		var u := fposmod(origin + i/3.0 + random.randf_range(-0.036,0.036),1.0)
		var v := 0.5 + random.randf_range(0.068,0.147) * (-1.0 if i%2 else 1.0)
		fronts.append(Vector4(u,v,random.randf_range(0.27,0.37),random.randf()))
	_surface.set_shader_parameter("fronts",fronts)

func has_storms() -> bool:
	return _surface != null and spec.get("kind","") in ["terran","ocean","gas"]

func set_lightning(on: bool) -> void:
	if has_storms():
		_surface.set_shader_parameter("lightning_enabled",on)

func _make_prominences(seed_text: String) -> void:
	var random := RandomNumberGenerator.new()
	random.seed = (seed_text + "/stellar-activity").hash()
	var sites := PackedVector4Array()
	var axes := PackedVector4Array()
	var origin := random.randf_range(0,TAU)
	# Twelve groups in two loose latitude bands. Keep gameplay RNG untouched.
	for i in 12:
		var lon := origin + (float(i)+random.randf_range(-0.32,0.32))*TAU/12.0
		var lat := random.randf_range(0.10,0.62) * (-1.0 if i%2 else 1.0)
		var pole := Vector3(sin(lon)*cos(lat),sin(lat),cos(lon)*cos(lat))
		var across := Vector3.UP.slide(pole).normalized().rotated(pole,random.randf_range(-1.28,1.28))
		sites.append(Vector4(pole.x,pole.y,pole.z,random.randf_range(0.64,1.21)))
		axes.append(Vector4(across.x,across.y,across.z,random.randf()))
	_plasma = ShaderMaterial.new()
	_plasma.shader = preload("prominence.gdshader")
	for mat in [_surface, _plasma]:
		mat.set_shader_parameter("temperature", int(spec.get("temperature_k",9800)))
		mat.set_shader_parameter("active_sites",sites)
		mat.set_shader_parameter("active_axes",axes)
	# One mesh for all strands. The shader expands the site index and strand
	# number into a curve using the same surface coordinates as the spots.
	var vertices := PackedVector3Array()
	var texcoords := PackedVector2Array()
	var indices := PackedInt32Array()
	const STEPS := 32
	for i in sites.size():
		for strand in [-1,0,1]:
			for k in STEPS+1:
				var j := vertices.size()
				for edge in 2:
					vertices.append(Vector3(i,strand,0))
					texcoords.append(Vector2(float(k)/STEPS,edge))
				if k > 0:
					indices.append_array(PackedInt32Array([j-2,j-1,j,j,j-1,j+1]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_TEX_UV] = texcoords
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	mesh.custom_aabb = AABB(Vector3.ONE*-1.55,Vector3.ONE*3.1)
	_loops = MeshInstance3D.new()
	_loops.name = "Prominences"
	_loops.mesh = mesh
	_loops.material_override = _plasma
	_loops.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_loops)

func _make_sprite() -> void:
	var lit: bool = sizes[0].get("normal_map") != null
	_mat = StandardMaterial3D.new()
	_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL if lit else BaseMaterial3D.SHADING_MODE_UNSHADED
	_mat.normal_enabled = lit
	_quad = _add_quad(_mat)

func _make_glow() -> void:
	if _surface:
		glow_radius *= 0.65
		glow_color *= Color(0.54, 0.64, 0.78)
	var g := Gradient.new()      # about exp(-5 r^2), black at the rim (black adds nothing)
	g.offsets = PackedFloat32Array([0.0, 0.1, 0.2, 0.35, 0.5, 0.7, 1.0])
	g.colors = PackedColorArray([Color(1, 1, 1), Color(0.95, 0.95, 0.95), Color(0.82, 0.82, 0.82),
			Color(0.54, 0.54, 0.54), Color(0.29, 0.29, 0.29), Color(0.09, 0.09, 0.09), Color(0, 0, 0)])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = 256
	t.height = 256
	var m := StandardMaterial3D.new()
	m.albedo_texture = t
	m.albedo_color = Color(glow_color, 1.0)
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.billboard_keep_scale = true
	_glow = _add_quad(m)

func _make_pick() -> void:
	var area := Area3D.new()
	area.name = "Pick"
	area.monitoring = false
	area.input_ray_pickable = true
	area.set_meta("body", self)
	var shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = radius_m
	shape.shape = sphere
	area.add_child(shape)
	add_child(area)

func _make_belt(seed_text: String) -> void:
	# One instanced mesh for the whole belt. No ship collisions or pick targets.
	var random := RandomNumberGenerator.new()
	random.seed = (seed_text + "/belt").hash()
	var rock := SphereMesh.new()
	rock.radial_segments = 7
	rock.rings = 3
	_rock_material = ShaderMaterial.new()
	_rock_material.shader = preload("asteroid.gdshader")
	_rock_material.set_shader_parameter("lane_edges",Vector2(
			(BELT_RADII[0]+BELT_RADII[1])*0.5,(BELT_RADII[0]+BELT_RADII[2])*0.5))
	rock.material = _rock_material
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = rock
	mm.instance_count = BELT_COUNT
	# The shader can move an outer rock beyond the mesh's initial bounds.
	mm.custom_aabb = AABB(Vector3(-2.65,-0.15,-2.65)*radius_m,Vector3(5.3,0.30,5.3)*radius_m)
	_lane_starts = Vector3(random.randf(),random.randf(),random.randf())*TAU
	var frost := 0.55 if spec.get("kind")=="ice" else 0.17
	for i in mm.instance_count:
		var lane := i%3
		# A coprime stride spreads the biggest rocks around each lane. Vary
		# the spacing smoothly to leave both clusters and open stretches.
		var slots := ceili((BELT_COUNT-lane)/3.0)
		var slot := (floori(i/3.0)*41)%slots
		var arc := TAU*(slot+random.randf_range(-0.12,0.12))/slots
		var angle := _lane_starts[lane]+arc+0.092*sin(arc*5.0)
		var radius: float = BELT_RADII[lane]+random.randf_range(-0.048,0.048)
		var height := clampf(random.randfn(0.0,0.024),-0.070,0.070)
		var p := Vector3(cos(angle)*radius,height,sin(angle)*radius)
		# Largest first so we can drop subpixel rocks without rebuilding the mesh.
		var rank := 1.0 - (i + random.randf()) / mm.instance_count
		var diameter := radius_m * (0.009 + 0.046 * pow(rank, 4.0))
		var shape := Basis.from_euler(Vector3(angle, random.randf()*TAU, random.randf()*TAU))
		shape = shape.scaled_local(Vector3(random.randf_range(1.0,1.30),
				random.randf_range(0.64,0.96),random.randf_range(0.82,1.04)) * diameter)
		mm.set_instance_transform(i, Transform3D(shape, p * radius_m))
		# RGB is the mineral tint and alpha selects stone, iron or ice.
		var choice := random.randf()
		var colour := Color("917e6f").lerp(Color("595462"),random.randf())
		if choice<frost:
			colour = Color("8bb5c8").lerp(Color("dbebec"),random.randf())
			colour.a = 1.0
		elif choice<frost+0.26:
			colour = Color("a26145").lerp(Color("d9ab76"),random.randf())
			colour.a = 0.5
		else:
			colour.a = 0.0
		mm.set_instance_color(i, colour)
		# Integer turns keep the spin continuous when the belt clock wraps.
		mm.set_instance_custom_data(i, Color(random.randf(), random.randf(), random.randf(), random.randf()))
	_belt = MultiMeshInstance3D.new()
	_belt.name = "Belt"
	_belt.multimesh = mm
	_belt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_belt)
	# The finer debris shares a single equatorial plane, with angular
	# density peaks at the same five clusters as each lane of rocks.
	_belt_dust = MeshInstance3D.new()
	_belt_dust.name = "Dust"
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE*5.3*radius_m
	_dust_material = ShaderMaterial.new()
	_dust_material.shader = preload("belt_dust.gdshader")
	_dust_material.render_priority = 1
	_dust_material.set_shader_parameter("radii",Vector3(BELT_RADII[0],BELT_RADII[1],BELT_RADII[2]))
	_dust_material.set_shader_parameter("frost",frost)
	plane.material = _dust_material
	_belt_dust.mesh = plane
	_belt_dust.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_belt.add_child(_belt_dust)
	var sun := sun_direction.normalized()
	for mat in [_rock_material,_dust_material]:
		mat.set_shader_parameter("light_tint",Vector3(light_tint.r,light_tint.g,light_tint.b))
		mat.set_shader_parameter("source",Vector4(sun.x,sun.y,sun.z,0.04)*100.0)

func has_surface() -> bool:
	return _surface != null

func _relative(body) -> Vector4:
	var v: Vector3 = (body.position - position) / radius_m
	return Vector4(v.x, v.y, v.z, body.radius_m / radius_m)

func set_lighting(star) -> void:
	sun_direction = (star.position - position).normalized()
	_surface.set_shader_parameter("sun_direction", sun_direction)
	_surface.set_shader_parameter("source", _relative(star))
	if _belt:
		_rock_material.set_shader_parameter("source",_relative(star))
		_dust_material.set_shader_parameter("source",_relative(star))
	if blockers.is_empty():
		return
	_surface.set_shader_parameter("occluder", _relative(blockers[0]))
	if blockers.size() > 1:
		_surface.set_shader_parameter("occluder_b", _relative(blockers[1]))

func sample_time(seconds: float) -> void:
	if not _surface:
		return
	_phase = fposmod(seconds * motion_speed / _period, 4.0)
	if _belt:
		var t := seconds * motion_speed
		var orbit := TAU * fposmod(t / BELT_PERIODS[0], 1.0)
		var inner := TAU*fposmod(t/BELT_PERIODS[1],1.0)-orbit
		var outer := TAU*fposmod(t/BELT_PERIODS[2],1.0)-orbit
		_belt.basis = _axis * Basis(Vector3.UP, orbit)
		var sphere := Vector4(global_position.x,global_position.y,global_position.z,radius_m)
		_rock_material.set_shader_parameter("parent_sphere",sphere)
		_dust_material.set_shader_parameter("parent_sphere",sphere)
		_dust_material.set_shader_parameter("drift",Vector3(0,inner,outer)-_lane_starts)
		_rock_material.set_shader_parameter("inner_lane", Basis(_axis.y,inner))
		_rock_material.set_shader_parameter("outer_lane", Basis(_axis.y,outer))
		_rock_material.set_shader_parameter("orbit", orbit)

func _process(delta: float) -> void:
	# Standalone body trials. In the game sky_system advances all bodies together.
	_seconds += delta
	sample_time(_seconds)
	project()

func project() -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var to := global_position - cam.global_position
	var d := to.length()
	var depth := to.dot(-cam.global_basis.z)
	# A nearby horizon can still cross the view after its centre passes behind the eye.
	var extent := radius_m * (2.0 if _belt else _margin) if _surface else 0.0
	_quad.visible = d > radius_m * 1.001 and depth > -extent
	if _glow:
		_glow.visible = _quad.visible
	if _loops and not _quad.visible:
		_loops.visible = false
	if d <= radius_m or (not _quad.visible and not _belt):
		return
	var half := radius_m / sqrt(1.0 - pow(radius_m / d, 2.0))
	var apparent_depth := maxf(depth, d * 0.4) if _surface else depth
	disc_px = half / (apparent_depth * tan(deg_to_rad(cam.fov) * 0.5)) * get_viewport().get_visible_rect().size.y
	if _belt:
		# The camera may still see the belt after looking past the planet.
		var cutoff := clampf((2.6 / disc_px - 0.009) / 0.046, 0.0, 1.0)
		var mm := _belt.multimesh
		var count := roundi(mm.instance_count * (1.0 - pow(cutoff, 0.25)))
		if mm.visible_instance_count != count:
			mm.visible_instance_count = count
		_belt_dust.visible = disc_px > 96.0
		if _belt_dust.visible:
			_dust_material.set_shader_parameter("strength",smoothstep(96.0,260.0,disc_px))
		if not _quad.visible:
			return
	if _loops:
		_loops.visible = disc_px > 48.0
		if _loops.visible:
			_loops.basis = (_axis * Basis(Vector3.UP, _phase*TAU)).scaled(Vector3.ONE*radius_m)
			_plasma.set_shader_parameter("phase",_phase)
			_plasma.set_shader_parameter("detail",smoothstep(48.0,148.0,disc_px))
	var pick: Dictionary = sizes[0]
	for s in sizes:
		if s.pixels * px_per_texel <= disc_px:
			pick = s
	if int(pick.pixels) != size_px:
		_use(pick)
	var z := -to / d                          # towards the camera; the sprite's up stays the camera's up
	var x := cam.global_basis.y.cross(z)
	x = x.normalized() if x.length_squared() > 1e-8 else cam.global_basis.x
	var margin := _margin if _surface else float(pick.cell) / float(pick.pixels)
	if _surface:
		if _atmosphere:
			margin += 0.42 * smoothstep(0.55, 1.0, radius_m / d)
		if _belt:
			# The outer ring fits inside a sphere of radius 2R. Its apparent
			# diameter grows faster than the disc as the camera approaches it.
			var ratio := radius_m / d
			margin = 2.0 * sqrt((1.0 - ratio*ratio) / maxf(0.04, 1.0 - 4.0*ratio*ratio))
			margin = maxf(margin, 2.0)
		_surface.set_shader_parameter("margin", margin)
		_surface.set_shader_parameter("phase", _phase)
		_surface.set_shader_parameter("radius_ratio", radius_m / d)
		_surface.set_shader_parameter("density", clampf(disc_px / px_per_texel, 16.0, 512.0))
	var w := 2.0 * half * margin
	_quad.global_transform = Transform3D(Basis(x * w, z.cross(x) * w, z * w), global_position)
	if _glow:      # just behind the body, so the body's sprite draws over it
		_glow.scale = Vector3.ONE * (2.0 * radius_m * glow_radius)
		_glow.global_position = global_position + to / d * radius_m

func _use(s: Dictionary) -> void:
	size_px = int(s.pixels)
	if _surface:
		_surface.set_shader_parameter("pixels", float(size_px))
		return
	if not _tex.has(size_px):
		var dir := sprites.get_base_dir()
		_tex[size_px] = [_load(dir.path_join(s.image)), _load(dir.path_join(s.normal_map)) if s.get("normal_map") else null]
	_mat.albedo_texture = _tex[size_px][0]
	if _tex[size_px][1]:
		_mat.normal_texture = _tex[size_px][1]

func _add_quad(m: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = QuadMesh.new()
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi

func _json(path: String) -> Dictionary:
	if ResourceLoader.exists(path):
		var j := load(path) as JSON
		if j:
			return j.data
	return JSON.parse_string(FileAccess.get_file_as_string(path))

func _load(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		return load(path) as Texture2D
	var img := Image.load_from_file(path)
	return ImageTexture.create_from_image(img) if img else null
