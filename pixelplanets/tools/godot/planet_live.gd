# A PixelPlanets planet drawn live by its shaders, at any size: for a big planet
# behind a battle, where a spritesheet would be too large or turn in steps.
#
# The generated scene carries a sibling Planets/ folder.
# `shipkit.py pixel backdrop SPEC.json OUT_DIR` writes a scene with these values
# filled in from a spec, so it looks the same as the rendered sheets.
#
# The planet is centred on this node. `pixels` is its size in pixels on screen at
# scale 1, so set it to the size you want it on screen and keep this node's scale
# at 1: then a planet pixel is a screen pixel, like your ships' pixels.
extends Node2D

const SCENES = {
	"Terran Wet": "Planets/Rivers/Rivers.tscn",
	"Terran Dry": "Planets/DryTerran/DryTerran.tscn",
	"Islands": "Planets/LandMasses/LandMasses.tscn",
	"No atmosphere": "Planets/NoAtmosphere/NoAtmosphere.tscn",
	"Gas giant 1": "Planets/GasPlanet/GasPlanet.tscn",
	"Gas giant 2": "Planets/GasPlanetLayers/GasPlanetLayers.tscn",
	"Ice World": "Planets/IceWorld/IceWorld.tscn",
	"Lava World": "Planets/LavaWorld/LavaWorld.tscn",
	"Asteroid": "Planets/Asteroids/Asteroid.tscn",
	"Black Hole": "Planets/BlackHole/BlackHole.tscn",
	"Galaxy": "Planets/Galaxy/Galaxy.tscn",
	"Star": "Planets/Star/Star.tscn",
}

@export var planet_type: String = "Terran Wet"
@export var planet_seed: int = 0
@export var extended_seed := false
## Size of the planet's body in pixels (rings and flares reach further).
@export var pixels: int = 512
## Where the light comes from, 0..1 across the planet (0, 0 = top left).
@export var light: Vector2 = Vector2(0.39, 0.39)
## Tilt of the spin axis, as in the spec's "rotation".
@export var tilt: float = 0.0
@export var dither: bool = true
## Empty keeps the planet type's own colours.
@export var colors: PackedColorArray = PackedColorArray()
## Shader values by layer, as in the spec's "extra".
@export var extra: Dictionary = {}
## Layers shown or hidden by name, as in the spec's "layers".
@export var layers: Dictionary = {}
## Seconds for one full turn; 0 holds it still.
@export var turn_seconds: float = 120.0
## Where in its turn it starts, 0..1.
@export_range(0.0, 1.0) var turn_start: float = 0.0

var planet: Control
var _t := 0.0

func _ready() -> void:
	var folder := (get_script() as Script).resource_path.get_base_dir()
	planet = load(folder.path_join(SCENES[planet_type])).instantiate()
	add_child(planet)
	# the scenes keep their shader settings in shared materials; give this planet
	# its own copies so two planets of one type don't change each other
	for ch in planet.get_children():
		if ch is CanvasItem and ch.material:
			ch.material = ch.material.duplicate(true)
	apply()

## Applies the exported values again, after you change them from code.
func apply() -> void:
	planet.set_pixels(pixels)
	planet.position = -Vector2(pixels, pixels) * 0.5
	planet.extended_seed = extended_seed
	planet.set_seed(planet_seed)
	planet.set_light(light)
	planet.set_rotates(tilt)
	planet.set_dither(dither)
	if not colors.is_empty():
		planet.set_colors(colors)
	for layer in extra:
		var node = planet.get_node(NodePath(layer))
		for k in extra[layer]:
			node.material.set_shader_parameter(k, extra[layer][k])
	for layer in layers:
		planet.get_node(NodePath(layer)).visible = bool(layers[layer])
	planet.override_time = true
	_t = turn_start
	planet.set_custom_time(_t)

func _process(delta: float) -> void:
	if turn_seconds != 0.0:
		_t = fposmod(_t + delta / turn_seconds, 1.0)
		planet.set_custom_time(_t)
