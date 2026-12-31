# Pilfered Parrot Studio Tools

Two small experiments you can run on your own machine. Each comes with source, a working example and tests.

## [Studio Godot Probe](studio-godot-probe/)

Can you dim one object without changing the others that share its material? Try a reversible edit in a running Godot 4 scene, inspect the result, then restore the original. The demo needs Python 3.11+ and a Godot 4 editor executable.

```sh
cd studio-godot-probe
python3 -I -S -B demo.py /absolute/path/to/godot
```

The [setup guide](studio-godot-probe/README.md) also shows how to connect an MCP client to search the scene, inspect nodes, preview changes, restore them and read diagnostics. Use a trusted project. The probe runs its scripts locally.

## [When a faster drive looks slower](drive-benchmark/)

A rendering change saves time on every stretch of road. Why does the median GPU time go up? Open `drive-benchmark/index.html` in your browser and switch between counting frames and comparing equal distances. Then try changing the order of the test laps.

The example runs offline with synthetic data. The [calculations and tests](drive-benchmark/README.md) use the Python standard library.

## Downloads and support

[Download either project](https://github.com/PilferedParrot/studio-tools/releases/latest) and unzip it to get started. Both are available under the [MIT License](LICENSE).

If these tools save you a few restarts or help you catch a misleading result, [support Pilfered Parrot on Patreon](https://www.patreon.com/c/PilferedParrot).
