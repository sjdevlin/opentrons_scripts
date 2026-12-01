# Opentrons scripts

Collection of 38 Opentrons Python protocols and experimental variants, imported from the existing `py310-env` working folder. Original script filenames, directory layout, and contents are preserved.

## Contents

- Phase plot protocols: `Phase_Plot_*.py`, `phase_plot_*.py`, and dated `script_*.py` variants.
- Emulsion protocols: `emuslion_*.py`, `manual_emulsion.py`, `one_cell_emulsion.py`, and `sparse_emulsion_*.py`.
- Droplet optimisation: `droplet_layer_optimization/`.
- Annealing, depth tests, evaporation experiments, and protocol templates.
- `MasterLabel_rows.sql`: accompanying label data (CSV-style content despite its extension).
- Existing Python tooling configuration: `pyproject.toml`, `requirements-dev.txt`, and `.pre-commit-config.yaml`.

## Working with protocols

These are individual protocol scripts rather than an installable application. The existing development configuration targets Python 3.10. Protocol API levels vary by file (2.3, 2.14, and 2.27); inspect the selected protocol's metadata and labware definitions before using it with the Opentrons software and robot.

Optional development environment:

```sh
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

The development requirements contain code-quality tools; they do not install the Opentrons runtime. Validate and simulate the chosen protocol in an appropriate Opentrons environment before robot execution.

## Import validation

A static Python syntax check was performed without executing protocols. Two pre-existing errors were retained for later correction:

- `Phase_Plot_29Oct.py`, line 149: unexpected indent.
- `one_cell_emulsion.py`, line 76: invalid syntax.

The other 36 scripts passed the syntax check. Robot simulation and hardware execution were not performed.

Virtual environments, Python caches, macOS metadata, local editor settings, and the generic Copilot scaffold were excluded from the import.
