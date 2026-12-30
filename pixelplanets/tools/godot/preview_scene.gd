# Presentation belongs to the standalone host, never to the exported layout.
extends Node2D

@export var canvas_size := Vector2(960, 540)
@export var centered := false
@export var english := false
var fit := true

func _ready() -> void:
	get_viewport().size_changed.connect(_layout)
	_layout()

func _layout() -> void:
	var size := get_viewport_rect().size
	if size.x <= 0 or size.y <= 0:
		return
	var ratio := minf(size.x / canvas_size.x, size.y / canvas_size.y) if fit else 1.0
	$Layout.scale = Vector2.ONE * ratio
	$Layout.position = (size * 0.5 if centered else (size - canvas_size * ratio) * 0.5).round()
	if english:
		get_window().title = "Shipkit  ·  2D Scene    |    1 Actual size    F Fit    Esc Close"
	else:
		get_window().title = "Shipkit  ·  2D 장면    |    1 실제 크기    F 화면 맞춤    Esc 닫기"

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		match event.keycode:
			KEY_ESCAPE:
				get_tree().quit()
			KEY_1, KEY_F:
				fit = event.keycode == KEY_F
				_layout()
