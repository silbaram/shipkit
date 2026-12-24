# Dumps every planet type's layers, colours and shader uniforms to res://introspect.json.
# Used to build shipkit/pixels/planet_catalog.json.
extends SceneTree
func _initialize():
	var R = load("res://render_spec.gd")
	var scenes = R.SCENES
	var out = {}
	for t in scenes:
		var p = load(scenes[t]).instantiate()
		root.add_child(p)
		await process_frame
		var info = {"relative_scale": p.relative_scale, "n_colors": p.get_colors().size(), "colors": [], "layers": {}}
		for c in p.get_colors(): info["colors"].append("#" + c.to_html(false))
		for ch in p.get_children():
			if ch.material == null: continue
			var u = {}
			for e in ch.material.shader.get_shader_uniform_list():
				var v = ch.material.get_shader_parameter(e["name"])
				if v is PackedColorArray:
					var arr = []
					for c in v: arr.append("#" + c.to_html(false))
					v = arr
				elif v is Color: v = "#" + v.to_html(false)
				elif v is Vector2: v = [v.x, v.y]
				elif v is Object: v = str(v)
				u[e["name"]] = v
			info["layers"][ch.name] = {"visible": ch.visible, "uniforms": u}
		out[t] = info
		p.queue_free()
	var f = FileAccess.open("res://introspect.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(out, "  "))
	f.close()
	quit()
