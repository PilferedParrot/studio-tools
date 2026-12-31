"""Optional Linux visual check. Run via tests/pictures.sh under private Xvfb."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bridge import Probe

def capture(p, name, dest):
    data = Path(p.home.name) / "XDG_DATA_HOME"
    for _ in range(100):
        if "SAVED " + name in p.logs:
            shutil.copyfile(next(data.rglob(name + ".png")), dest / (name + ".png"))
            return
        time.sleep(.05)
    raise RuntimeError(list(p.logs))

if __name__ == "__main__":
    if not __debug__ or os.environ.get("PROBE_TEST_XVFB") != "1":
        raise SystemExit("Use tests/pictures.sh")
    dest = Path(sys.argv[2])
    dest.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "fixture"
        shutil.copytree(ROOT / "fixture", project, ignore=shutil.ignore_patterns(".godot"))
        with (project / "wood.gd").open("a") as f:
            f.write('''
	var crown: MeshInstance3D = $Crown
	for label in ["before", "preview", "after"]:
		if label == "preview":
			while not crown.material_override:
				await get_tree().process_frame
		if label == "after":
			while crown.material_override:
				await get_tree().process_frame
		for i in 5:
			await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image.save_png("user://" + label + ".png") == OK:
			print("SAVED ", label)
''')
        with Probe(sys.argv[1], project, display_args=("--display-driver","x11","--rendering-driver","vulkan",
                                                       "--rendering-method","mobile"), timeout=20) as p:
            capture(p, 'before', dest)
            node = p.call('find', path='Crown')['nodes'][0]['id']
            p.call('preview', id=node, field='uniform:brightness', value=.08)
            capture(p, 'preview', dest)
            assert p.call('restore')['status'] == 'restored'
            capture(p, 'after', dest)
        print(*p.logs, sep='\n')
        assert any('llvmpipe' in s for s in p.logs) and not p.errors
        assert (dest / 'before.png').read_bytes() == (dest / 'after.png').read_bytes()
        assert (dest / 'before.png').read_bytes() != (dest / 'preview.png').read_bytes()
