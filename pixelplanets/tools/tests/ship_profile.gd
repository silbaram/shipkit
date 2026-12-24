# Standalone benchmark in a temporary project, one texture shared per model.
extends SceneTree

const Stack = preload("res://tools/ships/stack_sprite.gd")
const NAMES := ["fighter_02", "fighter_01", "fighter_03", "cruiser_02", "battleship_02"]

func _initialize():
	_run.call_deferred()

func _run():
	root.size = Vector2i(1380, 880)
	await RenderingServer.frame_post_draw
	for mode in ["top", "oblique", "stack"]:
		for scenario in ["single", "same50", "mixed50"]:
			for trial in 2:
				await _sample(mode, scenario, trial)
	quit()

func _sample(mode, scenario, trial):
	var objects := []
	var shared := {}
	var n := 1 if scenario == "single" else 50
	var initial := Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED)
	var start := Time.get_ticks_usec()
	for i in n:
		var key = NAMES[i % NAMES.size() if scenario == "mixed50" else 0]
		var obj
		if mode == "stack":
			obj = Stack.new()
			if obj.load_stack("res://stack/" + key + "/stack.json", shared) != OK:
				push_error("Cannot load " + key)
				quit(1)
				return
		else:
			var path: String = "res://" + mode + "/" + key + "/" + key + ".tscn"
			if not shared.has(path):
				shared[path] = load(path)
			obj = shared[path].instantiate()
		obj.position = Vector2(85 + 133*(i % 10), 105 + 166*(i / 10))
		root.add_child(obj)
		objects.append(obj)
	await RenderingServer.frame_post_draw
	var load_ms := (Time.get_ticks_usec() - start) / 1000.0
	var intervals := []
	var calls := []
	var last := Time.get_ticks_usec()
	for frame in 420:
		for i in n:
			var heading := i * 0.2 + frame * 0.012
			if mode == "stack":
				objects[i].yaw = heading
			else:
				objects[i].heading = heading
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		if frame >= 120:
			intervals.append(now - last)
			calls.append(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		last = now
	intervals.sort()
	calls.sort()
	var tex := Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) - initial
	print("PROFILE ", mode, " ", scenario, " ", trial, " ", load_ms, " ", intervals[150],
			" ", intervals[284], " ", calls[150], " ", tex)
	for obj in objects:
		obj.queue_free()
	shared.clear()
	await process_frame
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
