"""
Contour Map Terrain Simulation System
- Analyzes topographic contour maps
- Simulates water flow based on slope
- Simulates ice/snow accumulation
- 3D visualization with terrain analysis
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib import cm
from mpl_toolkits.mplot3d import Axes3D
from scipy.interpolate import griddata, RectBivariateSpline
from scipy.ndimage import gaussian_filter
import matplotlib.animation as animation
from matplotlib.colors import LightSource
import json

class ContourMapAnalyzer:
    """Analyze and interpret contour maps"""
    
    def __init__(self, contour_data, scale=1.0, units="meters"):
        """
        Initialize with contour data
        
        contour_data format:
        {
            'contours': [
                {'points': [(x1,y1), (x2,y2), ...], 'elevation': 100},
                {'points': [(x1,y1), (x2,y2), ...], 'elevation': 110},
            ],
            'contour_interval': 10,  # meters between contours
            'bounds': {'xmin': 0, 'xmax': 1000, 'ymin': 0, 'ymax': 1000},
            'scale': '1:50000',  # map scale
        }
        """
        self.contour_data = contour_data
        self.scale = scale
        self.units = units
        self.contour_interval = contour_data.get('contour_interval', 10)
        self.bounds = contour_data.get('bounds', {})
        
        # Parse scale if provided as string
        if isinstance(contour_data.get('scale'), str):
            self.map_scale = self._parse_scale(contour_data['scale'])
        else:
            self.map_scale = contour_data.get('scale', 1.0)
        
        # Build elevation model
        self.dem = None
        self.grid_x = None
        self.grid_y = None
        self.build_dem()
        
    def _parse_scale(self, scale_str):
        """Parse scale string like '1:50000' to float"""
        if ':' in scale_str:
            parts = scale_str.split(':')
            return float(parts[1]) / float(parts[0])
        return float(scale_str)
    
    def build_dem(self, resolution=100):
        """Build Digital Elevation Model from contours"""
        # Extract all points and elevations
        points = []
        elevations = []
        
        for contour in self.contour_data['contours']:
            elevation = contour['elevation']
            for point in contour['points']:
                points.append(point)
                elevations.append(elevation)
        
        if not points:
            raise ValueError("No contour data provided")
        
        points = np.array(points)
        elevations = np.array(elevations)
        
        # Create grid
        xmin = self.bounds.get('xmin', points[:, 0].min())
        xmax = self.bounds.get('xmax', points[:, 0].max())
        ymin = self.bounds.get('ymin', points[:, 1].min())
        ymax = self.bounds.get('ymax', points[:, 1].max())
        
        self.grid_x = np.linspace(xmin, xmax, resolution)
        self.grid_y = np.linspace(ymin, ymax, resolution)
        
        grid_x_2d, grid_y_2d = np.meshgrid(self.grid_x, self.grid_y)
        
        # Interpolate elevation
        self.dem = griddata(
            points, elevations, 
            (grid_x_2d, grid_y_2d), 
            method='cubic',
            fill_value=elevations.min()
        )
        
        # Smooth DEM
        self.dem = gaussian_filter(self.dem, sigma=1.0)
        
        print(f"DEM built: {resolution}x{resolution} grid")
        print(f"Elevation range: {self.dem.min():.1f} - {self.dem.max():.1f} {self.units}")
        
    def calculate_slope(self):
        """Calculate slope (gradient magnitude) in degrees"""
        dy, dx = np.gradient(self.dem)
        
        # Convert to degrees
        slope_rad = np.arctan(np.sqrt(dx**2 + dy**2))
        slope_deg = np.degrees(slope_rad)
        
        return slope_deg
    
    def calculate_aspect(self):
        """Calculate aspect (direction of slope) in degrees"""
        dy, dx = np.gradient(self.dem)
        aspect = np.degrees(np.arctan2(-dy, dx))
        aspect = (aspect + 360) % 360  # Normalize to 0-360
        
        return aspect
    
    def identify_peaks_valleys(self):
        """Identify local maxima (peaks) and minima (valleys)"""
        from scipy.ndimage import maximum_filter, minimum_filter
        
        # Find local maxima
        local_max = maximum_filter(self.dem, size=5)
        peaks = (self.dem == local_max) & (self.dem > np.percentile(self.dem, 90))
        
        # Find local minima
        local_min = minimum_filter(self.dem, size=5)
        valleys = (self.dem == local_min) & (self.dem < np.percentile(self.dem, 10))
        
        peak_coords = np.argwhere(peaks)
        valley_coords = np.argwhere(valleys)
        
        return {
            'peaks': [(self.grid_x[p[1]], self.grid_y[p[0]], self.dem[p[0], p[1]]) 
                      for p in peak_coords],
            'valleys': [(self.grid_x[v[1]], self.grid_y[v[0]], self.dem[v[0], v[1]]) 
                        for v in valley_coords]
        }
    
    def analyze_terrain(self):
        """Comprehensive terrain analysis"""
        slope = self.calculate_slope()
        aspect = self.calculate_aspect()
        features = self.identify_peaks_valleys()
        
        analysis = {
            'elevation_stats': {
                'min': float(self.dem.min()),
                'max': float(self.dem.max()),
                'mean': float(self.dem.mean()),
                'std': float(self.dem.std()),
                'range': float(self.dem.max() - self.dem.min()),
            },
            'slope_stats': {
                'min': float(slope.min()),
                'max': float(slope.max()),
                'mean': float(slope.mean()),
                'steep_percentage': float((slope > 30).sum() / slope.size * 100),
            },
            'peaks': len(features['peaks']),
            'valleys': len(features['valleys']),
            'contour_interval': self.contour_interval,
            'total_contours': len(self.contour_data['contours']),
            'terrain_classification': self._classify_terrain(slope.mean()),
        }
        
        return analysis
    
    def _classify_terrain(self, avg_slope):
        """Classify terrain based on average slope"""
        if avg_slope < 5:
            return "Flat/Gentle"
        elif avg_slope < 15:
            return "Moderate"
        elif avg_slope < 30:
            return "Steep"
        else:
            return "Very Steep/Mountainous"


class WaterFlowSimulator:
    """Simulate water flow based on terrain"""
    
    def __init__(self, dem, grid_x, grid_y):
        self.dem = dem
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.water_level = np.zeros_like(dem)
        self.flow_direction = None
        self.flow_accumulation = None
        
    def calculate_flow_direction(self):
        """Calculate D8 flow direction (8 neighbors)"""
        rows, cols = self.dem.shape
        flow_dir = np.zeros_like(self.dem, dtype=int)
        
        # Direction codes: 1=E, 2=SE, 4=S, 8=SW, 16=W, 32=NW, 64=N, 128=NE
        directions = [
            (0, 1, 1),    # E
            (1, 1, 2),    # SE
            (1, 0, 4),    # S
            (1, -1, 8),   # SW
            (0, -1, 16),  # W
            (-1, -1, 32), # NW
            (-1, 0, 64),  # N
            (-1, 1, 128)  # NE
        ]
        
        for i in range(1, rows-1):
            for j in range(1, cols-1):
                max_slope = 0.0  # only a lower neighbour receives water; a pit has no outflow
                steepest_dir = 0
                
                for di, dj, code in directions:
                    ni, nj = i + di, j + dj
                    if 0 <= ni < rows and 0 <= nj < cols:
                        slope = (self.dem[i, j] - self.dem[ni, nj]) / np.hypot(di, dj)
                        if slope > max_slope:
                            max_slope = slope
                            steepest_dir = code
                
                flow_dir[i, j] = steepest_dir
        
        self.flow_direction = flow_dir
        return flow_dir
    
    def calculate_flow_accumulation(self):
        """Calculate flow accumulation (contributing area)"""
        if self.flow_direction is None:
            self.calculate_flow_direction()
        
        rows, cols = self.dem.shape
        accumulation = np.ones_like(self.dem, dtype=float)
        
        # Sort cells by elevation (process from high to low)
        indices = np.unravel_index(np.argsort(self.dem, axis=None)[::-1], self.dem.shape)
        
        direction_map = {
            1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1),
            16: (0, -1), 32: (-1, -1), 64: (-1, 0), 128: (-1, 1)
        }
        
        for i, j in zip(indices[0], indices[1]):
            flow_code = self.flow_direction[i, j]
            if flow_code in direction_map:
                di, dj = direction_map[flow_code]
                ni, nj = i + di, j + dj
                if 0 <= ni < rows and 0 <= nj < cols:
                    accumulation[ni, nj] += accumulation[i, j]
        
        self.flow_accumulation = accumulation
        return accumulation
    
    def add_rainfall(self, amount=1.0, location=None):
        """Add water to terrain (rainfall)"""
        if location is None:
            # Uniform rainfall
            self.water_level += amount
        else:
            # Localized rainfall
            x, y, radius = location
            for i in range(len(self.grid_y)):
                for j in range(len(self.grid_x)):
                    dist = np.sqrt((self.grid_x[j] - x)**2 + (self.grid_y[i] - y)**2)
                    if dist < radius:
                        self.water_level[i, j] += amount
    
    def simulate_step(self, dt=0.1):
        """Simulate one time step of water flow"""
        new_water = self.water_level.copy()
        rows, cols = self.dem.shape
        
        # Simple flow model: water flows downhill
        for i in range(1, rows-1):
            for j in range(1, cols-1):
                if self.water_level[i, j] > 0.01:
                    # Find downhill neighbors
                    current_height = self.dem[i, j] + self.water_level[i, j]
                    
                    neighbors = [
                        (i-1, j), (i+1, j), (i, j-1), (i, j+1),
                        (i-1, j-1), (i-1, j+1), (i+1, j-1), (i+1, j+1)
                    ]
                    
                    downhill = []
                    for ni, nj in neighbors:
                        if 0 <= ni < rows and 0 <= nj < cols:
                            neighbor_height = self.dem[ni, nj] + self.water_level[ni, nj]
                            if neighbor_height < current_height:
                                downhill.append((ni, nj, current_height - neighbor_height))
                    
                    if downhill:
                        # Distribute water proportional to height difference
                        total_diff = sum(d[2] for d in downhill)
                        flow_rate = 0.5  # Flow coefficient
                        
                        for ni, nj, diff in downhill:
                            transfer = self.water_level[i, j] * (diff / total_diff) * flow_rate * dt
                            transfer = min(transfer, self.water_level[i, j])
                            new_water[i, j] -= transfer
                            new_water[ni, nj] += transfer
        
        # Evaporation
        new_water *= 0.99
        
        self.water_level = new_water
        return self.water_level


class IceSimulator:
    """Simulate ice/snow accumulation and melting"""
    
    def __init__(self, dem, grid_x, grid_y):
        self.dem = dem
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.ice_thickness = np.zeros_like(dem)
        self.temperature = np.zeros_like(dem)
        
    def set_temperature_gradient(self, base_temp=0, lapse_rate=-0.006):
        """Set temperature based on elevation (lapse rate)"""
        # Temperature decreases with elevation
        self.temperature = base_temp + lapse_rate * (self.dem - self.dem.min())
    
    def add_snowfall(self, amount=1.0, temp_threshold=0):
        """Add snow where temperature is below threshold"""
        mask = self.temperature < temp_threshold
        self.ice_thickness[mask] += amount
    
    def simulate_melting(self, dt=0.1):
        """Simulate ice melting based on temperature"""
        # Melt rate proportional to temperature above 0°C
        melt_rate = np.maximum(0, self.temperature) * 0.1 * dt
        self.ice_thickness = np.maximum(0, self.ice_thickness - melt_rate)
        
        return self.ice_thickness
    
    def simulate_glacier_flow(self, dt=0.1):
        """Simple glacier flow (ice flows downhill slowly)"""
        new_ice = self.ice_thickness.copy()
        rows, cols = self.dem.shape
        
        for i in range(1, rows-1):
            for j in range(1, cols-1):
                if self.ice_thickness[i, j] > 1.0:  # Only thick ice flows
                    # Calculate slope
                    dy, dx = np.gradient(self.dem[i-1:i+2, j-1:j+2])
                    slope = np.sqrt(dx[1,1]**2 + dy[1,1]**2)
                    
                    if slope > 0.01:
                        # Flow in steepest descent direction
                        flow_rate = slope * 0.01 * dt
                        
                        # Simple: distribute to lower neighbors
                        neighbors = [(i-1,j), (i+1,j), (i,j-1), (i,j+1)]
                        lower = [(ni, nj) for ni, nj in neighbors 
                                if self.dem[ni, nj] < self.dem[i, j]]
                        
                        if lower:
                            transfer = min(self.ice_thickness[i, j] * flow_rate, 
                                         self.ice_thickness[i, j] * 0.1)
                            for ni, nj in lower:
                                new_ice[i, j] -= transfer / len(lower)
                                new_ice[ni, nj] += transfer / len(lower)
        
        self.ice_thickness = new_ice
        return self.ice_thickness


class TerrainVisualizer:
    """Advanced 3D visualization of terrain and simulations"""
    
    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.fig = None
        self.ax = None
        
    def plot_3d_terrain(self, show_contours=True):
        """Create 3D terrain visualization"""
        fig = plt.figure(figsize=(14, 10))
        ax = fig.add_subplot(111, projection='3d')
        
        X, Y = np.meshgrid(self.analyzer.grid_x, self.analyzer.grid_y)
        Z = self.analyzer.dem
        
        # Create surface with hillshade
        ls = LightSource(azdeg=315, altdeg=45)
        rgb = ls.shade(Z, cmap=cm.terrain, vert_exag=0.1, blend_mode='soft')
        
        surf = ax.plot_surface(X, Y, Z, facecolors=rgb, 
                              linewidth=0, antialiased=True, alpha=0.8)
        
        # Add contour lines
        if show_contours:
            contours = ax.contour(X, Y, Z, levels=20, cmap='gray', 
                                 linewidths=0.5, alpha=0.5)
            ax.clabel(contours, inline=True, fontsize=8)
        
        ax.set_xlabel('X (m)')
        ax.set_ylabel('Y (m)')
        ax.set_zlabel(f'Elevation ({self.analyzer.units})')
        ax.set_title('3D Terrain Model from Contours')
        
        # Adjust view angle
        ax.view_init(elev=30, azim=45)
        
        plt.tight_layout()
        return fig, ax
    
    def plot_slope_analysis(self):
        """Visualize slope analysis"""
        slope = self.analyzer.calculate_slope()
        aspect = self.analyzer.calculate_aspect()
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 12))
        
        # Elevation
        im1 = axes[0, 0].imshow(self.analyzer.dem, cmap='terrain', origin='lower',
                               extent=[self.analyzer.grid_x.min(), self.analyzer.grid_x.max(),
                                      self.analyzer.grid_y.min(), self.analyzer.grid_y.max()])
        axes[0, 0].set_title('Elevation (DEM)')
        axes[0, 0].set_xlabel('X (m)')
        axes[0, 0].set_ylabel('Y (m)')
        plt.colorbar(im1, ax=axes[0, 0], label=f'{self.analyzer.units}')
        
        # Slope
        im2 = axes[0, 1].imshow(slope, cmap='YlOrRd', origin='lower',
                               extent=[self.analyzer.grid_x.min(), self.analyzer.grid_x.max(),
                                      self.analyzer.grid_y.min(), self.analyzer.grid_y.max()])
        axes[0, 1].set_title('Slope Angle')
        axes[0, 1].set_xlabel('X (m)')
        axes[0, 1].set_ylabel('Y (m)')
        plt.colorbar(im2, ax=axes[0, 1], label='Degrees')
        
        # Aspect
        im3 = axes[1, 0].imshow(aspect, cmap='hsv', origin='lower',
                               extent=[self.analyzer.grid_x.min(), self.analyzer.grid_x.max(),
                                      self.analyzer.grid_y.min(), self.analyzer.grid_y.max()])
        axes[1, 0].set_title('Aspect (Slope Direction)')
        axes[1, 0].set_xlabel('X (m)')
        axes[1, 0].set_ylabel('Y (m)')
        plt.colorbar(im3, ax=axes[1, 0], label='Degrees (0=N)')
        
        # Hillshade
        ls = LightSource(azdeg=315, altdeg=45)
        hillshade = ls.hillshade(self.analyzer.dem, vert_exag=0.1)
        axes[1, 1].imshow(hillshade, cmap='gray', origin='lower',
                         extent=[self.analyzer.grid_x.min(), self.analyzer.grid_x.max(),
                                self.analyzer.grid_y.min(), self.analyzer.grid_y.max()])
        axes[1, 1].set_title('Hillshade')
        axes[1, 1].set_xlabel('X (m)')
        axes[1, 1].set_ylabel('Y (m)')
        
        plt.tight_layout()
        return fig
    
    def animate_water_flow(self, water_sim, num_frames=100, interval=50):
        """Create animation of water flow"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # Setup plots
        X, Y = np.meshgrid(self.analyzer.grid_x, self.analyzer.grid_y)
        
        # Terrain
        im1 = ax1.imshow(self.analyzer.dem, cmap='terrain', origin='lower',
                        extent=[self.analyzer.grid_x.min(), self.analyzer.grid_x.max(),
                               self.analyzer.grid_y.min(), self.analyzer.grid_y.max()],
                        alpha=0.6)
        water_im = ax1.imshow(water_sim.water_level, cmap='Blues', origin='lower',
                             extent=[self.analyzer.grid_x.min(), self.analyzer.grid_x.max(),
                                    self.analyzer.grid_y.min(), self.analyzer.grid_y.max()],
                             alpha=0.7, vmin=0, vmax=5)
        ax1.set_title('Water Flow Simulation')
        ax1.set_xlabel('X (m)')
        ax1.set_ylabel('Y (m)')
        plt.colorbar(water_im, ax=ax1, label='Water Depth')
        
        # 3D view
        ax2 = fig.add_subplot(122, projection='3d')
        surf = ax2.plot_surface(X, Y, self.analyzer.dem, cmap='terrain',
                               alpha=0.6, linewidth=0)
        water_surf = ax2.plot_surface(X, Y, self.analyzer.dem + water_sim.water_level,
                                     cmap='Blues', alpha=0.7, linewidth=0)
        ax2.set_xlabel('X (m)')
        ax2.set_ylabel('Y (m)')
        ax2.set_zlabel('Elevation (m)')
        ax2.set_title('3D Water Level')
        
        def update(frame):
            water_sim.simulate_step(dt=0.1)
            
            water_im.set_data(water_sim.water_level)
            
            # Update 3D
            ax2.clear()
            ax2.plot_surface(X, Y, self.analyzer.dem, cmap='terrain',
                           alpha=0.6, linewidth=0)
            ax2.plot_surface(X, Y, self.analyzer.dem + water_sim.water_level,
                           cmap='Blues', alpha=0.7, linewidth=0)
            ax2.set_xlabel('X (m)')
            ax2.set_ylabel('Y (m)')
            ax2.set_zlabel('Elevation (m)')
            ax2.set_title(f'3D Water Level (Frame {frame})')
            
            return water_im,
        
        anim = animation.FuncAnimation(fig, update, frames=num_frames,
                                      interval=interval, blit=False)
        
        return fig, anim
    
    def plot_combined_simulation(self, water_sim, ice_sim):
        """Show water and ice together"""
        fig = plt.figure(figsize=(16, 10))
        
        # 3D view
        ax = fig.add_subplot(111, projection='3d')
        X, Y = np.meshgrid(self.analyzer.grid_x, self.analyzer.grid_y)
        
        # Terrain
        ax.plot_surface(X, Y, self.analyzer.dem, cmap='terrain',
                       alpha=0.5, linewidth=0)
        
        # Water (blue)
        water_mask = water_sim.water_level > 0.1
        if water_mask.any():
            ax.plot_surface(X, Y, 
                          np.where(water_mask, 
                                  self.analyzer.dem + water_sim.water_level,
                                  np.nan),
                          cmap='Blues', alpha=0.7, linewidth=0)
        
        # Ice (white)
        ice_mask = ice_sim.ice_thickness > 0.1
        if ice_mask.any():
            ax.plot_surface(X, Y,
                          np.where(ice_mask,
                                  self.analyzer.dem + ice_sim.ice_thickness,
                                  np.nan),
                          cmap='winter', alpha=0.8, linewidth=0)
        
        ax.set_xlabel('X (m)')
        ax.set_ylabel('Y (m)')
        ax.set_zlabel('Elevation (m)')
        ax.set_title('Combined Water & Ice Simulation')
        ax.view_init(elev=25, azim=45)
        
        plt.tight_layout()
        return fig


def print_analysis_report(analysis):
    """Print formatted terrain analysis report"""
    print("\n" + "="*60)
    print("TERRAIN ANALYSIS REPORT")
    print("="*60)
    
    print("\n📊 ELEVATION STATISTICS:")
    print(f"  • Minimum: {analysis['elevation_stats']['min']:.1f} m")
    print(f"  • Maximum: {analysis['elevation_stats']['max']:.1f} m")
    print(f"  • Mean: {analysis['elevation_stats']['mean']:.1f} m")
    print(f"  • Range: {analysis['elevation_stats']['range']:.1f} m")
    print(f"  • Std Dev: {analysis['elevation_stats']['std']:.1f} m")
    
    print("\n⛰️  SLOPE ANALYSIS:")
    print(f"  • Average Slope: {analysis['slope_stats']['mean']:.1f}°")
    print(f"  • Maximum Slope: {analysis['slope_stats']['max']:.1f}°")
    print(f"  • Steep Areas (>30°): {analysis['slope_stats']['steep_percentage']:.1f}%")
    print(f"  • Terrain Type: {analysis['terrain_classification']}")
    
    print("\n🏔️  TOPOGRAPHIC FEATURES:")
    print(f"  • Peaks Identified: {analysis['peaks']}")
    print(f"  • Valleys Identified: {analysis['valleys']}")
    print(f"  • Contour Interval: {analysis['contour_interval']} m")
    print(f"  • Total Contours: {analysis['total_contours']}")
    
    print("\n💧 HYDROLOGICAL INSIGHTS:")
    if analysis['slope_stats']['mean'] > 15:
        print("  ⚠️  Steep terrain - expect rapid water runoff")
        print("  ⚠️  High erosion potential")
    else:
        print("  ✓ Moderate slopes - water will pond in valleys")
        print("  ✓ Lower erosion risk")
    
    print("\n❄️  ICE/SNOW ACCUMULATION POTENTIAL:")
    if analysis['elevation_stats']['max'] > 3000:
        print("  ⚠️  High elevations - permanent snow possible")
    elif analysis['elevation_stats']['max'] > 2000:
        print("  • Seasonal snow likely at higher elevations")
    else:
        print("  • Snow accumulation depends on local climate")
    
    print("\n" + "="*60)


# Example usage
if __name__ == "__main__":
    print("Contour Map Simulation System - Example")
    print("This is a template. Run with actual contour data.")
