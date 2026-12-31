# Studio Godot Probe

Inspect procedural Godot 4 scenes from a stdio MCP client. Five tools can inspect the scene, make one temporary edit at a time and read it back without a restart. An original scene of five cubes exercises material sharing, per-surface overrides and MultiMesh instances. No game assets or third-party addon code are included. Built by Pilfered Parrot and released under the [MIT License](LICENSE).

## Try a reversible edit

From this directory, run the demo with Python 3.11 or newer and a Godot 4 editor executable. It uses only the Python standard library.

~~~sh
python3 -I -S -B demo.py /absolute/path/to/godot
~~~

Watch the brightness of Crown, Twin and Grove. They start with the same material. Only Crown changes, then all three return to their original values.

## Test the MCP server

Use Python 3.11+ and a Godot editor executable. The main check launches separate headless test processes with Dummy audio. The client and server use the official Python MCP SDK.

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tests/check.py /absolute/path/to/godot
~~~

The test accepts additional Godot executables. It prints launch time, the 20 separate preview and readback timings, rollback evidence, and the result of a real MCP client conversation. The negative test injects one known diagnostic into a temporary copy.

For a headless benchmark, run `.venv/bin/python tests/scale.py /absolute/path/to/godot`. A temporary scene has 10,001 nodes. A test-only subclass times searches inside the engine. Each case also measures the Python bridge round trip, including the wait for the next frame. The script checks the result order, page boundaries, the final searchable node, preview and rollback. It reports nine samples after one warm-up per case.

For a Linux visual check with Xvfb and Mesa lavapipe at the paths in the script, choose a new output directory.

~~~sh
bash tests/pictures.sh /absolute/path/to/godot /tmp/probe-pictures
~~~

The visual test captures three images on a private X server. It compares the PNG bytes before, during and after the preview. It uses software Vulkan even with the RTX binary.

## Connect a client

Use the absolute path to .venv/bin/python as the stdio executable, the absolute path to server.py as its sole argument, and GODOT_BIN as an environment variable pointing to the Godot executable. The default project is fixture. Every client gets a dedicated game process. The server runs the game headless and exits it when the session closes.

1. Call scene_tree with shader set to res://crown.gdshader. Crown, Twin and Grove share a material. Other has a surface override whose shader mentions that filename only in a comment.
2. Pass Crown's id string as node_id to inspect_node. IDs are strings because resource IDs can exceed exact JSON number precision. Use IDs from the current process only.
3. Call preview with that node_id, field uniform:brightness and value 0.08. Inspect Twin and Grove again. Their material IDs and original brightness should be unchanged.
4. Call restore and check the returned material ID and brightness against the original. The default timeout is 15 seconds, adjustable from 100 ms to 60 seconds. The other preview fields are visible (boolean) and layers (integer mask).
5. Call diagnostics for the display backend, engine version, node count, Godot's process-time monitor in milliseconds, recent console warnings and errors, and last rollback. Process time can remain zero until the first monitor update. Console capture is bounded to 25 matching lines, each up to 2048 characters.

## Read more than one page

Pass the returned `next_offset` as `offset` to `scene_tree` with the same filters until it returns null. Each call starts a fresh breadth-first traversal and skips that many scene nodes before applying the filters. For example, a page with 100 matches after visiting 106 nodes resumes at offset 106. A final `scan_limit_reached` of true means nodes beyond the 10,000-node search limit remain unread. A live scene can add, remove or reorder nodes between calls, causing repeats or omissions. Repeat the search on a stable scene when exact coverage matters.

## Try another project

In a disposable copy of a trusted game, copy fixture/studio_probe.gd to the project root. Add StudioProbe="*res://studio_probe.gd" under [autoload] in project.godot. Set PROBE_PROJECT to the absolute project directory. If the project relies on imported assets or registered classes, import it with the matching Godot build first. The sample launch allows ten seconds for connection, then two seconds per command. A full game may need longer or a different launcher. The bridge cannot sandbox project scripts. The launcher isolates the usual XDG data, config and cache directories, and requests a controller filter. It does not isolate all device or filesystem access.

## Limits worth testing

- The probe activates only in debug runs outside the editor UI and export templates, with launch credentials. The game connects outward to an ephemeral loopback listener. A random session key pairs the launched process with the client. No general-purpose property assignment, method invocation or script evaluation is exposed.
- Searches cover the current scene, up to 10,000 nodes and 100 matching rows, with a truncation flag. Path search is a case-sensitive substring. Exact shader matching uses the effective material's resource path for MeshInstance3D and MultiMeshInstance3D, up to 32 surfaces and 64 uniform entries per surface. It does not resolve additional passes, material overlays, per-instance uniforms or RenderingServer-only objects.
- A float preview duplicates a single-surface ShaderMaterial as a temporary node override. All instances of one MultiMesh change together. Restoration compares the property with the applied value or object reference before writing. A changed assignment wins. In-place changes to the temporary duplicate and concurrent writes of an identical value cannot be distinguished. Rollback depends on the game processing frames.
- Diagnostics report engine process time, not GPU execution. The tests establish correctness on this sample. Large scenes, ray tracing and performance under real gameplay need independent verification.

## Support the work

If this saved you a few restarts, you can help us build and share more Godot tools. [Support Pilfered Parrot on Patreon](https://www.patreon.com/c/PilferedParrot).
