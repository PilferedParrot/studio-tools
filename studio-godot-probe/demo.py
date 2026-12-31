"""Run from the extracted Studio Godot Probe folder with Python -I -S and a Godot binary."""
from pathlib import Path
import sys
if len(sys.argv)!=2 or not __debug__:
    raise SystemExit('Usage from the example folder: python3 -I -S /path/to/demo.py /path/to/godot')
root = Path.cwd()
sys.path.insert(0, str(root))
from bridge import Probe

with Probe(sys.argv[1], root / 'fixture') as game:
    trees = game.call('find', shader='res://crown.gdshader')['nodes']
    names = [n['path'].split('/')[-1] for n in trees]
    assert names == ['Crown', 'Twin', 'Grove']
    print(game.version, names)
    def sample():
        return [game.call('inspect', id=n['id'])['surfaces'][0] for n in trees]
    def show(label, materials):
        print(label, [x['floats']['brightness'] for x in materials])
    before = sample()
    show('Original', before)
    assert len({m['id'] for m in before}) == 1
    game.call('preview', id=trees[0]['id'], field='uniform:brightness', value=.08)
    changed = sample()
    show('Preview ', changed)
    assert changed[0]['floats']['brightness'] == .08 and changed[0]['id'] != before[0]['id']
    assert changed[1:] == before[1:]
    assert game.call('restore')['status'] == 'restored'
    final = sample()
    show('Restored', final)
    assert final == before
assert not game.errors and game.game.returncode == 0, list(game.logs)
