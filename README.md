# Civilization War Simulator

## Milestone 2: Civilization system

This version builds on Milestone 1 and adds civilization identities, capitals, initial territory, settlements, resource deposits and inspection.

## Hardware target

Windows 11, 16 GB RAM, Intel i5, CPU-only. This milestone uses Pygame Community Edition and Python only. It does not require a GPU, PyTorch, or NumPy.

## Requirements

- Windows 10 or 11
- Python 3.11 or 3.12, 64-bit

## Setup

Open PowerShell in the extracted project directory.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

If Python 3.12 is not installed, replace `py -3.12` with `py -3.11`.

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Controls

- N: generate a new random world
- T: toggle civilization territory overlay
- R: toggle resource markers
- F: fit the full map
- G: toggle grid
- M: toggle minimap
- Mouse wheel: zoom
- Right or middle mouse drag: pan
- Left click a tile or settlement: inspect it and its civilization
- Esc: quit

## Milestone 2 features

- Random world dimensions and seed
- Procedural biomes
- Multiple named civilizations with distinct colors
- Capital for each civilization
- Initial territory ownership
- One to three villages per civilization where suitable land is available
- Food, wood, stone, iron and gold resource deposits
- Civilization inspector with territory, settlement and starting resource information
- Tile inspector showing terrain, owner and deposit
- Territory and resource visibility toggles
- Minimap reflects civilization territory

## Configuration

Edit `config.py`:

- `DEFAULT_MIN_WIDTH` and `DEFAULT_MAX_WIDTH`
- `DEFAULT_MIN_HEIGHT` and `DEFAULT_MAX_HEIGHT`
- `DEFAULT_CIVILIZATIONS`

The current default civilization count is 4. The world model supports more than the 16 predefined names and colors by cycling the palette and adding a numeric suffix to repeated names. Practical map size and civilization count are limited by available CPU and memory.

## Next milestone

Milestone 3 will add autonomous troop entities, movement, pathfinding, combat, troop classes and formation behavior.
