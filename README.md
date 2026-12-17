# Civilization War Simulator

Milestone 1: procedural world generator and map viewer.

## Hardware target

Designed to run on Windows 11 with 16 GB RAM and an Intel i5 CPU without a dedicated graphics card. Rendering uses Pygame Community Edition and the CPU. No GPU or machine-learning packages are required for this milestone.

## Requirements

- Windows 10 or 11
- Python 3.11 or 3.12, 64-bit
- Internet connection for the initial package installation

## Setup on Windows

Open PowerShell in this project folder.

Create a virtual environment:

```powershell
py -3.12 -m venv .venv
```

If Python 3.12 is not installed, use:

```powershell
py -3.11 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this once in the current PowerShell window:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Run:

```powershell
python main.py
```

## Controls

- Mouse wheel: zoom in and out
- Right mouse button or middle mouse button drag: pan
- F: fit the entire map
- G: show or hide grid lines
- M: show or hide minimap
- N: generate a new random world
- Esc: quit

## What this milestone includes

- Random map dimensions for every generated world
- Reproducible random seed displayed in the inspector
- Procedural elevation, moisture and temperature fields
- Grassland, forest, mountain, desert, swamp, snow and water biomes
- Configurable civilization count in the code
- Starting locations distributed across non-water terrain
- Map camera with zoom and pan
- Minimap and biome distribution inspector
- CPU-only rendering

## Configuration

Edit `config.py` to change the default map size range and starting civilization count.

The current application randomly selects a width between 120 and 220 tiles and a height between 100 and 180 tiles. The initial civilization count is 4.

To change the civilization count, edit `DEFAULT_CIVILIZATIONS` in `config.py`.

## Project structure

```text
civilization_war_simulator/
    main.py
    config.py
    requirements.txt
    engine/
        __init__.py
        app.py
        world.py
    generation/
        __init__.py
        noise.py
```

## Milestone 1 acceptance checks

1. The application opens without an error.
2. A generated map contains several biomes.
3. Pressing N generates a different map and seed.
4. Zoom and pan work.
5. F fits the complete map into the map viewport.
6. The minimap and biome percentages are visible.
7. The application remains responsive on CPU-only hardware.

## Next milestone

Civilization identity, starting settlements, ownership areas and resource locations will be added after this world-generation milestone is verified.
