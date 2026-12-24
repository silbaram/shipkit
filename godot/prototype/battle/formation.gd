extends RefCounted
# Keep seeded placement and balance separate from scene creation.
# rows from the front: [roles, count per side in a small battle]
const ROWS := [
	[["fighter"], [8]],
	[["corvette"], [4]],
	[["frigate", "destroyer"], [4, 3]],
	[["cruiser"], [2]],
	[["battleship", "carrier"], [1, 1]],
	[["civil"], [2]],
]
const CIVIL := [["transport", "freighter"], ["miner", "transport"]]
const START_Z := 700.0           # each fleet's front row this far from the middle

static func deploy(side: int, mult: int, rng: RandomNumberGenerator, create_ship: Callable) -> Array:
	var deployed := []
	var back := 1.0 if side == 0 else -1.0     # the navy comes from +Z and faces -Z, the outlaws the other way
	var z := START_Z
	var prev := 0.0
	var n := 0
	for row in ROWS:
		var list: Array = []
		for j in (row[0] as Array).size():
			var role: String = row[0][j]
			for c in int(row[1][j]) * mult:
				list.append(CIVIL[side][c % 2] if role == "civil" else role)
		var made: Array = []
		var longest := 0.0
		for i in list.size():
			var sh = create_ship.call(side, list[i], i + side * 3, n)
			if not sh:
				continue
			made.append(sh)
			longest = maxf(longest, sh.length)
			n += 1
		if made.is_empty():
			continue
		z += (prev + longest) * 0.9 + 40.0 if prev > 0.0 else 0.0
		prev = longest
		var gap := longest * 1.8 + 25.0
		for i in made.size():
			var sh: Node3D = made[i]
			var x := (i - (made.size() - 1) * 0.5) * gap + rng.randf_range(-0.2, 0.2) * gap
			var y: float = sh.stats.alt + rng.randf_range(-5.0, 5.0)
			sh.position = Vector3(x, y, back * (z + rng.randf_range(-0.15, 0.15) * gap))
			sh.home_y = y
			sh.goal = sh.position
			deployed.append(sh)
	return deployed

# The two looks come from different ships (an outlaw battleship may carry six turrets, a navy one four), so a pack
# can favour one side. Every armed ship is brought to its role's mean damage per second (times the share of it a weapon
# of that kind and mount really deals, ship.LANDS, measured) and mean hit points over both sides: the kit still decides where its guns sit, what they are and
# where they can fire.
static func even_sides(ships: Array, auto: bool) -> void:
	var roles := {}
	for side in 2:
		for sh in ships[side]:
			if not roles.has(sh.role):
				roles[sh.role] = [0.0, 0, 0.0, 0]     # dps sum, armed ships, hp sum, ships
			var r: Array = roles[sh.role]
			if sh.armed():
				r[0] += sh.dps()
				r[1] += 1
			r[2] += sh.hp_max
			r[3] += 1
	var notes := PackedStringArray()
	for role in roles:
		var r: Array = roles[role]
		var dps: float = r[0] / maxf(1.0, r[1])
		var hp: float = r[2] / r[3]
		for side in 2:
			for sh in ships[side]:
				if sh.role == role:
					sh.even_out(dps / sh.dps() if sh.armed() else 1.0, hp / sh.hp_max)
		notes.append("%s dps %.0f hp %.0f" % [role, dps, hp])
	if auto:
		print("evened: " + ", ".join(notes))

# Visit neighbouring cells in the original x/y/z order. Push accumulation
# is sensitive to floating point rounding, so do not reorder neighbours.
static var _offsets := _cell_offsets()

static func _cell_offsets() -> Array[Vector3i]:
	var offsets: Array[Vector3i] = []
	for x in range(-1, 2):
		for y in range(-1, 2):
			for z in range(-1, 2):
				offsets.append(Vector3i(x, y, z))
	return offsets

# keep ships apart: neighbours closer than their sizes push each other away (the smaller moves more)
static func space_ships(ships: Array) -> void:
	var cell := 80.0
	var grid := {}
	var all: Array = ships[0] + ships[1]
	for sh in all:
		var c := Vector3i((sh.position / cell).floor())
		if not grid.has(c):
			grid[c] = []
		grid[c].append(sh)
	for a in all:
		var pos: Vector3 = a.position
		var radius: float = a.radius
		var c := Vector3i((pos / cell).floor())
		var push := Vector3.ZERO
		for offset in _offsets:
			var neighbours = grid.get(c + offset)
			if neighbours == null:
				continue
			for b in neighbours:
				if b == a:
					continue
				var d: Vector3 = pos - b.position
				var combined: float = radius + b.radius
				var want := combined * 1.4 + 6.0
				var l := d.length()
				if l < want and l > 1e-3:
					push += d / l * (want - l) / want * 14.0 * b.radius / combined
		a.push = push
