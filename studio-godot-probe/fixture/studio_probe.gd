extends Node
## Debug-only outbound connection to the launcher. No game-side listener.
const MAX_NODES := 10000
const MAX_ROWS := 100
const MAX_SURFACES := 32
var peer := StreamPeerTCP.new()
var pending := ""
var connected := false
var edit := {}
var last_restore := {}
var started := 0

func _ready() -> void:
	set_process(false)
	if not OS.is_debug_build() or OS.has_feature("template") or Engine.is_editor_hint():
		return
	var port := int(OS.get_environment("STUDIO_PROBE_PORT"))
	if port <= 0 or OS.get_environment("STUDIO_PROBE_KEY").is_empty():
		return
	process_mode = Node.PROCESS_MODE_ALWAYS
	started = Time.get_ticks_msec()
	if peer.connect_to_host("127.0.0.1", port) == OK:
		set_process(true)

func _send(data: Dictionary) -> void:
	if peer.put_data((JSON.stringify(data) + "\n").to_utf8_buffer()) != OK:
		_finish()

func _finish() -> void:
	set_process(false)
	if not edit.is_empty():
		print("PROBE_DISCONNECT ", JSON.stringify(_restore("disconnect")))
	peer.disconnect_from_host()
	get_tree().quit()

func _exit_tree() -> void:
	if not edit.is_empty():
		_restore("exit")

func _process(_delta: float) -> void:
	var now := Time.get_ticks_msec()
	if not edit.is_empty() and now >= edit.until:
		_restore("expiry")
	peer.poll()
	if peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		if connected or now - started > 10000:
			_finish()
		return
	if not connected:
		if get_tree().current_scene == null:
			return
		connected = true
		peer.set_no_delay(true)
		_send({"key": OS.get_environment("STUDIO_PROBE_KEY"), "version": Engine.get_version_info().string})
		OS.unset_environment("STUDIO_PROBE_KEY")
		return
	var size := peer.get_available_bytes()
	if pending.length() + size > 4096:
		_finish()
		return
	if size:
		pending += peer.get_string(size) # launcher sends ASCII with JSON escapes
	if pending.contains("\n"):
		var line := pending.get_slice("\n", 0)
		pending = pending.substr(line.length() + 1)
		var req: Variant = JSON.parse_string(line)
		var result := _handle(req) if req is Dictionary else {"error": "invalid request"}
		result.frame = Engine.get_process_frames()
		_send(result)

func _mesh(node: Node) -> Mesh:
	if node is MeshInstance3D:
		return node.mesh
	if node is MultiMeshInstance3D and node.multimesh:
		return node.multimesh.mesh
	return null

func _active(node: GeometryInstance3D, surface: int) -> Material:
	if node.material_override:
		return node.material_override
	if node is MeshInstance3D:
		return node.get_active_material(surface)
	return _mesh(node).surface_get_material(surface)

func _matches_shader(node: Node, shader: String) -> bool:
	var mesh := _mesh(node)
	if not mesh:
		return false
	for i in mini(MAX_SURFACES, mesh.get_surface_count()):
		var mat := _active(node, i)
		if mat is ShaderMaterial and mat.shader and mat.shader.resource_path == shader:
			return true
	return false

func _describe(node: Node) -> Dictionary:
	var row := {"id": str(node.get_instance_id()), "path": str(node.get_path()), "type": node.get_class()}
	if not node is GeometryInstance3D:
		return row
	row.visible = node.visible
	row.visible_in_tree = node.is_visible_in_tree()
	row.layers = node.layers
	row.surfaces = []
	var mesh := _mesh(node)
	if not mesh:
		return row
	row.surface_count = mesh.get_surface_count()
	for i in mini(MAX_SURFACES, row.surface_count):
		var mat := _active(node, i)
		var info := {"index":i, "shader":"", "id":str(mat.get_instance_id()) if mat else ""}
		if mat is ShaderMaterial and mat.shader:
			info.shader = mat.shader.resource_path
			info.shader_id = str(mat.shader.get_instance_id())
			info.floats = {}
			for u in mat.shader.get_shader_uniform_list().slice(0, 64):
				if u.type == TYPE_FLOAT:
					info.floats[u.name] = mat.get_shader_parameter(u.name)
		row.surfaces.append(info)
	return row

func _find(scene: Node, path_filter: String, shader: String, offset: int) -> Dictionary:
	var queue := [scene]
	var overflow := false
	var rows := []
	var scanned := 0
	while scanned < queue.size() and rows.size() < MAX_ROWS:
		var node: Node = queue[scanned]
		scanned += 1
		var room := MAX_NODES - queue.size()
		overflow = overflow or node.get_child_count() > room
		for i in mini(node.get_child_count(), room):
			queue.append(node.get_child(i))
		if scanned <= offset:
			continue
		if not path_filter.is_empty() and not str(node.get_path()).contains(path_filter):
			continue
		# Uniform enumeration is expensive. Only collect details for returned rows.
		if not shader.is_empty() and not _matches_shader(node, shader):
			continue
		rows.append(_describe(node))
	var more := scanned < queue.size()
	return {"nodes":rows, "scanned":scanned, "truncated":overflow or more,
		"next_offset":scanned if more else null, "scan_limit_reached":overflow and not more}

func _handle(q: Dictionary) -> Dictionary:
	var scene := get_tree().current_scene
	if not scene:
		return {"error":"scene unavailable"}
	match q.get("op"):
		"find":
			var offset: Variant = q.get("offset", 0)
			if not (offset is int or offset is float) or offset < 0 or offset >= MAX_NODES or offset != floor(offset):
				return {"error":"offset must be a whole number from 0 to 9999"}
			return _find(scene, q.get("path", ""), q.get("shader", ""), int(offset))
		"stats":
			return {"process_ms": 1000.0 * Performance.get_monitor(Performance.TIME_PROCESS),
				"nodes": Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
				"edit_active":not edit.is_empty(), "last_restore":last_restore,
				"display": DisplayServer.get_name()}
		"restore":
			return _restore("explicit")
		"inspect", "preview":
			var id_text: String = q.get("id", "")
			if not id_text.is_valid_int() or str(int(id_text)) != id_text:
				return {"error":"expected decimal node ID"}
			var node := instance_from_id(int(id_text)) as Node
			if not node or (node != scene and not scene.is_ancestor_of(node)):
				return {"error":"unknown or stale node"}
			if q.op == "inspect":
				return _describe(node)
			if not edit.is_empty():
				return {"error":"restore existing preview first"}
			if not _mesh(node):
				return {"error":"expected a mesh"}
			return _preview(node, q)
	return {"error":"unknown operation"}

func _preview(node: GeometryInstance3D, q: Dictionary) -> Dictionary:
	var key: String = q.get("field", "")
	var value: Variant = q.get("value")
	var original: Variant
	var applied: Variant
	var prop: String
	if key == "visible" and value is bool:
		prop = "visible"
		applied = value
	elif key == "layers" and value is float and value == floor(value) and value >= 0 and value <= 1048575:
		prop = "layers"
		applied = int(value)
	elif key.begins_with("uniform:") and value is float and is_finite(value) and abs(value) <= 10000:
		if _mesh(node).get_surface_count() != 1:
			return {"error":"uniform preview needs one surface"}
		var mat := _active(node, 0) as ShaderMaterial
		var uniform := key.trim_prefix("uniform:")
		if not mat or not mat.shader or not mat.shader.get_shader_uniform_list().any(
				func(u): return u.name == uniform and u.type == TYPE_FLOAT):
			return {"error":"unknown float uniform"}
		prop = "material_override"
		var copy := mat.duplicate() as ShaderMaterial
		copy.set_shader_parameter(uniform, value)
		applied = copy
	else:
		return {"error":"unsupported field or value"}
	original = node.get(prop)
	var ttl := clampi(int(q.get("ttl_ms", 15000)), 100, 60000)
	edit = {"id":node.get_instance_id(), "prop":prop, "old":original,
		"applied":applied, "until":Time.get_ticks_msec() + ttl}
	node.set(prop, applied)
	return {"preview":_describe(node), "ttl_ms":ttl}

func _restore(reason: String) -> Dictionary:
	if edit.is_empty():
		return {"status":"no active edit"}
	var record := edit
	edit = {}
	var node := instance_from_id(record.id) as GeometryInstance3D
	last_restore = {"reason":reason, "status":"node freed"}
	if node:
		last_restore.status = "changed elsewhere"
		if node.get(record.prop) == record.applied:
			node.set(record.prop, record.old)
			last_restore.status = "restored" if node.get(record.prop) == record.old else "readback failed"
			if node.is_inside_tree():
				last_restore.node = _describe(node)
	return last_restore
