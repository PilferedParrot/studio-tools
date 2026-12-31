"""Run with python tests/check.py /path/to/godot [other godot ...]."""
import asyncio
import json
from pathlib import Path
import shutil
from statistics import median
import sys
import tempfile
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bridge import Probe

def require_error(p, op, **args):
    try:
        p.call(op, **args)
    except ValueError:
        return
    raise AssertionError("Accepted invalid request")


def direct(engine):
    start = time.perf_counter()
    with Probe(engine, ROOT / "fixture") as p:
        all_nodes = p.call("find")
        cold = (time.perf_counter() - start) * 1000
        assert len(all_nodes['nodes']) == 6 and not all_nodes['truncated']
        assert all_nodes["next_offset"] is None and not all_nodes["scan_limit_reached"]
        for bad in [-1, 0.5, True, None, "three", 10000]:
            require_error(p, "find", offset=bad)
        trees = p.call("find", shader="res://crown.gdshader")['nodes']
        assert [n["path"].split("/")[-1] for n in trees] == ["Crown", "Twin", "Grove"]
        assert not p.call("find", shader="crown.gdshader")['nodes']
        assert p.call("find", path="Other")['nodes'][0]['surfaces'][0]['shader'] == 'res://other.gdshader'
        original = trees[0]['surfaces'][0]
        assert all(n["surfaces"][0] == original for n in trees)
        node = trees[0]['id']
        require_error(p, 'inspect', id="1")
        require_error(p, 'preview', id='oops' + node, field='visible', value=False)
        for field, value in [('layers', 1.5), ('script', 2), ('uniform:bogus', .9), ('visible', 1)]:
            require_error(p, 'preview', id=node, field=field, value=value)
        samples = []
        for _ in range(20):
            t = time.perf_counter()
            edited = p.call('preview', id=node, field='uniform:brightness', value=.3)
            read = p.call('inspect', id=node)
            samples.append((time.perf_counter() - t) * 1000)
            mat = read['surfaces'][0]
            assert mat['floats']['brightness'] == .3 and mat['id'] != original['id']
            assert edited['frame'] < read['frame']
            assert p.call('restore')['node']['surfaces'][0] == original
        p.call('preview', id=trees[2]['id'], field='uniform:brightness', value=.1)
        for n in trees[:2]:
            assert p.call('inspect', id=n['id'])['surfaces'][0] == original
        require_error(p, 'preview', id=node, field='visible', value=False)
        assert p.call('restore')['node']['surfaces'][0] == original
        assert p.call('preview', id=node, field='layers', value=0)['preview']['layers'] == 0
        assert p.call('restore')['node']['layers'] == 1
        assert not p.call('preview', id=node, field='visible', value=False, ttl_ms=100)['preview']['visible']
        time.sleep(.55)
        assert p.call('inspect', id=node)['visible']
        stats = p.call('stats')
        assert stats['last_restore']['reason'] == 'expiry' and not stats['edit_active']
        assert stats['nodes'] >= 6 and stats['process_ms'] > 0
        p.call('preview', id=node, field='uniform:brightness', value=.2)
    assert p.game.returncode == 0 and not p.errors, list(p.logs)
    end = json.loads(next(line.split(' ',1)[1] for line in p.logs if line.startswith('PROBE_DISCONNECT ')))
    assert end['status'] == 'restored' and end['node']['surfaces'][0] == original
    print(json.dumps(dict(engine=p.version, launch_find_ms=round(cold,2), process_ms=stats["process_ms"],
                          edit_read_ms=[round(x,2) for x in samples], median_ms=round(median(samples),2),
                          disconnect=end['status'], errors=list(p.errors))), flush=True)


def adversarial(engine):
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / 'fixture'
        shutil.copytree(ROOT / "fixture", project, ignore=shutil.ignore_patterns(".godot"))
        with (project / 'wood.gd').open('a') as f:
            f.write('''
	push_error("probe-canary")
func _process(_delta: float) -> void:
	if $Crown.layers == 3:
		$Crown.layers = 7
	if has_node("Twin") and not $Twin.visible:
		$Twin.queue_free()
''')
        with Probe(engine, project) as p:
            crown = p.call('find', path='Crown')['nodes'][0]['id']
            twin = p.call('find', path='Twin')['nodes'][0]['id']
            p.call('preview', id=crown, field='layers', value=3)
            assert p.call('restore')['status'] == 'changed elsewhere'
            assert p.call('inspect', id=crown)['layers'] == 7
            p.call('preview', id=twin, field='visible', value=False)
            time.sleep(.1)
            assert p.call('restore')['status'] == 'node freed'
            require_error(p, 'inspect', id=twin)
            errors = p.call('stats')['recent_errors']
            assert len(errors) == 1 and 'probe-canary' in errors[0], errors
        assert list(p.errors) == errors and p.game.returncode == 0, list(p.logs)
        print("Concurrent replacement, freed node, injected diagnostic OK", flush=True)


async def stdio(engine):
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "server.py")],
                                   env={"GODOT_BIN":str(engine)})
    async with stdio_client(params) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            async def call(name, **args):
                result = await s.call_tool(name, args)
                assert not result.isError, result.content
                return result.structuredContent
            assert len((await s.list_tools()).tools) == 5
            tail = await call("scene_tree", offset=4)
            assert [r["path"].split("/")[-1] for r in tail["nodes"]] == ["Other", "Grove"]
            assert tail["next_offset"] is None and not tail["truncated"]
            assert (await s.call_tool("scene_tree", {"offset": -1})).isError
            n = (await call("scene_tree", path="Crown"))['nodes'][0]
            assert (await call("inspect_node",node_id=n['id']))['visible']
            assert not (await call("preview",node_id=n["id"],field="visible",value=False))['preview']['visible']
            assert (await call("restore"))['node']['visible']
            edited = await call('preview', node_id=n['id'], field='uniform:brightness', value=.22)
            assert edited['preview']['surfaces'][0]['floats']['brightness'] == .22
            assert (await call('restore'))['node']['surfaces'] == n['surfaces']
            result = await call("diagnostics")
            assert not result["recent_errors"] and result["display"] == "headless", result
            print("MCP stdio OK", result["version"], flush=True)


if __name__ == '__main__':
    if len(sys.argv)<2 or not __debug__:
        raise SystemExit("Use python tests/check.py /path/to/godot [more engines] without -O")
    for item in sys.argv[1:]:
        binary = Path(item).absolute()
        direct(binary)
        adversarial(binary)
        asyncio.run(stdio(binary))
