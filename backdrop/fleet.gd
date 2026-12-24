# A small fleet of shipkit ships for backdrop tests (fleet_shot.gd, bodies_shot.gd), inside a `shipkit.py bench`
# project: res://ships/game/*.glb imported by the shipkit add-on (LODs, forward -Z, collision a shape), each with its
# lamps (res://ship_lights.gd) beside it.

const PACK := "res://ships/game"
const LIGHTS := "res://ship_lights.gd"
const SHIPS := ["freighter_01", "battleship_02", "cruiser_02", "frigate_01", "corvette_01", "fighter_01"]
# where they fly, biggest first, in lengths of the biggest ship: x right, y up, z back (the fleet heads -Z)
const SLOTS := [Vector3(0, 0, 0), Vector3(0.62, 0.1, -0.15), Vector3(-0.62, -0.08, 0.05), Vector3(0.3, 0.2, -0.62),
		Vector3(-0.36, 0.14, -0.7), Vector3(0.06, -0.14, -0.95)]

# one ship (its imported scene) with its lamps; [scene, ship node, length, name], or [] if it isn't in the pack
static func ship(n: String) -> Array:
	var path := PACK.path_join(n + ".glb")
	if not ResourceLoader.exists(path):
		printerr("fleet: no ship ", path, " (import the project once)")
		return []
	var inst := (load(path) as PackedScene).instantiate() as Node3D
	var s := ship_node(inst)
	if s and ResourceLoader.exists(LIGHTS):
		var l := Node3D.new()
		l.name = "Lights"
		l.set_script(load(LIGHTS))
		l.set("ship", s)
		inst.add_child(l)
	return [inst, s, length(s), n]

# the ships, biggest first into the slots, under one node added to parent; returns [[scene, ship, length, name]...]
static func build(parent: Node, names: Array) -> Array:
	var placed := []
	for n in names:
		var x := ship(str(n))
		if not x.is_empty():
			placed.append(x)
	if placed.is_empty():
		return placed
	placed.sort_custom(func(a, b): return a[2] > b[2])
	var big: float = placed[0][2]
	var fleet := Node3D.new()
	fleet.name = "Fleet"
	parent.add_child(fleet)
	for i in placed.size():
		var inst: Node3D = placed[i][0]
		inst.position = SLOTS[i % SLOTS.size()] * big + Vector3(0, 0, -1.1 * big * (i / SLOTS.size()))
		fleet.add_child(inst)
	return placed

# the box round every mesh under n (in the tree)
static func bounds(n: Node) -> AABB:
	var box := AABB()
	var first := true
	for m in n.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = (m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box

static func ship_node(n: Node) -> Node3D:
	for x in n.find_children("*", "Node3D", true, false):
		var e = x.get_meta("extras") if x.has_meta("extras") else null
		if e is Dictionary and int(e.get("shipkit", 0)) == 1:
			return x as Node3D
	return null

static func length(s: Node3D) -> float:
	if s is MeshInstance3D and (s as MeshInstance3D).mesh:
		var v := (s as MeshInstance3D).mesh.get_aabb().size
		return maxf(v.x, maxf(v.y, v.z))
	return 10.0
