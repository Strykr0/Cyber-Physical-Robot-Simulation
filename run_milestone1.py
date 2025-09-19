# run_milestone1.py - Convenient launcher script
"""
Milestone 1 Launcher
Convenient script to run the simulation with proper setup
"""

def main():
    """Main launcher function"""
    print("=" * 60)
    print("CYBER PHYSICAL ROBOTS SIMULATION")
    print("Milestone 1: Environment Design")
    print("=" * 60)
    print()
    
    try:
        # Import and run simulation
        from main import CPRSimulationMilestone1
        
        print("Initializing simulation components...")
        simulation = CPRSimulationMilestone1()
        
        print("Starting simulation...")
        print("Close the pygame window or press ESC/Q to exit.")
        print()
        
        simulation.run()
        
    except ImportError as e:
        print(f"Import error: {e}")
        print("Make sure all required modules are available.")
        print("Required: pygame")
        
    except Exception as e:
        print(f"Error running simulation: {e}")
        import traceback
        traceback.print_exc()
    
    print("Simulation ended.")

if __name__ == "__main__":
    main()