extends MultiMeshInstance3D
const DUST := 1500               # test flight: specks of dust round the camera, so speed shows against something
# Dust: points fixed in the world (spread by a hash of the instance number), kept in a box round the eye (wrapped in
# the vertex shader), drawn as streaks along the ship's motion (a dot at rest), faded out towards the box's edge and
# right in front of the lens; one draw call. Box and speck size follow the flown ship's length (box at most 240 m:
# round a battleship a bigger box left the dust too far off to see), a streak is 2.5 m at the ship's top speed.

func _init() -> void:
	var q := QuadMesh.new()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = q
	mm.instance_count = DUST
	for i in DUST:            # the shader places them (a hash of INSTANCE_ID)
		mm.set_instance_transform(i, Transform3D.IDENTITY)
	name = "Dust"
	multimesh = mm
	custom_aabb = AABB(Vector3.ONE * -1e6, Vector3.ONE * 2e6)    # wrapped round the eye: never culled
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var material := ShaderMaterial.new()
	material.shader = preload("res://flight/dust.gdshader")
	material_override = material

func configure(length_m: float, top_speed: float) -> void:
	var m := material_override as ShaderMaterial
	m.set_shader_parameter("box", clampf(length_m * 8.0, 80.0, 240.0))       # big ships: still dust near the lens
	m.set_shader_parameter("speck", clampf(length_m * 0.006, 0.05, 0.18))
	m.set_shader_parameter("streak", 2.5 / top_speed)          # a 2.5 m streak at full speed, whatever the ship

func update_motion(eye: Vector3, velocity: Vector3) -> void:
	var m := material_override as ShaderMaterial
	m.set_shader_parameter("eye", eye)
	m.set_shader_parameter("vel", velocity)
