extends Control

@onready var viewport = $PlanetViewport
@onready var viewport_planet = $PlanetViewport/PlanetHolder
@onready var viewport_holder = $HBoxContainer/PlanetHolder
@onready var viewport_tex = $HBoxContainer/PlanetHolder/ViewportTexture
@onready var seedtext = $HBoxContainer/Settings/VBoxContainer/Seed/SeedText
@onready var pixel_input = $HBoxContainer/Settings/VBoxContainer/InputPixels
@onready var optionbutton = $HBoxContainer/Settings/VBoxContainer/OptionButton
@onready var colorholder = $HBoxContainer/Settings/VBoxContainer/ColorButtonHolder
@onready var picker = $Panel/ColorPicker
@onready var random_colors = $HBoxContainer/Settings/VBoxContainer/HBoxContainer/RandomizeColors
@onready var dither_button = $HBoxContainer/Settings/VBoxContainer/HBoxContainer2/ShouldDither
@onready var layeroptions = $HBoxContainer/Settings/VBoxContainer/LayerOptions

@onready var colorbutton_scene = preload("res://GUI/ColorPickerButton.tscn")
const GIFExporter = preload("res://addons/gdgifexporter/exporter.gd")
const MedianCutQuantization = preload("res://addons/gdgifexporter/quantization/median_cut.gd")

@onready var planets = {
	"Terran Wet": preload("res://Planets/Rivers/Rivers.tscn"),
	"Terran Dry": preload("res://Planets/DryTerran/DryTerran.tscn"),
	"Islands": preload("res://Planets/LandMasses/LandMasses.tscn"),
	"No atmosphere": preload("res://Planets/NoAtmosphere/NoAtmosphere.tscn"),
	"Gas giant 1": preload("res://Planets/GasPlanet/GasPlanet.tscn"),
	"Gas giant 2": preload("res://Planets/GasPlanetLayers/GasPlanetLayers.tscn"),
	"Ice World": preload("res://Planets/IceWorld/IceWorld.tscn"),
	"Lava World": preload("res://Planets/LavaWorld/LavaWorld.tscn"),
	"Asteroid": preload("res://Planets/Asteroids/Asteroid.tscn"),
	"Black Hole": preload("res://Planets/BlackHole/BlackHole.tscn"),
	"Galaxy": preload("res://Planets/Galaxy/Galaxy.tscn"),
	"Star": preload("res://Planets/Star/Star.tscn"),
}
var pixels = 100.0
var sd = 0
var colors = []
var should_dither = true
var chosen_type = "Terran Wet"
var output_dir := "user://"
var light_position := Vector2(0.39, 0.39)
var tilt := 0.0
var extra := {}
var source_spec := {"extended_seed": true}
var exporting := false
var cancelled := false

func _ready():
	seedtext.focus_exited.connect(func(): seedtext.text = str(sd))
	pixel_input.focus_exited.connect(func(): pixel_input.text = str(int(pixels)))
	for k in planets.keys():
		optionbutton.add_item(k)
	layeroptions.get_popup().connect("id_pressed", Callable(self, "_on_layer_selected"))
	$ImportExportPopup.connect("set_colors", Callable(self, "_on_import_colors_set"))

	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		output_dir = args[0]
	if args.size() > 1:
		source_spec = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
		chosen_type = source_spec["type"]
		optionbutton.select(planets.keys().find(chosen_type))
		var px = source_spec.get("pixels", 100)
		pixels = int(px.max() if px is Array else px)
		pixel_input.text = str(pixels)
		sd = int(source_spec.get("seed", 0))
		seedtext.text = str(sd)
		should_dither = source_spec.get("dither", true)
		dither_button.text = "On" if should_dither else "Off"
		var light = source_spec.get("light", [0.39, 0.39])
		light_position = Vector2(light[0], light[1])
		tilt = source_spec.get("rotation", 0.0)
		$HBoxContainer/Settings/VBoxContainer/SliderRotation.set_value_no_signal(fposmod(tilt, TAU))
		extra = source_spec.get("extra", {})
		if args.size() > 2 and args[2] == "--studio":
			_setup_studio()
	else:
		_seed_random()
	_create_new_planet(planets[chosen_type])


func _setup_studio():
	# Leave the export controls and the standalone editor unchanged.
	var bar := HBoxContainer.new()
	bar.name = "StudioActions"
	add_child(bar)
	move_child(bar, $Popup.get_index())
	bar.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	bar.position = Vector2(8, size.y - 30)
	var font := SystemFont.new()
	font.font_names = PackedStringArray(["Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans CJK KR"])
	for action in ["Apply", "Cancel"]:
		var button := Button.new()
		button.name = action
		if OS.get_environment("SHIPKIT_STUDIO_LANG") == "en":
			button.text = "Apply to Studio" if action == "Apply" else "Cancel"
		else:
			button.text = "Studio에 적용" if action == "Apply" else "취소"
		button.add_theme_font_override("font", font)
		button.add_theme_font_size_override("font_size", 11)
		button.custom_minimum_size = Vector2(98 if action == "Apply" else 54, 23)
		bar.add_child(button)
	$StudioActions/Apply.pressed.connect(_apply_to_studio)
	$StudioActions/Cancel.pressed.connect(func(): get_tree().quit())


func _apply_to_studio():
	if exporting:
		return
	var settings = _settings()
	# The viewport edits the largest size. Keep the other requested sizes in order.
	if source_spec.get("pixels") is Array and not settings.pixels is Array:
		var sizes = source_spec.pixels.map(func(n): return int(n))
		sizes[sizes.find(sizes.max())] = settings.pixels
		settings.pixels = sizes
	var data := JSON.stringify(settings, "  ", true, true).to_utf8_buffer()
	if _write_file(output_dir.path_join("studio-apply.json"), data):
		get_tree().quit()


func _settings():
	var spec = source_spec.duplicate(true)
	var planet = viewport_planet.get_child(0)
	var palette = []
	for c in planet.get_colors():
		palette.append("#" + c.to_html(false))
	var layers = {}
	for layer in planet.get_layers():
		layers[layer.name] = layer.visible
	spec.merge({"type": chosen_type, "seed": sd, "colors": palette,
		"light": [light_position.x, light_position.y], "rotation": tilt, "dither": should_dither,
		"layers": layers, "extra": extra}, true)
	if not spec.get("pixels") is Array or spec.pixels.max() != pixels:
		spec.pixels = int(pixels)
	else:
		spec.pixels = spec.pixels.map(func(n): return int(n))
	for key in ["frames", "columns", "margin"]:
		if spec.get("export", {}).has(key):
			spec["export"][key] = int(spec["export"][key])
	return spec


func _write_file(path: String, data: PackedByteArray) -> bool:
	var tmp := path + ".tmp-" + str(OS.get_process_id())
	var file := FileAccess.open(tmp, FileAccess.WRITE)
	if file:
		var written := file.store_buffer(data)
		file.close()
		if written and DirAccess.rename_absolute(tmp, path) == OK:
			return true
		DirAccess.remove_absolute(tmp)
	get_window().title = "Cannot save   " + path
	push_error("Cannot save " + path)
	return false


func _save_export(path: String, data: PackedByteArray):
	if data.is_empty() or not _save_credits() or not _write_file(path, data):
		return
	var settings := JSON.stringify(_settings(), "  ").to_utf8_buffer()
	if _write_file(output_dir.path_join("planet.spec.json"), settings):
		get_window().title = "Saved   " + path


func _save_credits() -> bool:
	var directory := DirAccess.open(output_dir)
	if directory == null:
		get_window().title = "Cannot open   " + output_dir
		return false
	var planets_license := FileAccess.get_file_as_string("res://LICENSE")
	var gif_license := FileAccess.get_file_as_string("res://addons/gdgifexporter/LICENSE")
	if planets_license.is_empty() or gif_license.is_empty():
		get_window().title = "Missing license text. Check the PixelPlanets installation."
		return false
	var notice := "PixelPlanets by Deep-Fold\nhttps://github.com/Deep-Fold/PixelPlanets\n"
	notice += planets_license + "\nGIF exporter and LZW by Igor Santarek\n" + gif_license
	var content := notice.to_utf8_buffer()
	var number := 0
	while true:
		var name := "CREDITS.txt"
		if number > 0:
			name = "Shipkit-CREDITS.txt" if number == 1 else "Shipkit-%d-CREDITS.txt" % number
		number += 1
		var path := output_dir.path_join(name)
		if directory.is_link(name) or directory.dir_exists(name):
			continue
		if not directory.file_exists(name):
			return _write_file(path, content)
		var existing := FileAccess.open(path, FileAccess.READ)
		if existing and existing.get_length() == content.size() and existing.get_buffer(content.size()) == content:
			return true
	return false


func _on_OptionButton_item_selected(index):
	if chosen_type == planets.keys()[index]:
		return
	chosen_type = planets.keys()[index]
	for key in ["colors", "layers", "extra"]:
		source_spec.erase(key)
	if chosen_type in ["Star", "Galaxy", "Black Hole"]:
		source_spec.erase("normal_map")
	extra = {}
	var chosen_planet = planets[chosen_type]
	_create_new_planet(chosen_planet)
	_close_picker()

func _on_SliderRotation_value_changed(value):
	tilt = value
	viewport_planet.get_child(0).set_rotates(value)

func _on_LineEdit_text_changed(new_text):
	if new_text.is_valid_int() and new_text.length() <= 17 and absi(int(new_text)) <= 9007199254740991:
		_make_from_seed(int(new_text))

func _make_from_seed(new_seed):
	sd = new_seed
	seed(sd)
	var planet = viewport_planet.get_child(0)
	planet.set_seed(sd)
	for layer in extra:
		for key in extra[layer]:
			planet.get_node(layer).material.set_shader_parameter(key, extra[layer][key])

func _create_new_planet(type):
	for c in viewport_planet.get_children():
		viewport_planet.remove_child(c)
		c.queue_free()

	var new_p = type.instantiate()
	for layer in new_p.get_children():
		if layer is CanvasItem and layer.material:
			layer.material = layer.material.duplicate(true)
	viewport_planet.add_child(new_p)

	seed(sd)
	new_p.extended_seed = source_spec.get("extended_seed", false)
	new_p.set_seed(sd)
	new_p.set_pixels(pixels)
	new_p.position = pixels * 0.5 * (new_p.relative_scale -1) * Vector2(1,1)
	new_p.set_dither(should_dither)
	new_p.set_light(light_position)
	new_p.set_rotates(tilt)
	new_p.original_colors = new_p.get_colors()
	if source_spec.has("colors"):
		var palette = PackedColorArray()
		for color in source_spec.colors:
			palette.append(Color(color))
		new_p.set_colors(palette)
	elif chosen_type == "Gas giant 2":
		# Match what the shared palette writes when the saved spec is rendered again.
		new_p.set_colors(new_p.original_colors)
	for layer in extra:
		for key in extra[layer]:
			new_p.get_node(layer).material.set_shader_parameter(key, extra[layer][key])
	for layer in source_spec.get("layers", {}):
		new_p.get_node(layer).visible = source_spec.layers[layer]

	colors = new_p.get_colors()
	_make_color_buttons()

	_make_layer_selection(new_p)

	viewport.size = Vector2(pixels, pixels) * new_p.relative_scale

	# some hardcoded values that look good in the GUI
	match new_p.gui_zoom:
		1.0:
			viewport_tex.position = Vector2(50,50)
			viewport_tex.size = Vector2(200,200)
			set_planet_holder_margin(46)
		2.0:
			viewport_tex.position = Vector2(25,25)
			viewport_tex.size = Vector2(250,250)
			set_planet_holder_margin(0)
		2.5:
			viewport_tex.position = Vector2(0,0)
			viewport_tex.size = Vector2(300,300)
			set_planet_holder_margin(0)

func set_planet_holder_margin(margin_value):
	$HBoxContainer/PlanetHolder.add_theme_constant_override("margin_top", margin_value)
	$HBoxContainer/PlanetHolder.add_theme_constant_override("margin_bottom", margin_value)
	$HBoxContainer/PlanetHolder.add_theme_constant_override("margin_left", margin_value)
	$HBoxContainer/PlanetHolder.add_theme_constant_override("margin_right", margin_value)

func _on_layer_selected(id):
	viewport_planet.get_child(0).toggle_layer(id)
	_make_layer_selection(viewport_planet.get_child(0))

func _make_layer_selection(planet):
	var layers = planet.get_layers()
	layeroptions.get_popup().clear()
	var i = 0
	for l in layers:
		layeroptions.get_popup().add_check_item(l.name)
		layeroptions.get_popup().set_item_checked(i, l.visible)
		i+=1

func _make_color_buttons():
	for b in colorholder.get_children():
		colorholder.remove_child(b)
		b.queue_free()

	for i in colors.size():
		var b = colorbutton_scene.instantiate()
		b.set_color(colors[i])
		b.set_index(i)
		b.connect("color_picked", Callable(self, "_on_colorbutton_color_picked"))
		b.connect("on_selected", Callable(self, "_on_colorbutton_pressed"))
		picker.connect("color_changed", Callable(b, "_on_picker_color_changed"))

		colorholder.add_child(b)

func _on_colorbutton_pressed(button):
	for b in colorholder.get_children():
		b.is_active = false
	button.is_active = true
	$Panel.visible = true
	picker.color = button.own_color

func _on_colorbutton_color_picked(color, index):
	colors[index] = color
	viewport_planet.get_child(0).set_colors(colors)

func _seed_random():
	randomize()
	sd = randi_range(1, 2147483647) if source_spec.get("extended_seed", false) else randi_range(0, 999)
	seedtext.text = str(sd)
	_make_from_seed(sd)

func _on_Button_pressed():
	_seed_random()

func _on_ExportPNG_pressed():
	var planet = viewport_planet.get_child(0)
	var tex = viewport.get_texture().get_image()
	var image = Image.create(pixels * planet.relative_scale, pixels * planet.relative_scale, false, Image.FORMAT_RGBA8)
	var source_xy = 0
	var source_size = pixels*planet.relative_scale
	var source_rect = Rect2(source_xy, source_xy,source_size,source_size)
	image.blit_rect(tex, source_rect, Vector2(0,0))

	save_image(image, chosen_type + " - " + str(sd))

func export_spritesheet(sheet_size, progressbar, pixel_margin = 0.0):
	if exporting:
		return
	exporting = true
	cancelled = false
	var planet = viewport_planet.get_child(0)
	progressbar.max_value = sheet_size.x * sheet_size.y
	var sheet = Image.create(pixels * sheet_size.x * planet.relative_scale + sheet_size.x*pixel_margin + pixel_margin,
				pixels * sheet_size.y * planet.relative_scale + sheet_size.y*pixel_margin + pixel_margin,
				false, Image.FORMAT_RGBA8)
	planet.override_time = true

	var total = int(sheet_size.x * sheet_size.y)
	for i in range(total):
		var x = i % int(sheet_size.x)
		var y = i / int(sheet_size.x)
		planet.set_custom_time(i / float(total))
		# wait until this time value has actually been drawn, so frame i shows time i
		await RenderingServer.frame_post_draw
		if cancelled:
			break
		var image = viewport.get_texture().get_image()
		var source_size = pixels*planet.relative_scale
		var source_rect = Rect2(0, 0, source_size, source_size)
		var destination = Vector2(x, y) * pixels * planet.relative_scale + Vector2((x+1) * pixel_margin, (y+1) * pixel_margin)
		sheet.blit_rect(image, source_rect, destination)
		progressbar.value = i + 1

	planet.override_time = false
	exporting = false
	if not cancelled:
		save_image(sheet, chosen_type + " - " + str(sd) + " - spritesheet")
	progressbar.value = 0
	progressbar.visible = false
	$Popup.visible = false

func save_image(img, file_name):
	if OS.has_feature('web'):
		JavaScriptBridge.download_buffer(img.save_png_to_buffer(), file_name, "image/png")
	else:
		var path := output_dir.path_join(file_name + ".png")
		_save_export(path, img.save_png_to_buffer())


func _on_ExportSpriteSheet_pressed():
	$Panel.visible = false
	$Popup.visible = true
	$Popup.set_pixels(pixels * viewport_planet.get_child(0).relative_scale)

func _on_PickerExit_pressed():
	_close_picker()

func _close_picker():
	$Panel.visible = false
	for b in colorholder.get_children():
		b.is_active = false


func _on_RandomizeColors_pressed():
	viewport_planet.get_child(0).randomize_colors()
	colors = viewport_planet.get_child(0).get_colors()
	for i in colorholder.get_child_count():
		colorholder.get_child(i).set_color(colors[i])

func _on_ResetColors_pressed():
	viewport_planet.get_child(0).set_colors(viewport_planet.get_child(0).original_colors)
	colors = viewport_planet.get_child(0).get_colors()
	for i in colorholder.get_child_count():
		colorholder.get_child(i).set_color(colors[i])

func _on_ShouldDither_pressed():
	should_dither = !should_dither
	if should_dither:
		dither_button.text = "On"
	else:
		dither_button.text = "Off"
	viewport_planet.get_child(0).set_dither(should_dither)

func _on_ExportGIF_pressed():
	$GifPopup.visible = true

func export_gif(frames, frame_delay, progressbar):
	if exporting:
		return
	exporting = true
	cancelled = false
	var planet = viewport_planet.get_child(0)
	var exporter = GIFExporter.new(pixels*planet.relative_scale, pixels*planet.relative_scale)
	progressbar.max_value = frames

	planet.override_time = true
	planet.set_custom_time(0.0)
	for i in range(frames):
		planet.set_custom_time(lerp(0.0, 1.0, float(i)/float(frames)))

		await RenderingServer.frame_post_draw
		if cancelled:
			break

		var tex = viewport.get_texture().get_image()
		var image = Image.create(pixels * planet.relative_scale, pixels * planet.relative_scale, false, Image.FORMAT_RGBA8)

		var source_xy = 0
		var source_size = pixels*planet.relative_scale
		var source_rect = Rect2(source_xy, source_xy,source_size,source_size)
		image.blit_rect(tex, source_rect, Vector2(0,0))
		exporter.add_frame(image, frame_delay, MedianCutQuantization)

		progressbar.value = i + 1

	planet.override_time = false
	exporting = false
	$GifPopup.visible = false
	progressbar.value = 0
	progressbar.visible = false
	if cancelled:
		return
	if OS.has_feature('web'):
		var data = Array(exporter.export_file_data())
		JavaScriptBridge.download_buffer(data, (chosen_type + " - " +str(sd))+".gif", "image/gif")
	else:
		var path := output_dir.path_join(chosen_type + " - " + str(sd) + ".gif")
		_save_export(path, exporter.export_file_data())


func _on_GifPopup_cancel_gif():
	cancelled = true

func _on_InputPixels_text_changed(text):
	if not text.is_valid_int():
		return
	pixels = clampi(int(text), 16, 4096)

	var p = viewport_planet.get_child(0)
	p.set_pixels(pixels)

	p.position = pixels * 0.5 * (p.relative_scale -1) * Vector2(1,1)

	viewport.size = Vector2(pixels, pixels) * p.relative_scale

func _on_ImportExportColors_pressed():
	colors = viewport_planet.get_child(0).get_colors()
	$ImportExportPopup.set_current_colors(colors)
	$ImportExportPopup.show_popup()

func _on_import_colors_set(i_colors):
	colors = i_colors
	viewport_planet.get_child(0).set_colors(i_colors)
	for i in colorholder.get_child_count():
		colorholder.get_child(i).set_color(i_colors[i])


func _on_planet_holder_gui_input(event):
	if (event is InputEventMouseMotion || event is InputEventScreenTouch) && Input.is_action_pressed("mouse"):
		var normal = event.position / $HBoxContainer/PlanetHolder.size
		light_position = normal
		viewport_planet.get_child(0).set_light(normal)

		if $Panel.visible:
			_close_picker()
