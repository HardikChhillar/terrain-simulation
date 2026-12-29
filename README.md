# Terrain and snow simulation

Builds a 3D terrain from contour maps and simulates water flow, ice and snow on it.

## What it does
- Elevation model from contour lines, with slope and aspect
- D8 water-flow routing and pooling
- Material Point Method snow and ice simulation

## Run
    pip install -r requirements.txt
    python run_simulation.py               # terrain and water flow
    python advanced_snow_simulation.py     # MPM snow

## Why this stack
| Choice | Reason |
|---|---|
| NumPy + SciPy | Grid maths and interpolation |
| Taichi | Fast particle simulation from Python |
| Matplotlib + imageio | Plots and video export |

## Status
A learning and research simulation. It has not been validated against field measurements.

Details: [docs/DETAILS.md](docs/DETAILS.md) and [MPM_GUIDE.md](MPM_GUIDE.md)
