"""
ADVANCED SNOW/ICE SIMULATION WITH MPM (Material Point Method)
- Real physics: gravity, elasticity, plasticity, hardening
- Seasonal climate system with calendar-driven weather
- Live visualization of snow accumulation, melting, avalanches
- Export to video/frames
"""

import taichi as ti
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, FFMpegWriter
from datetime import datetime, timedelta
import json
from pathlib import Path

# Initialize Taichi (GPU if available, fallback to CPU)
try:
    ti.init(arch=ti.cuda)
except:
    ti.init(arch=ti.cpu)

# ============================================================================
# SIMULATION PARAMETERS
# ============================================================================

# Grid resolution (higher = more detail, slower)
GRID_RES = 128
DIM = 2  # 2D simulation

# Material properties
DENSITY = 400.0  # Snow density (kg/m³)
YOUNG_MODULUS = 1.4e5  # Elastic modulus (Pa)
POISSON_RATIO = 0.2  # Poisson's ratio
HARDENING_COEFF = 10.0  # Plasticity hardening
CRITICAL_COMPRESSION = 0.025  # Compression threshold
CRITICAL_STRETCH = 0.0075  # Stretch threshold
FRICTION_ANGLE = 45.0  # Internal friction (degrees)

# Physical constants
GRAVITY = -9.81  # m/s²
DT = 4e-4  # Time step (seconds)
DX = 1.0 / GRID_RES  # Grid spacing

# Thermal properties
MELT_TEMP = 0.0  # °C
FREEZE_TEMP = 0.0  # °C
THERMAL_CONDUCTIVITY = 0.5  # W/(m·K)
LATENT_HEAT = 334000.0  # J/kg (ice → water)

# ============================================================================
# CLIMATE/CALENDAR SYSTEM
# ============================================================================

@ti.data_oriented
class ClimateSystem:
    """Seasonal weather patterns driven by calendar date"""
    
    def __init__(self, start_date="2026-01-01"):
        self.start_date = datetime.strptime(start_date, "%Y-%m-%d")
        self.current_date = self.start_date
        
        # Climate parameters (vary by season)
        self.base_temp = ti.field(dtype=ti.f32, shape=())
        self.precipitation_rate = ti.field(dtype=ti.f32, shape=())
        self.wind_speed = ti.field(dtype=ti.f32, shape=())
        self.solar_radiation = ti.field(dtype=ti.f32, shape=())
        
    def update(self, day_increment=0.1):
        """Advance calendar and update climate"""
        self.current_date += timedelta(days=day_increment)
        
        # Calculate day of year (0-365)
        day_of_year = self.current_date.timetuple().tm_yday
        
        # Seasonal temperature (sinusoidal, peak in summer)
        season_phase = 2 * np.pi * (day_of_year - 80) / 365.0  # Spring equinox = day 80
        base_temp = 10.0 - 15.0 * np.cos(season_phase)  # Range: -5°C to 25°C
        
        # Daily variation (small random fluctuation)
        daily_variation = np.random.randn() * 3.0
        self.base_temp[None] = base_temp + daily_variation
        
        # Precipitation (more in winter/spring)
        precip_factor = 1.0 + 0.5 * np.cos(season_phase + np.pi)
        self.precipitation_rate[None] = max(0, np.random.rand() * precip_factor * 0.05)
        
        # Wind (stronger in winter)
        self.wind_speed[None] = 5.0 + 3.0 * np.cos(season_phase)
        
        # Solar radiation (peak in summer)
        self.solar_radiation[None] = max(0, 500 + 400 * np.sin(season_phase))
        
        return {
            'date': self.current_date.strftime("%Y-%m-%d"),
            'temperature': float(self.base_temp[None]),
            'precipitation': float(self.precipitation_rate[None]),
            'wind': float(self.wind_speed[None]),
            'solar': float(self.solar_radiation[None])
        }

# ============================================================================
# MPM SNOW SIMULATION
# ============================================================================

@ti.data_oriented
class MPMSnowSimulator:
    """Material Point Method for snow with elastoplasticity"""
    
    def __init__(self, max_particles=100000, terrain_dem=None):
        self.max_particles = max_particles
        self.n_particles = ti.field(dtype=ti.i32, shape=())
        
        # Particle data
        self.x = ti.Vector.field(DIM, dtype=ti.f32, shape=max_particles)  # Position
        self.v = ti.Vector.field(DIM, dtype=ti.f32, shape=max_particles)  # Velocity
        self.C = ti.Matrix.field(DIM, DIM, dtype=ti.f32, shape=max_particles)  # Affine momentum
        self.F = ti.Matrix.field(DIM, DIM, dtype=ti.f32, shape=max_particles)  # Deformation gradient
        self.Jp = ti.field(dtype=ti.f32, shape=max_particles)  # Plastic deformation
        self.mass = ti.field(dtype=ti.f32, shape=max_particles)
        self.temperature = ti.field(dtype=ti.f32, shape=max_particles)  # °C
        self.phase = ti.field(dtype=ti.i32, shape=max_particles)  # 0=ice, 1=water
        
        # Grid data
        self.grid_v = ti.Vector.field(DIM, dtype=ti.f32, shape=(GRID_RES, GRID_RES))
        self.grid_m = ti.field(dtype=ti.f32, shape=(GRID_RES, GRID_RES))
        self.grid_temp = ti.field(dtype=ti.f32, shape=(GRID_RES, GRID_RES))
        
        # Terrain (if provided)
        self.terrain = ti.field(dtype=ti.f32, shape=(GRID_RES, GRID_RES))
        if terrain_dem is not None:
            self.load_terrain(terrain_dem)
        
        # Material constants
        self.E = YOUNG_MODULUS
        self.nu = POISSON_RATIO
        self.mu_0 = self.E / (2 * (1 + self.nu))  # Shear modulus
        self.lambda_0 = self.E * self.nu / ((1 + self.nu) * (1 - 2 * self.nu))  # Lame's first
        
    def load_terrain(self, dem):
        """Load terrain elevation map"""
        # Normalize DEM to [0, 0.3] range
        dem_normalized = (dem - dem.min()) / (dem.max() - dem.min()) * 0.3
        
        # Resample to grid resolution
        from scipy.ndimage import zoom
        if dem.shape != (GRID_RES, GRID_RES):
            dem_normalized = zoom(dem_normalized, (GRID_RES/dem.shape[0], GRID_RES/dem.shape[1]))
        
        self.terrain.from_numpy(dem_normalized.astype(np.float32))
    
    @ti.kernel
    def clear_grid(self):
        """Reset grid for current substep"""
        for i, j in self.grid_v:
            self.grid_v[i, j] = ti.Vector.zero(ti.f32, DIM)
            self.grid_m[i, j] = 0.0
            self.grid_temp[i, j] = 0.0
    
    @ti.kernel
    def particle_to_grid(self):
        """Transfer particle data to grid (P2G)"""
        for p in range(self.n_particles[None]):
            if self.phase[p] == 0:  # Only solid particles contribute stress
                # Position in grid coordinates
                base = (self.x[p] / DX - 0.5).cast(int)
                fx = self.x[p] / DX - base.cast(float)
                
                # Quadratic B-spline weights
                w = [0.5 * (1.5 - fx)**2, 0.75 - (fx - 1.0)**2, 0.5 * (fx - 0.5)**2]
                
                # Compute stress (snow constitutive model)
                F = self.F[p]
                J = F.determinant()
                
                # Singular value decomposition for plasticity
                U, sig, V = ti.svd(F)
                
                # Clamp singular values (plasticity projection)
                sig_new = sig
                for d in ti.static(range(DIM)):
                    sig_new[d, d] = ti.min(ti.max(sig[d, d], 1.0 - CRITICAL_COMPRESSION), 
                                           1.0 + CRITICAL_STRETCH)
                
                # Update plastic deformation
                self.Jp[p] = ti.max(self.Jp[p] * J / sig_new.determinant(), 0.6)
                
                # Compute PK1 stress
                F_new = U @ sig_new @ V.transpose()
                
                # Hardening
                h = ti.exp(HARDENING_COEFF * (1.0 - self.Jp[p]))
                mu = self.mu_0 * h
                lam = self.lambda_0 * h
                
                # Kirchhoff stress
                stress = 2 * mu * (F - F_new) @ F.transpose() + \
                        ti.Matrix.identity(ti.f32, DIM) * lam * J * (J - 1)
                
                stress = (-DT * 4 * DX * DX) * stress / DX**2
                affine = stress + self.mass[p] * self.C[p]
                
                # Scatter to grid
                for i in ti.static(range(3)):
                    for j in ti.static(range(3)):
                        offset = ti.Vector([i, j])
                        dpos = (offset.cast(float) - fx) * DX
                        weight = w[i][0] * w[j][1]
                        
                        grid_idx = base + offset
                        if 0 <= grid_idx[0] < GRID_RES and 0 <= grid_idx[1] < GRID_RES:
                            self.grid_v[grid_idx] += weight * (self.mass[p] * self.v[p] + affine @ dpos)
                            self.grid_m[grid_idx] += weight * self.mass[p]
                            self.grid_temp[grid_idx] += weight * self.mass[p] * self.temperature[p]
    
    @ti.kernel
    def grid_update(self, gravity: ti.f32, climate_temp: ti.f32):
        """Update grid velocities and apply boundary conditions"""
        for i, j in self.grid_v:
            if self.grid_m[i, j] > 0:
                # Normalize by mass
                self.grid_v[i, j] /= self.grid_m[i, j]
                self.grid_temp[i, j] /= self.grid_m[i, j]
                
                # Apply gravity
                self.grid_v[i, j][1] += gravity * DT
                
                # Thermal exchange with climate
                self.grid_temp[i, j] += (climate_temp - self.grid_temp[i, j]) * 0.01
                
                # Terrain collision
                terrain_height = self.terrain[i, j]
                y_pos = j * DX
                if y_pos < terrain_height and self.grid_v[i, j][1] < 0:
                    self.grid_v[i, j][1] = 0.0
                    self.grid_v[i, j][0] *= 0.8  # Friction
                
                # Boundary conditions (sticky walls)
                boundary = 3
                if i < boundary and self.grid_v[i, j][0] < 0:
                    self.grid_v[i, j][0] = 0
                if i > GRID_RES - boundary and self.grid_v[i, j][0] > 0:
                    self.grid_v[i, j][0] = 0
                if j < boundary and self.grid_v[i, j][1] < 0:
                    self.grid_v[i, j][1] = 0
                if j > GRID_RES - boundary and self.grid_v[i, j][1] > 0:
                    self.grid_v[i, j][1] = 0
    
    @ti.kernel
    def grid_to_particle(self):
        """Transfer grid data back to particles (G2P)"""
        for p in range(self.n_particles[None]):
            base = (self.x[p] / DX - 0.5).cast(int)
            fx = self.x[p] / DX - base.cast(float)
            
            w = [0.5 * (1.5 - fx)**2, 0.75 - (fx - 1.0)**2, 0.5 * (fx - 0.5)**2]
            
            new_v = ti.Vector.zero(ti.f32, DIM)
            new_C = ti.Matrix.zero(ti.f32, DIM, DIM)
            new_temp = 0.0
            
            for i in ti.static(range(3)):
                for j in ti.static(range(3)):
                    offset = ti.Vector([i, j])
                    dpos = (offset.cast(float) - fx) * DX
                    weight = w[i][0] * w[j][1]
                    
                    grid_idx = base + offset
                    if 0 <= grid_idx[0] < GRID_RES and 0 <= grid_idx[1] < GRID_RES:
                        g_v = self.grid_v[grid_idx]
                        new_v += weight * g_v
                        new_C += 4 * weight * g_v.outer_product(dpos) / DX**2
                        new_temp += weight * self.grid_temp[grid_idx]
            
            self.v[p] = new_v
            self.C[p] = new_C
            self.temperature[p] = new_temp
            
            # Advect position
            self.x[p] += self.v[p] * DT
            
            # Update deformation gradient
            self.F[p] = (ti.Matrix.identity(ti.f32, DIM) + DT * self.C[p]) @ self.F[p]
            
            # Phase change (melting)
            if self.temperature[p] > MELT_TEMP and self.phase[p] == 0:
                self.phase[p] = 1  # Melt to water
                self.F[p] = ti.Matrix.identity(ti.f32, DIM)  # Reset deformation
    
    def add_snow(self, num_particles, x_range=(0.2, 0.8), y_pos=0.9, temp=-5.0):
        """Add snow particles at top"""
        n = self.n_particles[None]
        if n + num_particles > self.max_particles:
            num_particles = self.max_particles - n
        
        for i in range(num_particles):
            idx = n + i
            self.x[idx] = [np.random.uniform(*x_range), y_pos + np.random.rand() * 0.05]
            self.v[idx] = [0.0, 0.0]
            self.C[idx] = [[0.0, 0.0], [0.0, 0.0]]
            self.F[idx] = [[1.0, 0.0], [0.0, 1.0]]
            self.Jp[idx] = 1.0
            self.mass[idx] = 1.0
            self.temperature[idx] = temp
            self.phase[idx] = 0  # Ice
        
        self.n_particles[None] += num_particles
    
    def substep(self, climate_temp):
        """Single simulation substep"""
        self.clear_grid()
        self.particle_to_grid()
        self.grid_update(GRAVITY, climate_temp)
        self.grid_to_particle()
    
    def step(self, substeps, climate_temp):
        """Full simulation step with multiple substeps"""
        for _ in range(substeps):
            self.substep(climate_temp)

# ============================================================================
# VISUALIZATION SYSTEM
# ============================================================================

class LiveVisualizer:
    """Real-time visualization with climate data overlay"""
    
    def __init__(self, simulator, climate, output_dir="simulation_output"):
        self.sim = simulator
        self.climate = climate
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Create figure with subplots
        self.fig = plt.figure(figsize=(18, 10))
        gs = self.fig.add_gridspec(2, 3, hspace=0.3, wspace=0.3)
        
        self.ax_main = self.fig.add_subplot(gs[:, :2])  # Main simulation
        self.ax_temp = self.fig.add_subplot(gs[0, 2])   # Temperature
        self.ax_precip = self.fig.add_subplot(gs[1, 2]) # Precipitation
        
        self.frame_count = 0
        self.frames = []
        
    def render_frame(self):
        """Render current simulation state"""
        # Clear axes
        self.ax_main.clear()
        self.ax_temp.clear()
        self.ax_precip.clear()
        
        # Get particle positions
        n = self.sim.n_particles[None]
        if n > 0:
            positions = self.sim.x.to_numpy()[:n]
            temps = self.sim.temperature.to_numpy()[:n]
            phases = self.sim.phase.to_numpy()[:n]
            
            # Main view - color by temperature
            ice_mask = phases == 0
            water_mask = phases == 1
            
            if ice_mask.any():
                scatter_ice = self.ax_main.scatter(
                    positions[ice_mask, 0], positions[ice_mask, 1],
                    c=temps[ice_mask], s=3, cmap='coolwarm', vmin=-20, vmax=10,
                    alpha=0.8, edgecolors='none'
                )
            
            if water_mask.any():
                self.ax_main.scatter(
                    positions[water_mask, 0], positions[water_mask, 1],
                    c='blue', s=2, alpha=0.6, edgecolors='none'
                )
        
        # Draw terrain
        terrain_np = self.sim.terrain.to_numpy()
        x = np.linspace(0, 1, GRID_RES)
        self.ax_main.fill_between(x, 0, terrain_np[:, 0], color='brown', alpha=0.5)
        
        # Get climate data
        climate_data = self.climate.update(day_increment=0.5)
        
        # Labels and title
        self.ax_main.set_xlim(0, 1)
        self.ax_main.set_ylim(0, 1)
        self.ax_main.set_aspect('equal')
        self.ax_main.set_title(
            f"Snow/Ice Simulation | Date: {climate_data['date']} | "
            f"Particles: {n} | Temp: {climate_data['temperature']:.1f}°C",
            fontsize=12, fontweight='bold'
        )
        self.ax_main.set_xlabel('X Position (normalized)')
        self.ax_main.set_ylabel('Y Position (normalized)')
        
        # Temperature gauge
        temp = climate_data['temperature']
        self.ax_temp.barh(['Climate'], [temp], color='red' if temp > 0 else 'blue')
        self.ax_temp.set_xlim(-20, 30)
        self.ax_temp.axvline(0, color='black', linestyle='--', linewidth=1)
        self.ax_temp.set_xlabel('Temperature (°C)')
        self.ax_temp.set_title('Current Temperature')
        self.ax_temp.grid(True, alpha=0.3)
        
        # Precipitation gauge
        precip = climate_data['precipitation']
        self.ax_precip.bar(['Precip'], [precip * 100], color='steelblue')
        self.ax_precip.set_ylim(0, 10)
        self.ax_precip.set_ylabel('Rate (%)')
        self.ax_precip.set_title('Precipitation Rate')
        self.ax_precip.grid(True, alpha=0.3)
        
        # Add stats text
        stats_text = (
            f"Wind: {climate_data['wind']:.1f} m/s\n"
            f"Solar: {climate_data['solar']:.0f} W/m²"
        )
        self.fig.text(0.98, 0.02, stats_text, ha='right', va='bottom',
                     fontsize=9, family='monospace',
                     bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        return self.fig
    
    def save_frame(self):
        """Save current frame as PNG"""
        self.render_frame()
        filename = self.output_dir / f"frame_{self.frame_count:05d}.png"
        plt.savefig(filename, dpi=120, bbox_inches='tight')
        self.frames.append(str(filename))
        self.frame_count += 1
        print(f"Saved frame {self.frame_count}", end='\r')
    
    def create_video(self, fps=30):
        """Create MP4 video from frames"""
        if not self.frames:
            print("No frames to create video")
            return
        
        video_path = self.output_dir / "snow_simulation.mp4"
        
        # Use imageio to create video (simpler than FFmpeg)
        import imageio
        with imageio.get_writer(video_path, fps=fps, codec='libx264', quality=8) as writer:
            for frame_path in self.frames:
                image = imageio.imread(frame_path)
                writer.append_data(image)
        
        print(f"\n✓ Video saved: {video_path}")
        return video_path

# ============================================================================
# MAIN SIMULATION RUNNER
# ============================================================================

def load_terrain_from_workspace():
    """Load existing terrain from workspace files"""
    try:
        from contour_simulator import ContourMapAnalyzer
        
        # Try to load example contours
        with open('example_contours.json', 'r') as f:
            contour_data = json.load(f)
        
        analyzer = ContourMapAnalyzer(contour_data, scale=1.0, units="meters")
        return analyzer.dem
    except:
        # Fallback: generate simple terrain
        x = np.linspace(0, 1, 128)
        y = np.linspace(0, 1, 128)
        X, Y = np.meshgrid(x, y)
        
        # Valley-shaped terrain
        terrain = 0.1 + 0.2 * (1 - 4*(X-0.5)**2) * np.exp(-((Y-0.3)**2)*10)
        return terrain

def run_full_simulation(
    num_frames=500,
    particles_per_frame=50,
    substeps=3,
    start_date="2026-01-01",
    output_video=True
):
    """
    Run complete snow/ice simulation with all features
    
    Parameters:
    - num_frames: Total frames to simulate
    - particles_per_frame: New snow particles added each frame
    - substeps: Physics substeps per frame (higher = more stable)
    - start_date: Starting calendar date
    - output_video: Generate MP4 video
    """
    
    print("="*70)
    print("ADVANCED MPM SNOW/ICE SIMULATION")
    print("="*70)
    print(f"Grid Resolution: {GRID_RES}x{GRID_RES}")
    print(f"Max Particles: 100,000")
    print(f"Physics: Material Point Method with elastoplasticity")
    print(f"Climate: Calendar-driven seasonal weather")
    print("="*70)
    
    # Load terrain
    print("\n[1/5] Loading terrain...")
    terrain_dem = load_terrain_from_workspace()
    print(f"  ✓ Terrain loaded: {terrain_dem.shape}")
    
    # Initialize systems
    print("\n[2/5] Initializing physics engine...")
    simulator = MPMSnowSimulator(max_particles=100000, terrain_dem=terrain_dem)
    climate = ClimateSystem(start_date=start_date)
    visualizer = LiveVisualizer(simulator, climate)
    print("  ✓ MPM engine ready")
    
    # Simulation loop
    print(f"\n[3/5] Running simulation ({num_frames} frames)...")
    print("  (This may take several minutes)")
    
    for frame in range(num_frames):
        # Update climate
        climate_data = climate.update(day_increment=0.5)
        
        # Add snow if cold and precipitation
        if climate_data['temperature'] < 5.0 and climate_data['precipitation'] > 0.01:
            num_new = int(particles_per_frame * climate_data['precipitation'] * 20)
            simulator.add_snow(num_new, temp=climate_data['temperature'] - 5)
        
        # Physics step
        simulator.step(substeps, climate_data['temperature'])
        
        # Save frame every 10 steps
        if frame % 10 == 0:
            visualizer.save_frame()
        
        # Progress update
        if frame % 50 == 0:
            print(f"  Frame {frame}/{num_frames} | "
                  f"Date: {climate_data['date']} | "
                  f"Temp: {climate_data['temperature']:.1f}°C | "
                  f"Particles: {simulator.n_particles[None]}")
    
    print("\n[4/5] Finalizing visualization...")
    visualizer.save_frame()  # Save final frame
    
    # Create video
    if output_video:
        print("\n[5/5] Creating video...")
        try:
            video_path = visualizer.create_video(fps=30)
        except Exception as e:
            print(f"  ⚠ Video creation failed: {e}")
            print(f"  But frames are saved in: {visualizer.output_dir}")
    
    print("\n" + "="*70)
    print("SIMULATION COMPLETE!")
    print("="*70)
    print(f"Output directory: {visualizer.output_dir}")
    print(f"Total frames: {visualizer.frame_count}")
    print(f"Final particle count: {simulator.n_particles[None]}")
    print("="*70)
    
    return simulator, climate, visualizer

# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    # Run simulation with seasonal cycle
    # Starting Jan 1 → will show winter→spring→summer progression
    
    print("\n🌨️  Starting Advanced Snow/Ice Simulation with MPM Physics\n")
    
    simulator, climate, viz = run_full_simulation(
        num_frames=500,         # ~250 days of simulation
        particles_per_frame=50,
        substeps=3,
        start_date="2026-01-01",
        output_video=True
    )
    
    print("\n✓ All done! Check 'simulation_output' folder for results.\n")
