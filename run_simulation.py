"""
Example: Running terrain simulation with sample contour data
Demonstrates water flow and ice accumulation
"""

import numpy as np
import matplotlib.pyplot as plt
from contour_simulator import (
    ContourMapAnalyzer, WaterFlowSimulator, 
    IceSimulator, TerrainVisualizer, print_analysis_report
)

def create_sample_hill_contours():
    """
    Create sample contour data representing a hill
    You can replace this with actual contour data
    """
    
    # Sample: Conical hill with peak at (500, 500)
    contours = []
    
    center_x, center_y = 500, 500
    base_elevation = 100
    
    # Create concentric circular contours
    for i in range(20):
        elevation = base_elevation + i * 10  # 10m interval
        radius = 400 - i * 20
        
        if radius > 0:
            # Generate points around circle
            theta = np.linspace(0, 2*np.pi, 50)
            points = [
                (center_x + radius * np.cos(t), center_y + radius * np.sin(t))
                for t in theta
            ]
            
            contours.append({
                'points': points,
                'elevation': elevation
            })
    
    contour_data = {
        'contours': contours,
        'contour_interval': 10,
        'bounds': {'xmin': 0, 'xmax': 1000, 'ymin': 0, 'ymax': 1000},
        'scale': '1:10000',
    }
    
    return contour_data


def create_valley_contours():
    """Create contours representing a valley"""
    contours = []
    
    # Valley running diagonally
    for i in range(15):
        elevation = 200 - i * 10  # Decreasing elevation
        y_offset = i * 30
        
        # Create curved valley bottom
        x_points = np.linspace(100, 900, 40)
        y_points = 200 + y_offset + 50 * np.sin(x_points / 100)
        
        points = [(x, y) for x, y in zip(x_points, y_points)]
        
        # Mirror to create valley sides
        y_points_upper = y_points + 100 + i * 10
        y_points_lower = y_points - 100 - i * 10
        
        points_upper = [(x, y) for x, y in zip(x_points, y_points_upper)]
        points_lower = [(x, y) for x, y in zip(x_points, y_points_lower)]
        
        contours.append({
            'points': points,
            'elevation': elevation
        })
    
    contour_data = {
        'contours': contours,
        'contour_interval': 10,
        'bounds': {'xmin': 0, 'xmax': 1000, 'ymin': 0, 'ymax': 800},
        'scale': '1:10000',
    }
    
    return contour_data


def create_mountain_range_contours():
    """Create complex mountain range"""
    contours = []
    
    # Multiple peaks
    peaks = [
        (300, 500, 350),  # (x, y, max_elevation)
        (700, 500, 400),
        (500, 300, 320),
    ]
    
    for elevation in range(100, 450, 15):
        points = []
        
        for peak_x, peak_y, peak_elev in peaks:
            if elevation < peak_elev:
                # Calculate radius for this contour
                radius = (peak_elev - elevation) / 2
                
                # Generate points around this peak
                theta = np.linspace(0, 2*np.pi, 30)
                for t in theta:
                    x = peak_x + radius * np.cos(t) + np.random.randn() * 10
                    y = peak_y + radius * np.sin(t) + np.random.randn() * 10
                    points.append((x, y))
        
        if points:
            contours.append({
                'points': points,
                'elevation': elevation
            })
    
    contour_data = {
        'contours': contours,
        'contour_interval': 15,
        'bounds': {'xmin': 0, 'xmax': 1000, 'ymin': 0, 'ymax': 1000},
        'scale': '1:25000',
    }
    
    return contour_data


def run_full_simulation(contour_data, scenario="hill"):
    """Run complete simulation with all features"""
    
    print(f"\n{'='*70}")
    print(f"RUNNING SIMULATION: {scenario.upper()}")
    print(f"{'='*70}")
    
    # 1. ANALYZE TERRAIN
    print("\n[1/5] Building Digital Elevation Model from contours...")
    analyzer = ContourMapAnalyzer(contour_data, scale=1.0, units="meters")
    
    print("\n[2/5] Analyzing terrain characteristics...")
    analysis = analyzer.analyze_terrain()
    print_analysis_report(analysis)
    
    # 2. VISUALIZE TERRAIN
    print("\n[3/5] Creating visualizations...")
    viz = TerrainVisualizer(analyzer)
    
    # 3D terrain
    fig_3d, ax_3d = viz.plot_3d_terrain(show_contours=True)
    plt.savefig(f'terrain_3d_{scenario}.png', dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: terrain_3d_{scenario}.png")
    
    # Slope analysis
    fig_slope = viz.plot_slope_analysis()
    plt.savefig(f'slope_analysis_{scenario}.png', dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: slope_analysis_{scenario}.png")
    
    # 3. WATER FLOW SIMULATION
    print("\n[4/5] Simulating water flow...")
    water_sim = WaterFlowSimulator(analyzer.dem, analyzer.grid_x, analyzer.grid_y)
    
    # Add initial rainfall
    water_sim.add_rainfall(amount=5.0)
    
    # Run simulation steps
    for step in range(50):
        water_sim.simulate_step(dt=0.1)
        if step % 10 == 0:
            print(f"  Step {step}: Max water depth = {water_sim.water_level.max():.2f}m")
    
    # Calculate flow accumulation
    flow_accum = water_sim.calculate_flow_accumulation()
    
    # Plot water results
    fig_water, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    # Final water distribution
    im1 = axes[0].imshow(water_sim.water_level, cmap='Blues', origin='lower',
                        extent=[analyzer.grid_x.min(), analyzer.grid_x.max(),
                               analyzer.grid_y.min(), analyzer.grid_y.max()])
    axes[0].contour(analyzer.grid_x, analyzer.grid_y, analyzer.dem, 
                   levels=15, colors='gray', alpha=0.3, linewidths=0.5)
    axes[0].set_title('Water Accumulation')
    axes[0].set_xlabel('X (m)')
    axes[0].set_ylabel('Y (m)')
    plt.colorbar(im1, ax=axes[0], label='Water Depth (m)')
    
    # Flow accumulation (drainage network)
    im2 = axes[1].imshow(np.log10(flow_accum + 1), cmap='YlGnBu', origin='lower',
                        extent=[analyzer.grid_x.min(), analyzer.grid_x.max(),
                               analyzer.grid_y.min(), analyzer.grid_y.max()])
    axes[1].set_title('Flow Accumulation (Drainage Network)')
    axes[1].set_xlabel('X (m)')
    axes[1].set_ylabel('Y (m)')
    plt.colorbar(im2, ax=axes[1], label='log10(Accumulated Flow)')
    
    plt.tight_layout()
    plt.savefig(f'water_flow_{scenario}.png', dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: water_flow_{scenario}.png")
    
    # 4. ICE/SNOW SIMULATION
    print("\n[5/5] Simulating ice/snow accumulation...")
    ice_sim = IceSimulator(analyzer.dem, analyzer.grid_x, analyzer.grid_y)
    
    # Set temperature gradient (colder at higher elevations)
    ice_sim.set_temperature_gradient(base_temp=5, lapse_rate=-0.0065)
    
    # Add snowfall at cold areas
    for _ in range(10):
        ice_sim.add_snowfall(amount=0.5, temp_threshold=0)
        ice_sim.simulate_melting(dt=0.1)
        ice_sim.simulate_glacier_flow(dt=0.1)
    
    # Plot ice results
    fig_ice, axes = plt.subplots(2, 2, figsize=(14, 12))
    
    # Temperature
    im1 = axes[0, 0].imshow(ice_sim.temperature, cmap='RdBu_r', origin='lower',
                           extent=[analyzer.grid_x.min(), analyzer.grid_x.max(),
                                  analyzer.grid_y.min(), analyzer.grid_y.max()])
    axes[0, 0].contour(analyzer.grid_x, analyzer.grid_y, analyzer.dem,
                      levels=10, colors='gray', alpha=0.3)
    axes[0, 0].set_title('Temperature Distribution')
    plt.colorbar(im1, ax=axes[0, 0], label='Temperature (°C)')
    
    # Ice thickness
    im2 = axes[0, 1].imshow(ice_sim.ice_thickness, cmap='winter', origin='lower',
                           extent=[analyzer.grid_x.min(), analyzer.grid_x.max(),
                                  analyzer.grid_y.min(), analyzer.grid_y.max()])
    axes[0, 1].contour(analyzer.grid_x, analyzer.grid_y, analyzer.dem,
                      levels=10, colors='gray', alpha=0.3)
    axes[0, 1].set_title('Ice/Snow Thickness')
    plt.colorbar(im2, ax=axes[0, 1], label='Thickness (m)')
    
    # Combined 3D view
    ax3d = fig_ice.add_subplot(2, 2, 3, projection='3d')
    X, Y = np.meshgrid(analyzer.grid_x, analyzer.grid_y)
    ax3d.plot_surface(X, Y, analyzer.dem, cmap='terrain', alpha=0.6, linewidth=0)
    
    # Plot ice on top
    ice_mask = ice_sim.ice_thickness > 0.1
    if ice_mask.any():
        Z_ice = np.where(ice_mask, analyzer.dem + ice_sim.ice_thickness, np.nan)
        ax3d.plot_surface(X, Y, Z_ice, cmap='winter', alpha=0.9, linewidth=0)
    
    ax3d.set_xlabel('X (m)')
    ax3d.set_ylabel('Y (m)')
    ax3d.set_zlabel('Elevation (m)')
    ax3d.set_title('3D View with Ice')
    ax3d.view_init(elev=30, azim=45)
    
    # Elevation profile
    mid_row = len(analyzer.grid_y) // 2
    axes[1, 1].plot(analyzer.grid_x, analyzer.dem[mid_row, :], 'k-', label='Terrain', linewidth=2)
    axes[1, 1].plot(analyzer.grid_x, 
                   analyzer.dem[mid_row, :] + ice_sim.ice_thickness[mid_row, :],
                   'b-', label='Surface (with ice)', linewidth=2)
    axes[1, 1].fill_between(analyzer.grid_x, 
                           analyzer.dem[mid_row, :],
                           analyzer.dem[mid_row, :] + ice_sim.ice_thickness[mid_row, :],
                           color='lightblue', alpha=0.5, label='Ice')
    axes[1, 1].set_xlabel('X (m)')
    axes[1, 1].set_ylabel('Elevation (m)')
    axes[1, 1].set_title('Cross-Section Profile')
    axes[1, 1].legend()
    axes[1, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f'ice_simulation_{scenario}.png', dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: ice_simulation_{scenario}.png")
    
    # 5. COMBINED VISUALIZATION
    fig_combined = viz.plot_combined_simulation(water_sim, ice_sim)
    plt.savefig(f'combined_simulation_{scenario}.png', dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: combined_simulation_{scenario}.png")
    
    print(f"\n{'='*70}")
    print(f"SIMULATION COMPLETE: {scenario.upper()}")
    print(f"All visualizations saved to current directory")
    print(f"{'='*70}\n")
    
    return analyzer, water_sim, ice_sim, viz


if __name__ == "__main__":
    print("\n" + "="*70)
    print("CONTOUR MAP TERRAIN SIMULATION SYSTEM")
    print("Water Flow & Ice Accumulation Physics Simulation")
    print("="*70)
    
    # Run simulations for different scenarios
    
    # Scenario 1: Simple Hill
    print("\n\n>>> SCENARIO 1: CONICAL HILL <<<")
    contour_hill = create_sample_hill_contours()
    results_hill = run_full_simulation(contour_hill, scenario="hill")
    
    # Scenario 2: Valley
    print("\n\n>>> SCENARIO 2: VALLEY <<<")
    contour_valley = create_valley_contours()
    results_valley = run_full_simulation(contour_valley, scenario="valley")
    
    # Scenario 3: Mountain Range
    print("\n\n>>> SCENARIO 3: MOUNTAIN RANGE <<<")
    contour_mountains = create_mountain_range_contours()
    results_mountains = run_full_simulation(contour_mountains, scenario="mountains")
    
    print("\n" + "="*70)
    print("ALL SIMULATIONS COMPLETED")
    print("Check output PNG files for visualizations")
    print("="*70)
    
    # Show plots
    plt.show()
