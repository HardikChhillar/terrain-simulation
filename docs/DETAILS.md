# Contour Map Terrain Simulation System

**Advanced 3D terrain analysis and hydrological simulation from topographic contour maps**

---

## � NEW: Advanced MPM Snow/Ice Physics!

**We now have TWO simulation systems:**

### 1. **Original System** (contour_simulator.py + run_simulation.py)
- ✅ Fast terrain analysis from contour maps
- ✅ Water flow with D8 algorithm
- ✅ Simple ice/snow modeling
- ✅ Great for quick overview analysis
- ⏱️ ~30 seconds to run

### 2. **Advanced MPM System** (advanced_snow_simulation.py) ⭐ NEW!
- ✅ **Real physics**: Material Point Method with full elastoplasticity
- ✅ **3000+ particles** with individual temperature, phase, deformation
- ✅ **Calendar-driven climate**: Seasonal temperature/precipitation cycles
- ✅ **Phase changes**: Ice melts to water, refreezes
- ✅ **Live animation**: MP4 video export with real-time data
- ✅ **Avalanches**: Realistic snow sliding and accumulation
- ⏱️ ~5 minutes for full seasonal cycle

**📚 See [MPM_GUIDE.md](MPM_GUIDE.md) for complete documentation of the advanced system**

**🚀 Quick comparison:**
```bash
python compare_simulations.py  # Interactive demo of both systems
```

---

## �🏔️ Features (Original System)

### Core Capabilities
1. **Contour Map Analysis**
   - Parse contour lines (elevation data)
   - Build Digital Elevation Model (DEM)
   - Automatic interpolation between contours
   - Support for any scale (1:10,000 to 1:100,000+)

2. **Terrain Analysis**
   - Slope calculation (gradient magnitude in degrees)
   - Aspect analysis (slope direction)
   - Peak and valley identification
   - Terrain classification (flat/moderate/steep/mountainous)
   - Hillshade visualization

3. **Water Flow Simulation**
   - D8 flow direction algorithm
   - Flow accumulation (drainage networks)
   - Water ponding in depressions
   - Rainfall simulation
   - Real-time flow dynamics

4. **Ice/Snow Simulation**
   - Temperature gradient based on elevation
   - Snow accumulation at cold elevations
   - Melting dynamics
   - Glacier flow (slow downhill movement)
   - Seasonal variations

5. **Advanced Visualization**
   - 3D terrain rendering with realistic hillshade
   - Contour overlay on 3D models
   - Multi-panel analysis (elevation/slope/aspect)
   - Animated water flow
   - Combined water + ice visualization

## 📊 Scientific Basis

### Hydrological Model
- **D8 Flow Algorithm**: Water flows to steepest of 8 neighbors
- **Manning's Equation**: Flow velocity based on slope and roughness
- **Mass Conservation**: Water volume preserved during simulation
- **Evaporation**: Gradual water loss over time

### Glacial Physics
- **Lapse Rate**: Temperature decreases ~6.5°C per 1000m elevation
- **Accumulation**: Snow builds up where T < 0°C
- **Ablation**: Melting proportional to temperature
- **Ice Flow**: Plastic deformation under gravity (simplified)

## 🚀 Quick Start

### Installation
```bash
pip install -r requirements.txt
```

### Run Original Simulation (Fast)
```bash
python run_simulation.py
```

This runs 3 scenarios:
1. **Conical Hill** - Simple symmetrical terrain
2. **Valley** - Water collection demonstration
3. **Mountain Range** - Complex multi-peak terrain

Outputs: PNG images for each scenario showing terrain, water flow, and ice accumulation.

### Run Advanced MPM Simulation (Realistic Physics) ⭐ NEW!
```bash
python advanced_snow_simulation.py
```

This simulates:
- **500 frames** (~250 days of simulation)
- **Seasonal cycle** from winter through summer
- **3000+ snow particles** with real physics
- **Phase changes** (melting/freezing)
- **Live climate data** (temperature, precipitation)

Outputs: `simulation_output/snow_simulation.mp4` video + PNG frames

### Compare Both Systems
```bash
python compare_simulations.py
```

Interactive menu to run either or both systems with side-by-side comparison.

## 📥 Input Data Formats

### Option 1: JSON File
```json
{
  "contours": [
    {
      "points": [[x1, y1], [x2, y2], ...],
      "elevation": 100
    },
    {
      "points": [[x1, y1], [x2, y2], ...],
      "elevation": 110
    }
  ],
  "contour_interval": 10,
  "bounds": {
    "xmin": 0,
    "xmax": 1000,
    "ymin": 0,
    "ymax": 1000
  },
  "scale": "1:50000"
}
```

Load: `data = ContourDataLoader.from_json('your_map.json')`

### Option 2: CSV File
```csv
elevation,x,y
100,10,20
100,11,21
110,10,20
```

Load: `data = ContourDataLoader.from_csv('your_map.csv')`

### Option 3: Manual Entry
```python
data = ContourDataLoader.from_manual_input()
```

Interactive prompts will guide you through entering:
- Contour interval (e.g., 10 meters)
- Map scale (e.g., 1:50000)
- Points for each contour line

### Option 4: Generate Examples
```bash
python data_loader.py
```
Creates `example_contours.json` and `example_contours.csv`

## 📝 Usage Examples

### Basic Terrain Analysis
```python
from contour_simulator import ContourMapAnalyzer, print_analysis_report

# Load your data
analyzer = ContourMapAnalyzer(contour_data, scale=1.0, units="meters")

# Get comprehensive analysis
analysis = analyzer.analyze_terrain()
print_analysis_report(analysis)
```

Output:
```
==============================================================
TERRAIN ANALYSIS REPORT
==============================================================

📊 ELEVATION STATISTICS:
  • Minimum: 100.0 m
  • Maximum: 290.0 m
  • Mean: 195.3 m
  • Range: 190.0 m
  • Std Dev: 45.2 m

⛰️  SLOPE ANALYSIS:
  • Average Slope: 12.3°
  • Maximum Slope: 38.7°
  • Steep Areas (>30°): 8.5%
  • Terrain Type: Moderate

🏔️  TOPOGRAPHIC FEATURES:
  • Peaks Identified: 3
  • Valleys Identified: 2
  • Contour Interval: 10 m
  • Total Contours: 20

💧 HYDROLOGICAL INSIGHTS:
  ✓ Moderate slopes - water will pond in valleys
  ✓ Lower erosion risk

❄️  ICE/SNOW ACCUMULATION POTENTIAL:
  • Seasonal snow likely at higher elevations
==============================================================
```

### Water Flow Simulation
```python
from contour_simulator import WaterFlowSimulator, TerrainVisualizer

# Create simulator
water_sim = WaterFlowSimulator(analyzer.dem, analyzer.grid_x, analyzer.grid_y)

# Add rainfall
water_sim.add_rainfall(amount=5.0)  # 5m uniform rain

# Simulate 50 time steps
for step in range(50):
    water_sim.simulate_step(dt=0.1)

# Visualize results
viz = TerrainVisualizer(analyzer)
fig = viz.plot_combined_simulation(water_sim, ice_sim)
```

### Ice/Snow Simulation
```python
from contour_simulator import IceSimulator

# Create simulator
ice_sim = IceSimulator(analyzer.dem, analyzer.grid_x, analyzer.grid_y)

# Set temperature (colder at high elevation)
ice_sim.set_temperature_gradient(base_temp=5, lapse_rate=-0.0065)

# Add snowfall cycles
for cycle in range(10):
    ice_sim.add_snowfall(amount=0.5, temp_threshold=0)
    ice_sim.simulate_melting(dt=0.1)
    ice_sim.simulate_glacier_flow(dt=0.1)
```

## 🎨 Visualization Options

### 1. 3D Terrain with Contours
```python
viz = TerrainVisualizer(analyzer)
fig, ax = viz.plot_3d_terrain(show_contours=True)
plt.savefig('terrain_3d.png', dpi=300)
```

### 2. Slope Analysis Grid
```python
fig = viz.plot_slope_analysis()
# Shows: elevation, slope, aspect, hillshade
```

### 3. Animated Water Flow
```python
fig, anim = viz.animate_water_flow(water_sim, num_frames=100)
anim.save('water_flow.gif', writer='pillow', fps=10)
```

## 🔬 Advanced Features

### Calculate Flow Accumulation
```python
flow_dir = water_sim.calculate_flow_direction()
flow_accum = water_sim.calculate_flow_accumulation()

# High accumulation = main drainage channels
```

### Identify Peaks and Valleys
```python
features = analyzer.identify_peaks_valleys()
print(f"Found {len(features['peaks'])} peaks")
print(f"Found {len(features['valleys'])} valleys")
```

### Custom Temperature Profiles
```python
# Simulate different climate scenarios
ice_sim.set_temperature_gradient(base_temp=10, lapse_rate=-0.008)  # Warmer
ice_sim.set_temperature_gradient(base_temp=-5, lapse_rate=-0.006)  # Colder
```

## 📐 Understanding Map Scales

Map scale determines real-world distances:

| Scale | Meaning | Example |
|-------|---------|---------|
| 1:10,000 | 1cm = 100m | Detailed topographic maps |
| 1:25,000 | 1cm = 250m | Hiking maps |
| 1:50,000 | 1cm = 500m | Standard topo maps |
| 1:100,000 | 1cm = 1km | Regional planning |

The system automatically applies scale corrections to calculations.

## 🎯 Real-World Applications

1. **Hydrology**: Predict flood zones, design drainage
2. **Civil Engineering**: Road/dam planning, cut-fill analysis
3. **Environmental**: Erosion modeling, watershed management
4. **Agriculture**: Irrigation planning, soil conservation
5. **Glaciology**: Ice sheet dynamics, climate impact
6. **Disaster Management**: Landslide risk, avalanche paths
7. **Military**: Tactical terrain analysis
8. **Recreation**: Trail planning, ski resort design

## 📊 Output Files

Running `run_simulation.py` generates:

```
terrain_3d_hill.png           # 3D view with contours
slope_analysis_hill.png        # 4-panel slope/aspect/hillshade
water_flow_hill.png            # Water accumulation + drainage
ice_simulation_hill.png        # Ice thickness + temperature
combined_simulation_hill.png   # Water + ice together

(Same for _valley and _mountains scenarios)
```

## 🧮 Technical Details

### DEM Construction
- **Interpolation**: Cubic spline (scipy.interpolate.griddata)
- **Smoothing**: Gaussian filter (σ=1.0)
- **Resolution**: 100x100 grid (customizable)

### Slope Calculation
```
slope = arctan(√(dx² + dy²))
```
Where dx, dy are elevation gradients

### Aspect Calculation
```
aspect = atan2(-dy, dx)
```
0° = North, 90° = East, 180° = South, 270° = West

### Flow Direction (D8)
8 possible directions coded as powers of 2:
```
32  64  128
16  [X]  1
8    4   2
```

## 🐛 Troubleshooting

**Issue**: DEM looks blocky
- **Solution**: Increase resolution in `build_dem(resolution=200)`

**Issue**: Water flows unrealistically
- **Solution**: Adjust flow_rate parameter or time step (dt)

**Issue**: No ice accumulation
- **Solution**: Check temperature gradient; may need colder base_temp

**Issue**: Simulation too slow
- **Solution**: Reduce grid resolution or number of time steps

## 🔧 Customization

### Change Color Schemes
```python
# Terrain: 'terrain', 'gist_earth', 'BrBG'
# Water: 'Blues', 'ocean', 'GnBu'
# Ice: 'winter', 'cool', 'ice'

ax.imshow(dem, cmap='gist_earth')
```

### Adjust Physics Parameters
```python
# Water flow rate (0-1)
flow_rate = 0.5  # Lower = slower flow

# Ice flow rate
ice_flow_rate = 0.01  # Lower = slower glaciers

# Evaporation rate
evaporation = 0.99  # Higher = faster drying
```

## 📚 Further Reading

- **Hydrology**: O'Callaghan & Mark (1984) - D8 flow algorithm
- **Glaciology**: Cuffey & Paterson (2010) - The Physics of Glaciers
- **DEM Analysis**: Hengl & Reuter (2008) - Geomorphometry
- **Terrain Modeling**: Burrough & McDonnell (1998) - GIS Principles

## 🤝 Contributing

To add features:
1. Extend relevant class (Analyzer, Simulator, Visualizer)
2. Add tests in examples
3. Update documentation

## 📄 License

MIT License - free for research and commercial use

## 💡 Tips

1. **High-quality contours** → Better DEM → More accurate simulation
2. **Smaller contour intervals** → Finer terrain details
3. **Longer simulations** → Equilibrium states (water/ice)
4. **Multiple scenarios** → Compare climate/rainfall impacts

---

**Created for accurate terrain analysis and hydrological simulation**
