extends SceneTree
# Run the mist proto with a real renderer, --disable-vsync and -- --flight=fighter_01.
# Frame times in ms. Keep capture and logging outside each timed interval.

func _initialize() -> void:
	main.call_deferred()

func measure(label: String) -> void:
	var times := PackedFloat64Array()
	var start := Time.get_ticks_usec()
	while Time.get_ticks_usec() - start < 1000000:
		await RenderingServer.frame_post_draw
	start = Time.get_ticks_usec()
	var last := start
	while last - start < 4000000:
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		times.append((now - last) * 0.001)
		last = now
	times.sort()
	print("MEASURE %s n=%d avg=%.3f p95=%.3f max=%.3f nodes=%d" % [label, times.size(),
			(last-start)*0.001/times.size(), times[floori(0.95*(times.size()-1))], times[-1], get_node_count()])

func main() -> void:
	var game = load("res://main.tscn").instantiate()
	root.add_child(game)
	for i in 15:
		await RenderingServer.frame_post_draw
	if not game.pilot or not game.bodies or game.bodies.system_seed != "mist" or not game.bodies.moving:
		push_error("Use --system-seed mist when building and --flight=fighter_01 when running.")
		quit(1)
		return
	var obs = game.observatory
	Engine.max_fps = 0
	await measure("chase")
	obs.open(game)
	obs.set_rate(10)
	await measure("terran")
	obs.select_body(game.bodies.get_node("ice"))
	await measure("rings")
	obs.select_body(obs.target,true)
	obs.set_rate(3600)
	await measure("map")
	obs.close()
	await measure("return")
	var nodes := get_node_count()
	for i in 50:
		obs.open(game)
		obs.select_body(game.bodies.get_child(i%game.bodies.get_child_count()),i%2==0)
		await RenderingServer.frame_post_draw
		obs.close()
		await RenderingServer.frame_post_draw
	print("NODES after 50 cycles %d -> %d" % [nodes,get_node_count()])
	quit(0 if nodes == get_node_count() and root.get_camera_3d() == game.camrig.cam else 1)
