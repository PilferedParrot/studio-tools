extends Node3D

func _ready() -> void:
	var camera := Camera3D.new()
	camera.position.z = 5
	add_child(camera)
	var mesh := BoxMesh.new()
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://crown.gdshader")
	mat.set_shader_parameter("brightness", 0.85)
	mesh.material = mat
	for i in 3:
		var node := MeshInstance3D.new()
		node.name = ["Crown", "Twin", "Other"][i]
		node.position.x = (i - 1) * 1.6
		node.mesh = mesh
		if i == 2:
			var other := ShaderMaterial.new()
			other.shader = preload("res://other.gdshader")
			node.set_surface_override_material(0, other)
		add_child(node)
	var grove := MultiMeshInstance3D.new()
	grove.name = "Grove"
	grove.multimesh = MultiMesh.new()
	grove.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	grove.multimesh.mesh = mesh
	grove.multimesh.instance_count = 2
	for i in 2:
		grove.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(i*1.6-0.8, 1.5, 0)))
	add_child(grove)
