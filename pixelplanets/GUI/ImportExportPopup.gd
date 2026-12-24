extends ColorRect

signal set_colors

@onready var textedit = $PopupFront/HBoxContainer/VBoxContainer/TextEdit
@onready var apply_button = $PopupFront/HBoxContainer/VBoxContainer2/ApplyColors

var current_colors = []

func set_current_colors(colors):
	current_colors = colors
	textedit.text = ""
	var index = 0
	for c in colors:
		textedit.text += "#" + c.to_html(false)
		if index < colors.size() - 1:
			textedit.text += "\n"
		index += 1

func show_popup():
	visible = true

func _on_CloseButton_pressed():
	visible = false

func _on_CopyToClipboard_pressed():
	DisplayServer.clipboard_set(textedit.text)

func _on_PasteFromClipboard_pressed():
	textedit.text = DisplayServer.clipboard_get()

func _convert_to_colors():
	var text = textedit.text.replace(",", "\n").split("\n", false)
	var colors = []
	for t in text:
		var value = t.strip_edges().trim_prefix("#")
		if value.length() != 6 or not Color.html_is_valid(value):
			return []
		colors.append(Color.html(value))
	return colors

func _on_ApplyColors_pressed():
	var colors = _convert_to_colors()
	if colors.size() != current_colors.size():
		apply_button.text = "Need %d #RRGGBB" % current_colors.size()
		return
	apply_button.text = "Apply"
	emit_signal("set_colors", colors)
	visible = false
