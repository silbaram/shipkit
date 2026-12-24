# Only the preview host adjusts framing. The packaged planet controls its own clock.
extends Node2D

@onready var body = $Layout.get_child(0)
var fit := true
var paused := false

func _ready() -> void:
	get_viewport().size_changed.connect(_layout)
	_layout()

func _layout() -> void:
	var size := get_viewport_rect().size
	if size.x <= 0.0 or size.y <= 0.0:
		return
	body.position = (size * 0.5).round()
	var extent: float = body.pixels * body.planet.relative_scale
	var factor := 0.82 * minf(size.x, size.y) / extent if fit else 1.0
	body.scale = Vector2.ONE * factor
	var motion := "정지"
	if body.turn_seconds != 0:
		motion = ("역회전 " if body.turn_seconds < 0 else "자전 ") + str(absf(body.turn_seconds)) + "초"
	if paused:
		motion = "일시정지"
	get_window().title = "%s  ·  씨앗 %d  ·  %d px  ·  %s  |  %s  ·  Space 재생/정지  ·  Esc 닫기" % [
		body.planet_type, body.planet_seed, body.pixels, motion, "1 실제 크기" if fit else "F 화면 맞춤"]
	queue_redraw()

func _draw() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 31
	var size := get_viewport_rect().size
	for i in 100:
		var pos := (Vector2(rng.randf(), rng.randf()) * size).floor()
		draw_rect(Rect2(pos, Vector2.ONE), Color(0.7, 0.82, 1.0, rng.randf_range(0.12, 0.46)))

func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	match event.keycode:
		KEY_ESCAPE:
			get_tree().quit()
		KEY_1, KEY_F:
			fit = event.keycode == KEY_F
		KEY_SPACE:
			if body.turn_seconds != 0:
				paused = not paused
				body.set_process(not paused)
	_layout()
