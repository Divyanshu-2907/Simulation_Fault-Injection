#!/usr/bin/env python3
"""
Network Simulation & Fault Injection Tool
Main CLI interface
"""

import os
import sys
import time
import json
from typing import Optional

# Add the network_simulator package to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'network_simulator'))

from network_simulator import NetworkSimulator
from network_simulator.utils.config import DEFAULT_TOPOLOGY_CONFIG, SimulationConfig
from network_simulator.utils.logger import Logger

class NetworkSimulatorCLI:
    """Command-line interface for network simulation"""
    
    def __init__(self):
        self.simulator = NetworkSimulator()
        self.logger = Logger("CLI")
        self.current_topology_file = None
        
        # CLI state
        self.is_running = False
        self.show_help = True
        
    def run(self):
        """Main CLI loop"""
        self.logger.info("Network Simulation & Fault Injection Tool")
        self.logger.info("Type 'help' for available commands")
        
        while True:
            try:
                if self.show_help:
                    self._show_main_menu()
                    self.show_help = False
                
                command = input("\n> ").strip().lower()
                
                if command == 'quit' or command == 'exit':
                    self._handle_quit()
                    break
                elif command == 'help':
                    self._show_main_menu()
                elif command == '1':
                    self._handle_load_topology()
                elif command == '2':
                    self._handle_start_simulation()
                elif command == '3':
                    self._handle_stop_simulation()
                elif command == '4':
                    self._handle_pause_resume()
                elif command == '5':
                    self._handle_inject_fault()
                elif command == '6':
                    self._handle_remove_fault()
                elif command == '7':
                    self._handle_show_status()
                elif command == '8':
                    self._handle_show_devices()
                elif command == '9':
                    self._handle_show_faults()
                elif command == '10':
                    self._handle_visualize_topology()
                elif command == '11':
                    self._handle_save_topology()
                elif command == '12':
                    self._handle_automatic_faults()
                elif command == '13':
                    self._handle_clear_faults()
                elif command == '14':
                    self._handle_device_commands()
                elif command == '15':
                    self._handle_show_logs()
                else:
                    print("Unknown command. Type 'help' for available commands.")
                    
            except KeyboardInterrupt:
                print("\nUse 'quit' to exit the program.")
            except Exception as e:
                self.logger.error(f"Error: {str(e)}")
    
    def _show_main_menu(self):
        """Display the main menu"""
        print("\n" + "="*60)
        print("           NETWORK SIMULATION & FAULT INJECTION TOOL")
        print("="*60)
        print("1.  Load Topology")
        print("2.  Start Simulation")
        print("3.  Stop Simulation")
        print("4.  Pause/Resume Simulation")
        print("5.  Inject Fault")
        print("6.  Remove Fault")
        print("7.  Show Status")
        print("8.  Show Device Status")
        print("9.  Show Fault Status")
        print("10. Visualize Topology")
        print("11. Save Topology")
        print("12. Configure Automatic Faults")
        print("13. Clear All Faults")
        print("14. Device Commands")
        print("15. Show Logs")
        print("help - Show this menu")
        print("quit/exit - Exit program")
        print("="*60)
    
    def _handle_load_topology(self):
        """Handle topology loading"""
        print("\n--- Load Topology ---")
        
        # Check if topology is already loaded
        if self.simulator.topology:
            print("A topology is already loaded. Do you want to replace it? (y/n): ", end="")
            response = input().strip().lower()
            if response != 'y':
                return
        
        print("Choose topology source:")
        print("1. Use default topology")
        print("2. Load from JSON file")
        print("3. Create custom topology")
        
        choice = input("Enter choice (1-3): ").strip()
        
        if choice == '1':
            # Use default topology
            success = self.simulator.load_topology(DEFAULT_TOPOLOGY_CONFIG)
            if success:
                self.current_topology_file = "default"
                print("Default topology loaded successfully!")
            else:
                print("Failed to load default topology.")
                
        elif choice == '2':
            # Load from file
            filename = input("Enter topology file path: ").strip()
            if os.path.exists(filename):
                success = self.simulator.load_topology_from_file(filename)
                if success:
                    self.current_topology_file = filename
                    print(f"Topology loaded from {filename} successfully!")
                else:
                    print(f"Failed to load topology from {filename}")
            else:
                print(f"File {filename} not found.")
                
        elif choice == '3':
            # Create custom topology (simplified)
            print("Custom topology creation not implemented yet.")
            print("Please use option 1 or 2.")
        else:
            print("Invalid choice.")
    
    def _handle_start_simulation(self):
        """Handle simulation start"""
        print("\n--- Start Simulation ---")
        
        if not self.simulator.topology:
            print("No topology loaded. Please load a topology first.")
            return
        
        if self.simulator.is_running:
            print("Simulation is already running.")
            return
        
        print("Starting network simulation...")
        self.simulator.start_simulation()
        
        # Wait a moment for devices to boot
        print("Waiting for devices to boot...")
        time.sleep(2)
        
        if self.simulator.is_running:
            print("Simulation started successfully!")
            self.is_running = True
        else:
            print("Failed to start simulation.")
    
    def _handle_stop_simulation(self):
        """Handle simulation stop"""
        print("\n--- Stop Simulation ---")
        
        if not self.simulator.is_running:
            print("Simulation is not running.")
            return
        
        print("Stopping network simulation...")
        self.simulator.stop_simulation()
        
        if not self.simulator.is_running:
            print("Simulation stopped successfully!")
            self.is_running = False
        else:
            print("Failed to stop simulation.")
    
    def _handle_pause_resume(self):
        """Handle simulation pause/resume"""
        print("\n--- Pause/Resume Simulation ---")
        
        if not self.simulator.is_running:
            print("Simulation is not running.")
            return
        
        if self.simulator.is_paused:
            print("Resuming simulation...")
            self.simulator.resume_simulation()
            print("Simulation resumed.")
        else:
            print("Pausing simulation...")
            self.simulator.pause_simulation()
            print("Simulation paused.")
    
    def _handle_inject_fault(self):
        """Handle fault injection"""
        print("\n--- Inject Fault ---")
        
        if not self.simulator.fault_injector:
            print("Fault injector not initialized. Please start simulation first.")
            return
        
        print("Available fault types:")
        print("1. LINK_DOWN - Bring link down")
        print("2. LINK_UP - Bring link up")
        print("3. MTU_MISMATCH - MTU mismatch")
        print("4. PACKET_LOSS - Packet loss")
        print("5. PACKET_DELAY - Packet delay")
        print("6. BANDWIDTH_LIMIT - Bandwidth limitation")
        print("7. DEVICE_DOWN - Bring device down")
        print("8. INTERFACE_DOWN - Bring interface down")
        
        fault_type = input("Enter fault type (1-8): ").strip()
        
        fault_map = {
            '1': 'LINK_DOWN',
            '2': 'LINK_UP',
            '3': 'MTU_MISMATCH',
            '4': 'PACKET_LOSS',
            '5': 'PACKET_DELAY',
            '6': 'BANDWIDTH_LIMIT',
            '7': 'DEVICE_DOWN',
            '8': 'INTERFACE_DOWN'
        }
        
        if fault_type not in fault_map:
            print("Invalid fault type.")
            return
        
        fault_name = fault_map[fault_type]
        
        # Get source and target
        if fault_name in ['LINK_DOWN', 'LINK_UP', 'MTU_MISMATCH', 'PACKET_LOSS', 'PACKET_DELAY', 'BANDWIDTH_LIMIT']:
            source = input("Enter source device ID: ").strip()
            target = input("Enter target device ID: ").strip()
        else:
            device_id = input("Enter device ID: ").strip()
            source = device_id
            target = device_id
        
        # Get additional parameters
        duration = None
        if fault_name in ['LINK_DOWN', 'PACKET_LOSS', 'PACKET_DELAY', 'BANDWIDTH_LIMIT']:
            duration_input = input("Enter duration in seconds (or press Enter for permanent): ").strip()
            if duration_input:
                try:
                    duration = float(duration_input)
                except ValueError:
                    print("Invalid duration. Using permanent fault.")
        
        # Inject fault
        try:
            if fault_name == 'MTU_MISMATCH':
                actual_mtu = int(input("Enter actual MTU: "))
                expected_mtu = int(input("Enter expected MTU: "))
                packet_size = int(input("Enter packet size: "))
                
                fault_id = self.simulator.inject_fault(
                    fault_name, source, target,
                    actual_mtu=actual_mtu,
                    expected_mtu=expected_mtu,
                    packet_size=packet_size
                )
            elif fault_name == 'PACKET_LOSS':
                loss_rate = float(input("Enter packet loss rate (0.0-1.0): "))
                fault_id = self.simulator.inject_fault(
                    fault_name, source, target,
                    loss_rate=loss_rate,
                    duration=duration
                )
            elif fault_name == 'PACKET_DELAY':
                delay_ms = float(input("Enter delay in milliseconds: "))
                fault_id = self.simulator.inject_fault(
                    fault_name, source, target,
                    delay_ms=delay_ms,
                    duration=duration
                )
            elif fault_name == 'BANDWIDTH_LIMIT':
                bandwidth = int(input("Enter bandwidth limit in Mbps: "))
                fault_id = self.simulator.inject_fault(
                    fault_name, source, target,
                    bandwidth_mbps=bandwidth,
                    duration=duration
                )
            else:
                fault_id = self.simulator.inject_fault(
                    fault_name, source, target,
                    duration=duration
                )
            
            if fault_id:
                print(f"Fault injected successfully! Fault ID: {fault_id}")
            else:
                print("Failed to inject fault.")
                
        except Exception as e:
            print(f"Error injecting fault: {str(e)}")
    
    def _handle_remove_fault(self):
        """Handle fault removal"""
        print("\n--- Remove Fault ---")
        
        if not self.simulator.fault_injector:
            print("Fault injector not initialized.")
            return
        
        active_faults = self.simulator.get_active_faults()
        if not active_faults:
            print("No active faults to remove.")
            return
        
        print("Active faults:")
        for fault_id, fault in active_faults.items():
            print(f"  {fault_id}: {fault.description}")
        
        fault_id = input("Enter fault ID to remove: ").strip()
        
        if fault_id in active_faults:
            success = self.simulator.remove_fault(fault_id)
            if success:
                print(f"Fault {fault_id} removed successfully!")
            else:
                print(f"Failed to remove fault {fault_id}")
        else:
            print(f"Fault ID {fault_id} not found.")
    
    def _handle_show_status(self):
        """Handle status display"""
        print("\n--- Simulation Status ---")
        print(self.simulator.get_simulation_status())
    
    def _handle_show_devices(self):
        """Handle device status display"""
        print("\n--- Device Status ---")
        print(self.simulator.show_device_status())
    
    def _handle_show_faults(self):
        """Handle fault status display"""
        print("\n--- Fault Status ---")
        print(self.simulator.show_fault_status())
        
        print("\n--- Fault History ---")
        print(self.simulator.show_fault_history(5))
    
    def _handle_visualize_topology(self):
        """Handle topology visualization"""
        print("\n--- Visualize Topology ---")
        
        if not self.simulator.topology:
            print("No topology loaded.")
            return
        
        print("Opening topology visualization...")
        try:
            self.simulator.visualize_topology()
            print("Topology visualization displayed.")
        except Exception as e:
            print(f"Failed to display visualization: {str(e)}")
    
    def _handle_save_topology(self):
        """Handle topology saving"""
        print("\n--- Save Topology ---")
        
        if not self.simulator.topology:
            print("No topology loaded.")
            return
        
        filename = input("Enter filename to save topology: ").strip()
        if not filename.endswith('.json'):
            filename += '.json'
        
        success = self.simulator.save_topology(filename)
        if success:
            print(f"Topology saved to {filename} successfully!")
        else:
            print(f"Failed to save topology to {filename}")
    
    def _handle_automatic_faults(self):
        """Handle automatic fault configuration"""
        print("\n--- Configure Automatic Faults ---")
        
        if not self.simulator.fault_injector:
            print("Fault injector not initialized.")
            return
        
        print("Current automatic fault settings:")
        fault_stats = self.simulator.get_fault_statistics()
        print(f"  Enabled: {fault_stats.get('automatic_faults_enabled', False)}")
        print(f"  Probability: {fault_stats.get('automatic_fault_probability', 0.01)*100:.1f}%")
        
        print("\nOptions:")
        print("1. Enable automatic faults")
        print("2. Disable automatic faults")
        print("3. Set fault probability")
        
        choice = input("Enter choice (1-3): ").strip()
        
        if choice == '1':
            probability = float(input("Enter fault probability (0.0-1.0): "))
            self.simulator.enable_automatic_faults(True, probability)
            print("Automatic faults enabled.")
        elif choice == '2':
            self.simulator.enable_automatic_faults(False)
            print("Automatic faults disabled.")
        elif choice == '3':
            probability = float(input("Enter fault probability (0.0-1.0): "))
            self.simulator.enable_automatic_faults(True, probability)
            print("Fault probability updated.")
        else:
            print("Invalid choice.")
    
    def _handle_clear_faults(self):
        """Handle clearing all faults"""
        print("\n--- Clear All Faults ---")
        
        if not self.simulator.fault_injector:
            print("Fault injector not initialized.")
            return
        
        active_faults = self.simulator.get_active_faults()
        if not active_faults:
            print("No active faults to clear.")
            return
        
        print(f"Found {len(active_faults)} active faults.")
        response = input("Are you sure you want to clear all faults? (y/n): ").strip().lower()
        
        if response == 'y':
            self.simulator.clear_all_faults()
            print("All faults cleared successfully!")
        else:
            print("Operation cancelled.")
    
    def _handle_device_commands(self):
        """Handle device-specific commands"""
        print("\n--- Device Commands ---")
        
        if not self.simulator.devices:
            print("No devices available.")
            return
        
        print("Available devices:")
        for device_id, device in self.simulator.devices.items():
            print(f"  {device_id} ({device.device_type})")
        
        device_id = input("Enter device ID: ").strip()
        device = self.simulator.get_device(device_id)
        
        if not device:
            print(f"Device {device_id} not found.")
            return
        
        print(f"\nDevice: {device_id} ({device.device_type})")
        print("Available commands:")
        
        if device.device_type == "router":
            print("1. Show OSPF neighbors")
            print("2. Show routing table")
            print("3. Show ARP cache")
        elif device.device_type == "switch":
            print("1. Show MAC address table")
            print("2. Show interfaces")
            print("3. Clear MAC table")
        elif device.device_type == "endpoint":
            print("1. Show services")
            print("2. Show ping history")
            print("3. Send ping")
        
        print("4. Show statistics")
        print("5. Show neighbors")
        
        choice = input("Enter choice: ").strip()
        
        try:
            if choice == '1':
                if device.device_type == "router":
                    neighbors = device.get_ospf_neighbors()
                    print("OSPF Neighbors:", json.dumps(neighbors, indent=2))
                elif device.device_type == "switch":
                    print(device.show_mac_address_table())
                elif device.device_type == "endpoint":
                    print(device.show_services())
            elif choice == '2':
                if device.device_type == "router":
                    routing_table = device.get_routing_table()
                    print("Routing Table:", json.dumps(routing_table, indent=2))
                elif device.device_type == "switch":
                    print(device.show_interfaces())
                elif device.device_type == "endpoint":
                    print(device.show_ping_history())
            elif choice == '3':
                if device.device_type == "router":
                    arp_cache = device.get_arp_cache()
                    print("ARP Cache:", json.dumps(arp_cache, indent=2))
                elif device.device_type == "switch":
                    device.clear_mac_address_table()
                    print("MAC address table cleared.")
                elif device.device_type == "endpoint":
                    destination = input("Enter destination: ").strip()
                    count = int(input("Enter ping count: ").strip())
                    device.send_ping(destination, count)
                    print(f"Ping sent to {destination}")
            elif choice == '4':
                stats = device.get_comprehensive_statistics()
                print("Device Statistics:", json.dumps(stats, indent=2))
            elif choice == '5':
                neighbors = device.get_neighbors()
                print("Neighbors:", json.dumps(neighbors, indent=2))
            else:
                print("Invalid choice.")
        except Exception as e:
            print(f"Error executing command: {str(e)}")
    
    def _handle_show_logs(self):
        """Handle log display"""
        print("\n--- Show Logs ---")
        
        if not os.path.exists("logs"):
            print("No logs directory found.")
            return
        
        log_files = [f for f in os.listdir("logs") if f.endswith('.log')]
        if not log_files:
            print("No log files found.")
            return
        
        print("Available log files:")
        for i, log_file in enumerate(log_files, 1):
            print(f"  {i}. {log_file}")
        
        choice = input("Enter log file number (or 'all' for all): ").strip()
        
        try:
            if choice.lower() == 'all':
                for log_file in log_files:
                    self._display_log_file(log_file)
            else:
                log_index = int(choice) - 1
                if 0 <= log_index < len(log_files):
                    self._display_log_file(log_files[log_index])
                else:
                    print("Invalid log file number.")
        except ValueError:
            print("Invalid input.")
    
    def _display_log_file(self, log_file: str):
        """Display contents of a log file"""
        print(f"\n--- {log_file} ---")
        try:
            with open(os.path.join("logs", log_file), 'r') as f:
                lines = f.readlines()
                # Show last 20 lines
                for line in lines[-20:]:
                    print(line.rstrip())
        except Exception as e:
            print(f"Error reading log file: {str(e)}")
    
    def _handle_quit(self):
        """Handle program exit"""
        print("\n--- Exiting Program ---")
        
        if self.simulator.is_running:
            print("Stopping simulation...")
            self.simulator.stop_simulation()
        
        print("Goodbye!")

def main():
    """Main entry point"""
    try:
        cli = NetworkSimulatorCLI()
        cli.run()
    except KeyboardInterrupt:
        print("\nProgram interrupted. Exiting...")
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
