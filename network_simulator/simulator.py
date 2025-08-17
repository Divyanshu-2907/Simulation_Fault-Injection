"""
Main network simulator class
"""

import threading
import time
from typing import Dict, List, Optional, Any
from .topology.topology import Topology
from .devices import Router, Switch, Endpoint
from .faults.fault_injector import FaultInjector
from .utils.config import SimulationConfig, TopologyConfig, DeviceConfig
from .utils.logger import Logger

class NetworkSimulator:
    """Main network simulation orchestrator"""
    
    def __init__(self, config: SimulationConfig = None):
        if config is None:
            from .utils.config import DEFAULT_SIMULATION_CONFIG
            config = DEFAULT_SIMULATION_CONFIG
        
        self.config = config
        self.logger = Logger("NetworkSimulator")
        
        # Core components
        self.topology: Optional[Topology] = None
        self.devices: Dict[str, Any] = {}
        self.fault_injector: Optional[FaultInjector] = None
        
        # Simulation state
        self.is_running = False
        self.is_paused = False
        self.simulation_start_time = None
        self.simulation_time = 0.0
        
        # Simulation thread
        self.simulation_thread = None
        
        # Statistics
        self.simulation_stats = {
            'total_devices': 0,
            'active_devices': 0,
            'total_packets': 0,
            'total_faults': 0,
            'uptime': 0.0
        }
        
        self.logger.info("Network Simulator initialized")
    
    def load_topology(self, topology_config: TopologyConfig) -> bool:
        """Load network topology"""
        try:
            self.topology = Topology(topology_config)
            self.logger.info(f"Topology '{topology_config.topology_name}' loaded successfully")
            
            # Create devices based on topology
            self._create_devices()
            
            # Initialize fault injector
            self.fault_injector = FaultInjector(self.topology)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to load topology: {str(e)}")
            return False
    
    def load_topology_from_file(self, filename: str) -> bool:
        """Load topology from JSON file"""
        try:
            if self.topology is None:
                self.topology = Topology()
            
            success = self.topology.load_topology_from_file(filename)
            if success:
                # Recreate devices
                self._create_devices()
                
                # Reinitialize fault injector
                if self.fault_injector:
                    self.fault_injector.stop_monitoring()
                self.fault_injector = FaultInjector(self.topology)
                
                return True
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to load topology from file: {str(e)}")
            return False
    
    def _create_devices(self):
        """Create device instances based on topology"""
        if not self.topology:
            return
        
        # Clear existing devices
        self.devices.clear()
        
        # Create devices based on topology configuration
        for device_config in self.topology.topology_config.devices:
            try:
                if device_config.device_type.lower() == "router":
                    device = Router(device_config)
                elif device_config.device_type.lower() == "switch":
                    device = Switch(device_config)
                elif device_config.device_type.lower() == "endpoint":
                    device = Endpoint(device_config)
                else:
                    self.logger.warning(f"Unknown device type: {device_config.device_type}")
                    continue
                
                self.devices[device_config.device_id] = device
                self.logger.info(f"Device {device_config.device_id} ({device_config.device_type}) created")
                
            except Exception as e:
                self.logger.error(f"Failed to create device {device_config.device_id}: {str(e)}")
        
        self.simulation_stats['total_devices'] = len(self.devices)
        self.logger.info(f"Created {len(self.devices)} devices")
    
    def start_simulation(self):
        """Start the network simulation"""
        if self.is_running:
            self.logger.warning("Simulation is already running")
            return
        
        if not self.topology:
            self.logger.error("No topology loaded. Please load a topology first.")
            return
        
        if not self.devices:
            self.logger.error("No devices created. Please load a topology first.")
            return
        
        try:
            # Start simulation
            self.is_running = True
            self.is_paused = False
            self.simulation_start_time = time.time()
            
            # Start all devices
            for device_id, device in self.devices.items():
                device.start()
                device.boot()
            
            # Start simulation thread
            self.simulation_thread = threading.Thread(target=self._simulation_loop, daemon=True)
            self.simulation_thread.start()
            
            self.logger.info("Network simulation started")
            
        except Exception as e:
            self.logger.error(f"Failed to start simulation: {str(e)}")
            self.is_running = False
    
    def stop_simulation(self):
        """Stop the network simulation"""
        if not self.is_running:
            self.logger.warning("Simulation is not running")
            return
        
        try:
            # Stop simulation
            self.is_running = False
            self.is_paused = False
            
            # Stop all devices
            for device_id, device in self.devices.items():
                device.stop()
            
            # Stop fault injector
            if self.fault_injector:
                self.fault_injector.stop_monitoring()
            
            # Wait for simulation thread to finish
            if self.simulation_thread and self.simulation_thread.is_alive():
                self.simulation_thread.join(timeout=10.0)
            
            self.logger.info("Network simulation stopped")
            
        except Exception as e:
            self.logger.error(f"Failed to stop simulation: {str(e)}")
    
    def pause_simulation(self):
        """Pause the simulation"""
        if not self.is_running:
            self.logger.warning("Simulation is not running")
            return
        
        if self.is_paused:
            self.logger.warning("Simulation is already paused")
            return
        
        self.is_paused = True
        self.logger.info("Simulation paused")
    
    def resume_simulation(self):
        """Resume the simulation"""
        if not self.is_running:
            self.logger.warning("Simulation is not running")
            return
        
        if not self.is_paused:
            self.logger.warning("Simulation is not paused")
            return
        
        self.is_paused = False
        self.logger.info("Simulation resumed")
    
    def _simulation_loop(self):
        """Main simulation loop"""
        self.logger.info("Simulation loop started")
        
        while self.is_running:
            try:
                if not self.is_paused:
                    # Update simulation time
                    if self.simulation_start_time:
                        self.simulation_time = time.time() - self.simulation_start_time
                    
                    # Update statistics
                    self._update_simulation_statistics()
                    
                    # Process device communication
                    self._process_device_communication()
                    
                    # Small delay to prevent busy waiting
                    time.sleep(0.1)
                else:
                    # Simulation is paused, just wait
                    time.sleep(1.0)
                    
            except Exception as e:
                self.logger.error(f"Error in simulation loop: {str(e)}")
                time.sleep(1.0)
        
        self.logger.info("Simulation loop stopped")
    
    def _update_simulation_statistics(self):
        """Update simulation statistics"""
        # Count active devices
        active_devices = sum(1 for device in self.devices.values() if device.is_running)
        self.simulation_stats['active_devices'] = active_devices
        
        # Count total packets
        total_packets = sum(device.stats['packets_sent'] + device.stats['packets_received'] 
                           for device in self.devices.values())
        self.simulation_stats['total_packets'] = total_packets
        
        # Count total faults
        if self.fault_injector:
            fault_stats = self.fault_injector.get_fault_statistics()
            self.simulation_stats['total_faults'] = fault_stats['total_faults_injected']
        
        # Update uptime
        if self.simulation_start_time:
            self.simulation_stats['uptime'] = time.time() - self.simulation_start_time
    
    def _process_device_communication(self):
        """Process communication between devices"""
        # This is a simplified implementation
        # In a real simulation, you'd have a more sophisticated packet routing system
        
        # For now, we'll just let devices process their own packets
        # The actual communication happens through the device queues
        pass
    
    def get_device(self, device_id: str):
        """Get a specific device by ID"""
        return self.devices.get(device_id)
    
    def get_all_devices(self) -> Dict[str, Any]:
        """Get all devices"""
        return self.devices.copy()
    
    def get_device_statistics(self, device_id: str) -> Optional[Dict[str, Any]]:
        """Get statistics for a specific device"""
        device = self.devices.get(device_id)
        if device:
            return device.get_comprehensive_statistics()
        return None
    
    def get_all_device_statistics(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all devices"""
        stats = {}
        for device_id, device in self.devices.items():
            stats[device_id] = device.get_comprehensive_statistics()
        return stats
    
    def get_topology_summary(self) -> Dict[str, Any]:
        """Get topology summary"""
        if self.topology:
            return self.topology.get_topology_summary()
        return {}
    
    def get_fault_statistics(self) -> Dict[str, Any]:
        """Get fault injection statistics"""
        if self.fault_injector:
            return self.fault_injector.get_fault_statistics()
        return {}
    
    def get_simulation_statistics(self) -> Dict[str, Any]:
        """Get overall simulation statistics"""
        stats = self.simulation_stats.copy()
        stats['is_running'] = self.is_running
        stats['is_paused'] = self.is_paused
        stats['simulation_time'] = self.simulation_time
        return stats
    
    def inject_fault(self, fault_type: str, source: str, target: str, **kwargs) -> Optional[str]:
        """Inject a fault into the network"""
        if not self.fault_injector:
            self.logger.error("Fault injector not initialized")
            return None
        
        try:
            if fault_type == "LINK_DOWN":
                return self.fault_injector.inject_link_fault(source, target, **kwargs)
            elif fault_type == "LINK_UP":
                return self.fault_injector.inject_link_recovery(source, target, **kwargs)
            elif fault_type == "MTU_MISMATCH":
                return self.fault_injector.inject_mtu_mismatch(source, target, **kwargs)
            elif fault_type == "PACKET_LOSS":
                return self.fault_injector.inject_packet_loss(source, target, **kwargs)
            elif fault_type == "PACKET_DELAY":
                return self.fault_injector.inject_packet_delay(source, target, **kwargs)
            elif fault_type == "BANDWIDTH_LIMIT":
                return self.fault_injector.inject_bandwidth_limit(source, target, **kwargs)
            elif fault_type.startswith("DEVICE"):
                return self.fault_injector.inject_device_fault(source, fault_type, **kwargs)
            elif fault_type.startswith("INTERFACE"):
                return self.fault_injector.inject_device_fault(source, fault_type, **kwargs)
            else:
                self.logger.error(f"Unknown fault type: {fault_type}")
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to inject fault: {str(e)}")
            return None
    
    def remove_fault(self, fault_id: str) -> bool:
        """Remove a fault from the network"""
        if not self.fault_injector:
            self.logger.error("Fault injector not initialized")
            return False
        
        return self.fault_injector.remove_fault(fault_id)
    
    def get_active_faults(self) -> Dict[str, Any]:
        """Get all active faults"""
        if not self.fault_injector:
            return {}
        
        return self.fault_injector.get_active_faults()
    
    def clear_all_faults(self):
        """Clear all active faults"""
        if not self.fault_injector:
            self.logger.error("Fault injector not initialized")
            return
        
        self.fault_injector.clear_all_faults()
    
    def enable_automatic_faults(self, enabled: bool = True, probability: float = 0.01):
        """Enable or disable automatic fault injection"""
        if not self.fault_injector:
            self.logger.error("Fault injector not initialized")
            return
        
        self.fault_injector.enable_automatic_faults(enabled, probability)
    
    def visualize_topology(self, filename: Optional[str] = None):
        """Visualize the network topology"""
        if not self.topology:
            self.logger.error("No topology loaded")
            return
        
        self.topology.visualize_topology(filename)
    
    def save_topology(self, filename: str) -> bool:
        """Save current topology to file"""
        if not self.topology:
            self.logger.error("No topology loaded")
            return False
        
        return self.topology.save_topology_to_file(filename)
    
    def get_simulation_status(self) -> str:
        """Get formatted simulation status"""
        status = "Network Simulation Status\n"
        status += "=" * 40 + "\n"
        status += f"Status: {'Running' if self.is_running else 'Stopped'}\n"
        status += f"Paused: {'Yes' if self.is_paused else 'No'}\n"
        status += f"Uptime: {self.simulation_stats['uptime']:.1f} seconds\n"
        status += f"Total Devices: {self.simulation_stats['total_devices']}\n"
        status += f"Active Devices: {self.simulation_stats['active_devices']}\n"
        status += f"Total Packets: {self.simulation_stats['total_packets']}\n"
        status += f"Total Faults: {self.simulation_stats['total_faults']}\n"
        
        if self.topology:
            topo_summary = self.topology.get_topology_summary()
            status += f"Topology: {topo_summary.get('topology_name', 'Unknown')}\n"
            status += f"Total Links: {topo_summary.get('total_links', 0)}\n"
            status += f"Connected Components: {topo_summary.get('connected_components', 0)}\n"
        
        return status
    
    def show_device_status(self) -> str:
        """Get formatted device status"""
        if not self.devices:
            return "No devices available"
        
        status = "Device Status\n"
        status += "=" * 50 + "\n"
        status += "ID      Type      Status    Running    Booted    Neighbors    Packets Sent    Packets Received\n"
        status += "-" * 100 + "\n"
        
        for device_id, device in self.devices.items():
            device_stats = device.get_statistics()
            status += f"{device_id:<8} {device.device_type:<9} "
            status += f"{'UP' if device.is_running else 'DOWN':<9} "
            status += f"{'Yes' if device.is_running else 'No':<9} "
            status += f"{'Yes' if device.is_booted else 'No':<9} "
            status += f"{len(device.neighbors):<12} "
            status += f"{device_stats['packets_sent']:<15} "
            status += f"{device_stats['packets_received']:<17}\n"
        
        return status
    
    def show_fault_status(self) -> str:
        """Get formatted fault status"""
        if not self.fault_injector:
            return "Fault injector not initialized"
        
        return self.fault_injector.show_active_faults()
    
    def show_fault_history(self, limit: int = 10) -> str:
        """Get formatted fault history"""
        if not self.fault_injector:
            return "Fault injector not initialized"
        
        return self.fault_injector.show_fault_history(limit)
