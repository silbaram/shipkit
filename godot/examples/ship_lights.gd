extends Node3D
# Example: a shipkit ship's lamps as glowing flares, the way films and anime show ships: steady red (port) and green
# (starboard) nav lights, a white stern light, beacons (red; amber on civil ships) that blink in turn, white strobes
# that flash. Not part of the add-on: copy it and change it to taste.
#
# Use: add a Node3D to an imported ship scene (a shipkit GLB imported with the add-on), beside the ship node (a child
# of the scene root), and give it this script. It reads the light sockets once (nodes socket_light_N, extras light,
# color, size_m, blink: README "불빛") and draws all of the ship's flares with one MultiMesh, so one draw call:
# camera-facing quads added on top of the picture (additive), blinking in the shader from TIME and each socket's
# blink [period, time on, phase] (seconds; no blink = steady), never smaller than min_px pixels, so a far ship still
# shows its lights. The hull hides the flares behind it (depth test); a nav or stern lamp facing away fades out.
# A WorldEnvironment with glow on makes them bloom (energy above 1).
#
# Keep this node beside the ship node, not under it: beyond the far-mesh distance the add-on hides the ship node and
# everything under it (visibility_parent), and lights should stay on there.

## The ship node (extras shipkit = 1). Empty: the first one under this node's parent.
@export var ship: Node3D
## Flare size, in lens sizes (extras size_m), by kind of lamp.
@export var size_by_kind := {"nav": 5.0, "stern": 5.0, "beacon": 6.0, "strobe": 8.0}
## Brightness; above 1 sets off the WorldEnvironment's glow.
@export var energy := 3.0
## Smallest flare on screen, in pixels.
@export var min_px := 3.0
## Optional distant engine light. The prototype supplies a faction tint.
## Leave transparent to render the original navigation lights alone.
@export var engine_tint := Color.TRANSPARENT
## Forward of the sockets in their own frame: -Z with the add-on's default import option shipkit/forward, +Z with
## "+Z", +X with "+X (as exported)" (as in turret_aim.gd).
@export var forward := Vector3(0, 0, -1)
## Lights on or off.
@export var lights_on := true:
	set(v):
		lights_on = v
		if _mmi: _mmi.visible = v

var lamps: Array[Dictionary] = []      # {socket, light, color, size, blink}
var _mmi: MultiMeshInstance3D
# Compile the identical program once. Each ship keeps its own material,
# uniforms and per-socket data, even when two fleets use different settings.
static var _flare_shader: Shader

const SHADER := """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform float energy = 3.0;
uniform float min_px = 3.0;
varying vec4 tint;
void vertex() {
	vec3 c = (MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;          // the lamp, in view space
	float d = max(-c.z, 0.001);
	// Some renderers invert clip-space Y. The physical pixel size stays positive.
	float mpp = d / (0.5 * VIEWPORT_SIZE.y * abs(PROJECTION_MATRIX[1][1]));
	float s = max(length(MODEL_MATRIX[0].xyz), min_px * mpp);             // flare size: instance scale, or min_px
	vec3 to_cam = normalize(-c);
	vec3 face = normalize((MODELVIEW_MATRIX * vec4(0.0, 0.0, -1.0, 0.0)).xyz);
	bool engine = INSTANCE_CUSTOM.w > 1.5;
	float look = INSTANCE_CUSTOM.w > 0.5 ? smoothstep(-0.3, 0.15, dot(face, to_cam)) : 1.0;   // directional lamps
	if (engine) {
		// Fade in as the projected hull shrinks and out again under the tactical icon.
		float span = length(MODEL_MATRIX[0].xyz) / mpp;
		float small = (1.0 - smoothstep(16.0, 50.0, span)) * smoothstep(2.0, 8.0, span);
		look = smoothstep(0.12, 0.68, dot(face, to_cam)) * small * COLOR.a;
		s = max(min_px, 8.0) * mpp;
	}
	float p = INSTANCE_CUSTOM.x, on = 1.0;
	if (p > 0.0) {                                                         // blink: on for INSTANCE_CUSTOM.y of every p s
		float t = mod(TIME - INSTANCE_CUSTOM.z, p);
		on = smoothstep(0.0, 0.02, t) * (1.0 - smoothstep(INSTANCE_CUSTOM.y, INSTANCE_CUSTOM.y + 0.04, t));
	}
	tint = vec4(COLOR.rgb, on * look);
	c += to_cam * s * (engine ? 0.18 : 0.5);
	POSITION = PROJECTION_MATRIX * vec4(c + vec3(VERTEX.xy * s, 0.0), 1.0);
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0; float r2 = dot(q, q);
	float core = exp(-r2 * 40.0), halo = exp(-r2 * 7.0) * 0.22;
	float rays = (exp(-abs(q.x) * 60.0) + exp(-abs(q.y) * 60.0)) * exp(-r2 * 4.0) * 0.12;
	float a = (core + halo + rays) * (1.0 - smoothstep(0.85, 1.0, sqrt(r2)));
	ALBEDO = (tint.rgb * a + vec3(core * 0.5)) * energy * tint.a;         // a white-hot middle
}
"""

func _ready() -> void:
	if ship == null:
		ship = _find_ship(get_parent())
	if ship == null:
		push_warning("ship_lights: no shipkit ship found")
		return
	for n in ship.find_children("socket_light_*", "Node3D", true, false):
		var x = n.get_meta("extras") if n.has_meta("extras") else {}
		if not (x is Dictionary) or not x.has("light"):
			continue
		var c: Array = x.get("color", [1, 1, 1])
		lamps.append({"socket": n, "light": x.light, "color": Color(c[0], c[1], c[2]),
				"size": float(x.get("size_m", 0.1)), "blink": x.get("blink", [])})
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	var quad := QuadMesh.new()
	var mat := ShaderMaterial.new()
	if not _flare_shader:
		_flare_shader = Shader.new()
		_flare_shader.code = SHADER
	mat.shader = _flare_shader
	mat.set_shader_parameter("energy", energy)
	mat.set_shader_parameter("min_px", min_px)
	quad.material = mat
	mm.mesh = quad
	var engines: Array[Node] = []
	if engine_tint.a > 0.0 and ship is MeshInstance3D:
		engines = ship.find_children("socket_engine_*", "Node3D", true, false)
	mm.instance_count = lamps.size() + engines.size()
	var inv := global_transform.affine_inverse()
	for i in lamps.size():
		var l: Dictionary = lamps[i]
		var s: Node3D = l.socket
		var size: float = l.size * float(size_by_kind.get(l.light, 5.0))
		mm.set_instance_transform(i, inv * _flare_transform(s, size))
		mm.set_instance_color(i, l.color)
		var b: Array = l.blink
		mm.set_instance_custom_data(i, Color(b[0] if b.size() > 2 else 0.0, b[1] if b.size() > 2 else 0.0,
				b[2] if b.size() > 2 else 0.0, 1.0 if l.light in ["nav", "stern"] else 0.0))
	if not engines.is_empty():
		# Share the same depth-tested draw and visibility switch. Scale stores the hull
		# span, not the nozzle size. Multiple nearby exhausts share the light budget.
		var bounds := (ship as MeshInstance3D).get_aabb().size
		var length_m := bounds[bounds.max_axis_index()]
		var tint := engine_tint
		tint.a /= sqrt(float(engines.size()))
		for i in engines.size():
			var socket := engines[i] as Node3D
			var index := lamps.size() + i
			mm.set_instance_transform(index, inv * _flare_transform(socket, length_m))
			mm.set_instance_color(index, tint)
			mm.set_instance_custom_data(index, Color(0, 0, 0, 2))
	_mmi = MultiMeshInstance3D.new()
	_mmi.name = "Flares"
	_mmi.multimesh = mm
	_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_mmi.extra_cull_margin = 16.0                # flares grow to min_px beyond their box
	_mmi.visible = lights_on
	add_child(_mmi)

func _flare_transform(socket: Node3D, scale_m: float) -> Transform3D:
	var face := (socket.global_basis * forward).normalized()
	var up := Vector3.UP if absf(face.dot(Vector3.UP)) < 0.9 else Vector3.RIGHT
	return Transform3D(Basis.looking_at(face, up).scaled(Vector3.ONE * scale_m), socket.global_position)

func _find_ship(n: Node) -> Node3D:
	if n == null:
		return null
	for c in n.find_children("*", "Node3D", true, false):
		var x = c.get_meta("extras") if c.has_meta("extras") else null
		if x is Dictionary and int(x.get("shipkit", 0)) == 1:
			return c as Node3D
	return null
