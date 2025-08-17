"""
Main topology class for network simulation
"""

from typing import Dict, List, Optional, Tuple
from .graph_manager import GraphManager
from ..utils.config import TopologyConfig, DeviceConfig
from ..utils.logger import Logger
import json
import os

class Topology:
    """Main topology management class"""
    
    def __init__(self, topology_config: TopologyConfig = None):
        if topology_config is None:
            from ..utils.config import DEFAULT_TOPOLOGY_CONFIG
            topology_config = DEFAULT_TOPOLOGY_CONFIG
        
        self.topology_config = topology_config
        self.graph_manager = GraphManager(topology_config)
        self.logger = Logger("TopologyManager")
        
        self.logger.info(f"Topology '{self.topology_config.topology_name}' initialized")
        self.logger.info(f"Total devices: {self.graph_manager.graph.number_of_nodes()}")
        self.logger.info(f"Total links: {self.graph_manager.graph.number_of_edges()}")
    
    def get_device_info(self, device_id: str) -> Optional[Dict]:
        """Get information about a specific device"""
        return self.graph_manager.get_device_info(device_id)
    
    def get_device_neighbors(self, device_id: str) -> List[str]:
        """Get list of neighboring devices"""
        return self.graph_manager.get_device_neighbors(device_id)
    
    def get_link_info(self, source: str, target: str) -> Optional[Dict]:
        """Get information about a specific link"""
        return self.graph_manager.get_link_info(source, target)
    
    def get_all_paths(self, source: str, target: str) -> List[List[str]]:
        """Get all possible paths between two devices"""
        return self.graph_manager.get_all_paths(source, target)
    
    def get_shortest_path(self, source: str, target: str) -> Optional[List[str]]:
        """Get shortest path between two devices"""
        return self.graph_manager.get_shortest_path(source, target)
    
    def is_device_reachable(self, source: str, target: str) -> bool:
        """Check if target device is reachable from source"""
        return self.graph_manager.is_device_reachable(source, target)
    
    def get_topology_summary(self) -> Dict:
        """Get a summary of the current topology"""
        return self.graph_manager.get_topology_summary()
    
    def get_device_statistics(self) -> Dict[str, Dict]:
        """Get statistics for all devices"""
        return self.graph_manager.get_device_statistics()
    
    def get_link_statistics(self) -> Dict[str, Dict]:
        """Get statistics for all links"""
        return self.graph_manager.get_link_statistics()
    
    def update_link_status(self, source: str, target: str, status: str):
        """Update the status of a link (UP/DOWN)"""
        old_status = self.graph_manager.get_link_info(source, target)['status']
        self.graph_manager.update_link_status(source, target, status)
        
        if old_status != status:
            self.logger.link_status(f"{source}-{target}", status)
            
            # Check connectivity impact
            if status == "DOWN":
                self._analyze_link_failure_impact(source, target)
    
    def _analyze_link_failure_impact(self, source: str, target: str):
        """Analyze the impact of a link failure"""
        # Get connected components after failure
        components = self.graph_manager.get_connected_components()
        
        if len(components) > 1:
            self.logger.warning(f"Link failure {source}-{target} has split the network into {len(components)} components")
            
            # Find which devices are isolated
            for i, component in enumerate(components):
                if source in component:
                    self.logger.info(f"Component {i+1}: {', '.join(component)}")
                else:
                    self.logger.info(f"Component {i+1}: {', '.join(component)}")
        else:
            self.logger.info(f"Link failure {source}-{target} did not split the network")
    
    def get_affected_devices(self, link_source: str, link_target: str) -> List[str]:
        """Get list of devices affected by a link failure"""
        # Temporarily mark the link as down
        original_status = self.graph_manager.get_link_info(link_source, link_target)['status']
        self.graph_manager.update_link_status(link_source, link_target, "DOWN")
        
        # Get connected components
        components = self.graph_manager.get_connected_components()
        
        # Restore original status
        self.graph_manager.update_link_status(link_source, link_target, original_status)
        
        # Find the component that would be isolated
        affected = []
        for component in components:
            if link_source in component and link_target in component:
                # Both devices in same component, no isolation
                continue
            elif link_source in component:
                affected.extend(component)
            elif link_target in component:
                affected.extend(component)
        
        return list(set(affected))
    
    def find_alternate_paths(self, source: str, target: str, failed_link: Tuple[str, str]) -> List[List[str]]:
        """Find alternate paths avoiding a failed link"""
        # Temporarily remove the failed link
        failed_source, failed_target = failed_link
        original_status = self.graph_manager.get_link_info(failed_source, failed_target)['status']
        self.graph_manager.update_link_status(failed_source, failed_target, "DOWN")
        
        # Find paths
        paths = self.graph_manager.get_all_paths(source, target)
        
        # Restore original status
        self.graph_manager.update_link_status(failed_source, failed_target, original_status)
        
        return paths
    
    def load_topology_from_file(self, filename: str) -> bool:
        """Load topology configuration from JSON file"""
        try:
            if os.path.exists(filename):
                with open(filename, 'r') as f:
                    data = json.load(f)
                
                # Create new topology config
                devices = [DeviceConfig(**device_data) for device_data in data.get('devices', [])]
                links = data.get('links', [])
                link_bandwidths = data.get('link_bandwidths', {})
                link_delays = data.get('link_delays', {})
                
                new_config = TopologyConfig(
                    topology_name=data.get('topology_name', 'Loaded Topology'),
                    devices=devices,
                    links=links,
                    link_bandwidths=link_bandwidths,
                    link_delays=link_delays
                )
                
                # Update topology
                self.topology_config = new_config
                self.graph_manager = GraphManager(new_config)
                
                self.logger.info(f"Topology loaded from {filename}")
                return True
            else:
                self.logger.error(f"Topology file {filename} not found")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to load topology from {filename}: {str(e)}")
            return False
    
    def save_topology_to_file(self, filename: str) -> bool:
        """Save current topology configuration to JSON file"""
        try:
            self.graph_manager.export_topology_json(filename)
            self.logger.info(f"Topology saved to {filename}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to save topology to {filename}: {str(e)}")
            return False
    
    def visualize_topology(self, filename: Optional[str] = None, show_labels: bool = True):
        """Visualize the network topology"""
        try:
            self.graph_manager.visualize_topology(filename, show_labels)
            self.logger.info("Topology visualization displayed")
        except Exception as e:
            self.logger.error(f"Failed to visualize topology: {str(e)}")
    
    def add_device(self, device_config: DeviceConfig) -> bool:
        """Add a new device to the topology"""
        try:
            # Add to config
            self.topology_config.devices.append(device_config)
            
            # Add to graph
            self.graph_manager.graph.add_node(
                device_config.device_id,
                device_type=device_config.device_type,
                ip_address=device_config.ip_address,
                mac_address=device_config.mac_address,
                interfaces=device_config.interfaces,
                mtu=device_config.mtu,
                ospf_area=device_config.ospf_area,
                ospf_priority=device_config.ospf_priority
            )
            
            # Recalculate positions
            self.graph_manager.calculate_positions()
            
            self.logger.info(f"Device {device_config.device_id} added to topology")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add device {device_config.device_id}: {str(e)}")
            return False
    
    def remove_device(self, device_id: str) -> bool:
        """Remove a device from the topology"""
        try:
            # Remove from config
            self.topology_config.devices = [
                d for d in self.topology_config.devices if d.device_id != device_id
            ]
            
            # Remove from graph
            if device_id in self.graph_manager.graph:
                self.graph_manager.graph.remove_node(device_id)
            
            # Remove associated links
            self.topology_config.links = [
                l for l in self.topology_config.links 
                if l['source'] != device_id and l['target'] != device_id
            ]
            
            # Recalculate positions
            self.graph_manager.calculate_positions()
            
            self.logger.info(f"Device {device_id} removed from topology")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to remove device {device_id}: {str(e)}")
            return False
    
    def add_link(self, source: str, target: str, bandwidth: int = 1000, delay: float = 1.0) -> bool:
        """Add a new link between two devices"""
        try:
            # Add to config
            link = {"source": source, "target": target}
            self.topology_config.links.append(link)
            
            # Add to graph
            link_id = f"{source}-{target}"
            self.graph_manager.graph.add_edge(
                source, target,
                link_id=link_id,
                bandwidth=bandwidth,
                delay=delay,
                status="UP",
                mtu=1500  # Default MTU
            )
            
            # Update link properties in config
            self.topology_config.link_bandwidths[link_id] = bandwidth
            self.topology_config.link_delays[link_id] = delay
            
            # Recalculate positions
            self.graph_manager.calculate_positions()
            
            self.logger.info(f"Link {source}-{target} added to topology")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add link {source}-{target}: {str(e)}")
            return False
    
    def remove_link(self, source: str, target: str) -> bool:
        """Remove a link between two devices"""
        try:
            # Remove from config
            self.topology_config.links = [
                l for l in self.topology_config.links 
                if not (l['source'] == source and l['target'] == target)
            ]
            
            # Remove from graph
            if self.graph_manager.graph.has_edge(source, target):
                self.graph_manager.graph.remove_edge(source, target)
            
            # Remove link properties
            link_id = f"{source}-{target}"
            if link_id in self.topology_config.link_bandwidths:
                del self.topology_config.link_bandwidths[link_id]
            if link_id in self.topology_config.link_delays:
                del self.topology_config.link_delays[link_id]
            
            # Recalculate positions
            self.graph_manager.calculate_positions()
            
            self.logger.info(f"Link {source}-{target} removed from topology")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to remove link {source}-{target}: {str(e)}")
            return False
