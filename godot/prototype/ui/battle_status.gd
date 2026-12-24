extends RefCounted
# Read only the live simulation. Snap values to their displayed precision so
# the HUD need not redraw for every physics step or keep references to ships.
const Labels := preload("res://ui/labels.gd")
const ORDERS := {"idle":"대기", "move":"이동", "attack":"공격"}

static func fleet(name: String, ships: Array, initial: int) -> Dictionary:
	var armed := 0
	for ship in ships:
		if ship.armed():
			armed += 1
	return {"name":name, "alive":ships.size(), "initial":initial, "armed":armed}

static func _health(hp: float, maximum: float) -> Dictionary:
	var ratio := clampf(hp / maximum, 0.0, 1.0) if maximum > 0.0 else 0.0
	return {"hp":roundi(hp), "maximum":roundi(maximum), "percent":roundi(100.0 * ratio)}

static func _order(ship) -> String:
	# The next steering decision clears a dead target. Don't count it as an
	# active attack between that hit and the decision, even while paused.
	return "idle" if ship.order == "attack" and not ship._has_target() else ship.order

static func _weapons(ship) -> Array:
	var groups := {}
	for w in ship.weapons:
		var kind: String = ship.weapon_group(w)
		var name := Labels.ko(kind)
		if kind not in ["torpedo", "vls"]:
			name = Labels.ko("turret" if w.turret else "fixed") + " " + name
		if not groups.has(name):
			groups[name] = {"name":name, "ready":0, "total":0}
		groups[name].total += 1
		if w.cool <= 0.0:
			groups[name].ready += 1
	return groups.values()

static func single(ship, selected: bool) -> Dictionary:
	var target := ""
	var distance := 0
	var in_range := false
	if ship._has_target():
		var metres: float = ship.position.distance_to(ship.target.position)
		target = Labels.ko(ship.target.role)
		distance = roundi(metres)
		in_range = ship.armed() and metres <= ship.reach
	return {
		"single":true, "selected":selected, "side":ship.side,
		"role":Labels.ko(ship.role), "faction":Labels.ko(ship.look),
		"design":String(ship.file).get_basename(), "health":_health(ship.hp, ship.hp_max),
		"speed":roundi(ship.velocity().length()), "length":roundi(ship.length),
		"order":"자동 전투" if ship.game.is_ai(ship.side) else ORDERS[_order(ship)],
		"reach":roundi(ship.reach),
		"target":target, "distance":distance, "in_range":in_range,
		"weapons":_weapons(ship),
	}

static func squad(ships: Array) -> Dictionary:
	var types := {}
	var orders := {"idle":0, "move":0, "attack":0}
	var hp := 0.0
	var maximum := 0.0
	var armed := 0
	for ship in ships:
		var role := Labels.ko(ship.role)
		types[role] = int(types.get(role, 0)) + 1
		orders[_order(ship)] += 1
		hp += ship.hp
		maximum += ship.hp_max
		if ship.armed():
			armed += 1
	return {"single":false, "side":0, "count":ships.size(), "armed":armed,
			"types":types, "orders":orders, "health":_health(hp, maximum)}

static func inspect_ships(selected: Array, hovered) -> Dictionary:
	if selected.size() > 1:
		return squad(selected)
	if selected.size() == 1:
		return single(selected[0], true)
	if is_instance_valid(hovered) and hovered.alive:
		return single(hovered, false)
	return {}
