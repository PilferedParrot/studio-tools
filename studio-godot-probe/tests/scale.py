"""Exercise bounded searches on 10,001 scene nodes. Run like tests/check.py."""
import json
from pathlib import Path
import shutil
from statistics import median
import sys
import tempfile
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bridge import Probe

# The six original nodes precede these siblings in breadth-first order.
EXTRA = """
	var filler := BoxMesh.new()
	var foliage := ShaderMaterial.new()
	foliage.shader = preload("res://filler.gdshader")
	filler.material = foliage
	for i in range(7, 10002):
		var leaf := MeshInstance3D.new()
		leaf.name = "Leaf%d" % i
		leaf.mesh = filler
		if i >= 10000:
			leaf.material_override = mat
		add_child(leaf)
"""
TIMED = """extends "res://studio_probe.gd"

func _find(scene: Node, path_filter: String, shader: String, offset: int) -> Dictionary:
	var start := Time.get_ticks_usec()
	var result := super._find(scene, path_filter, shader, offset)
	result.search_us = Time.get_ticks_usec() - start
	return result
"""
CROWN = "res://crown.gdshader"
FILLER = "res://filler.gdshader"


def generate(project):
    shutil.copytree(ROOT / "fixture", project, ignore=shutil.ignore_patterns(".godot"))
    with (project / "wood.gd").open("a") as out:
        out.write(EXTRA)
    uniforms = "".join(f"uniform float weight{i} = 0.5;\n" for i in range(8))
    (project / "filler.gdshader").write_text(
        "shader_type spatial;\n" + uniforms + "void fragment() { ALBEDO = vec3(weight0); }\n")
    (project / "timed.gd").write_text(TIMED)
    config = project / "project.godot"
    config.write_text(config.read_text().replace("res://studio_probe.gd", "res://timed.gd"))


def exercise(engine, project):
    cases = {
        "miss": ("res://absent.gdshader", 10000, []),
        "rare": (CROWN, 10000, ["Crown", "Twin", "Grove", "Leaf10000"]),
        "common": (FILLER, 106, [f"Leaf{i}" for i in range(7, 107)]),
    }
    with Probe(engine, project) as p:
        for name, (shader, scanned, expected) in cases.items():
            search, wire = [], []
            for i in range(10):
                start = perf_counter_ns()
                result = p.call("find", shader=shader)
                elapsed = (perf_counter_ns() - start) / 1e6
                assert result["scanned"] == scanned and result["truncated"]
                nodes = result["nodes"]
                assert [n["path"].split("/")[-1] for n in nodes] == expected
                assert all(n["surfaces"][0]["shader"] == shader for n in nodes)
                if i:
                    search.append(result["search_us"] / 1000)
                    wire.append(round(elapsed, 3))
            print(json.dumps(dict(engine=p.version, case=name, scanned=scanned,
                                  hits=len(expected), search_ms=search, call_ms=wire,
                                  median_search_ms=median(search), median_call_ms=median(wire))),
                  flush=True)

        assert result["next_offset"] == 106 and not result["scan_limit_reached"]
        second = p.call("find", shader=FILLER, offset=result["next_offset"])
        assert second["next_offset"] == 206 and second["truncated"]
        assert [n["path"].split("/")[-1] for n in second["nodes"]] == [
            f"Leaf{i}" for i in range(107, 207)]
        last = p.call("find", offset=9999)
        assert last["next_offset"] is None and last["scan_limit_reached"] and last["truncated"]
        assert len(last["nodes"]) == 1 and last["nodes"][0]["path"].endswith("/Leaf10000")

        def last_material():
            rows = p.call("find", shader=CROWN, path="Leaf")["nodes"]
            assert len(rows) == 1 and rows[0]["path"].endswith("/Leaf10000")
            return rows[0]["surfaces"][0]

        original = last_material()
        target = p.call("find", path="Leaf10000")["nodes"][0]
        p.call("preview", id=target["id"], field="uniform:brightness", value=.15)
        changed = last_material()
        assert changed["id"] != original["id"] and changed["floats"]["brightness"] == .15
        assert p.call("restore")["status"] == "restored"
        assert last_material() == original
    assert p.game.returncode == 0 and not p.errors, list(p.logs)


if __name__ == "__main__":
    if not sys.argv[1:] or not __debug__:
        sys.exit("Pass one or more Godot editor executables")
    for binary in sys.argv[1:]:
        with tempfile.TemporaryDirectory() as tmp:
            scene = Path(tmp) / "fixture"
            generate(scene)
            exercise(binary, scene)
