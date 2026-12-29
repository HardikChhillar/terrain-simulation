"""
Quick script to demonstrate both simulation systems side-by-side
Shows the difference between simple flow simulation and advanced MPM physics
"""

import subprocess
import sys
from pathlib import Path

def main():
    print("="*70)
    print("SIMULATION COMPARISON DEMO")
    print("="*70)
    print("\nThis demo runs both simulation systems:")
    print("1. Original: Contour-based water flow (simple, fast)")
    print("2. Advanced: MPM snow/ice physics (realistic, detailed)")
    print("="*70)
    
    # Check which files exist
    original_exists = Path("run_simulation.py").exists()
    advanced_exists = Path("advanced_snow_simulation.py").exists()
    
    if not original_exists:
        print("\n⚠️  run_simulation.py not found")
        return
    
    if not advanced_exists:
        print("\n⚠️  advanced_snow_simulation.py not found")
        return
    
    print("\n📊 SYSTEM COMPARISON:\n")
    print("╔════════════════════════════╦═══════════════════╦══════════════════════╗")
    print("║ Feature                    ║ Original          ║ Advanced MPM         ║")
    print("╠════════════════════════════╬═══════════════════╬══════════════════════╣")
    print("║ Physics Model              ║ D8 Flow           ║ Elastoplasticity     ║")
    print("║ Particles                  ║ No                ║ Yes (3000+)          ║")
    print("║ Phase Change               ║ Simple            ║ Thermal coupling     ║")
    print("║ Climate System             ║ No                ║ Calendar-driven      ║")
    print("║ Animation                  ║ No                ║ Yes (MP4 video)      ║")
    print("║ Speed                      ║ Fast (~30 sec)    ║ Medium (~5 min)      ║")
    print("║ Best For                   ║ Quick analysis    ║ Realistic physics    ║")
    print("╚════════════════════════════╩═══════════════════╩══════════════════════╝")
    
    print("\n" + "="*70)
    choice = input("\nWhich would you like to run? (1=Original, 2=Advanced, 3=Both, Q=Quit): ").strip()
    print("="*70)
    
    python_exe = sys.executable
    
    if choice == "1":
        print("\n🏃 Running ORIGINAL simulation...")
        print("   Output: PNG files in current directory")
        print("-"*70)
        subprocess.run([python_exe, "run_simulation.py"], env={**subprocess.os.environ, "MPLBACKEND": "Agg"})
        print("-"*70)
        print("✓ Done! Check the PNG files.")
        
    elif choice == "2":
        print("\n🏃 Running ADVANCED MPM simulation...")
        print("   Output: simulation_output/snow_simulation.mp4")
        print("   This takes ~5 minutes...")
        print("-"*70)
        subprocess.run([python_exe, "advanced_snow_simulation.py"], env={**subprocess.os.environ, "MPLBACKEND": "Agg"})
        print("-"*70)
        print("✓ Done! Check simulation_output/ folder.")
        
    elif choice == "3":
        print("\n🏃 Running BOTH simulations...")
        
        print("\n[1/2] Original simulation...")
        print("-"*70)
        subprocess.run([python_exe, "run_simulation.py"], env={**subprocess.os.environ, "MPLBACKEND": "Agg"})
        print("-"*70)
        
        print("\n[2/2] Advanced MPM simulation...")
        print("-"*70)
        subprocess.run([python_exe, "advanced_snow_simulation.py"], env={**subprocess.os.environ, "MPLBACKEND": "Agg"})
        print("-"*70)
        
        print("\n✓ Both complete!")
        print("  Original outputs: *.png in current directory")
        print("  Advanced outputs: simulation_output/snow_simulation.mp4")
        
    else:
        print("\nExiting without running simulations.")
    
    print("\n" + "="*70)
    print("📚 For detailed documentation:")
    print("   - Original system: See README.md")
    print("   - Advanced MPM: See MPM_GUIDE.md")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
