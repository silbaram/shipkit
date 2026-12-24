extends SceneTree
# Run on an imported prototype with --headless --script <this file> -- --sky=0 --lights=0
# Matchups 0..3 cover the default fleet and every pair of factions. The seed selects battle RNG only.
var game

func _initialize() -> void:
	run.call_deferred()

func contribution() -> Dictionary:
	var totals := {}
	for team in game._all:
		for ship in team:
			for w in ship.weapons:
				var kind := String(w.kind)
				if kind == "missile" and w.launcher in ["vls", "torpedo"]:
					kind = w.launcher
				var key := kind + (" turret" if w.turret else " fixed")
				var row: Dictionary = totals.get(key, {"mounts": 0, "damage": 0.0, "possible": 0.0})
				row.mounts += 1
				row.damage += w.dealt
				row.possible += w.dmg / w.reload * w.up
				totals[key] = row
	return totals

func run() -> void:
	var first := 1
	var rounds := 3
	var matchups := [0, 1, 2, 3]
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--first-seed="): first = arg.get_slice("=", 1).to_int()
		if arg.begins_with("--rounds="): rounds = arg.get_slice("=", 1).to_int()
		if arg.begins_with("--matchup="): matchups = [arg.get_slice("=", 1).to_int()]
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	game.watch = true
	if game.auto or game.flight_file != "" or rounds < 1 or game.kinds.is_empty():
		push_error("Expected an imported battle pack, positive rounds and no --auto or --flight.")
		quit(1)
		return
	for matchup in matchups:
		if matchup < 0 or matchup >= game.MATCHUPS.size():
			push_error("Unknown matchup")
			quit(1)
			return
		game.side_looks = game.MATCHUPS[matchup].duplicate(true)
		game._name_sides()
		for n in range(first, first + rounds):
			game.seed_i = n
			game._start()
			if not game._armed(0) or not game._armed(1):
				push_error("Both fleets need armed ships")
				quit(1)
				return
			while game.result == "":
				game._step(game.STEP)
			print("COMBAT ", JSON.stringify({"matchup": matchup, "sides": game.side_names, "seed": n,
					"seconds": game.time, "winner": game.result, "weapons": contribution()}))
			await process_frame
	game.free()
	quit()
