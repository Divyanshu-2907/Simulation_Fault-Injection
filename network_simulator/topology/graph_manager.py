"""
Graph-based topology management using networkx
"""

import networkx as nx
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple, Optional, Set
from ..utils.config import TopologyConfig, DeviceConfig
import json

class GraphManager:
    """Manages network topology using networkx graph"""
    
    def __init__(self, topology_config: TopologyConfig):
        self.topology_config = topology_config
        self.graph = nx.Graph()
        self.device_positions = {}
        self.build_topology()
    
    def build_topology(self):
        """Build the network topology graph"""
        # Add devices as nodes
        for device in self.topology_config.devices:
            self.graph.add_node(
                device.device_id,
                device_type=device.device_type,
                ip_address=device.ip_address,
                mac_address=device.mac_address,
                interfaces=device.interfaces,
                mtu=device.mtu,
                ospf_area=device.ospf_area,
                ospf_priority=device.ospf_priority
            )
        
        # Add links as edges
        for link in self.topology_config.links:
            source = link['source']
            target = link['target']
            
            # Get link properties
            link_id = f"{source}-{target}"
            bandwidth = self.topology_config.link_bandwidths.get(link_id, 1000)  # Default 1Gbps
            delay = self.topology_config.link_delays.get(link_id, 1.0)  # Default 1ms
            
            self.graph.add_edge(
                source, target,
                link_id=link_id,
                bandwidth=bandwidth,
                delay=delay,
                status="UP",
                mtu=min(
                    self.graph.nodes[source]['mtu'],
                    self.graph.nodes[target]['mtu']
                )
            )
        
        # Calculate device positions for visualization
        self.calculate_positions()
    
    def calculate_positions(self):
        """Calculate positions for devices in visualization"""
        # Use spring layout for automatic positioning
        pos = nx.spring_layout(self.graph, k=3, iterations=50)
        self.device_positions = pos
    
    def get_device_neighbors(self, device_id: str) -> List[str]:
        """Get list of neighboring devices"""
        if device_id in self.graph:
            return list(self.graph.neighbors(device_id))
        return []
    
    def get_device_info(self, device_id: str) -> Optional[Dict]:
        """Get information about a specific device"""
        if device_id in self.graph.nodes:
            return dict(self.graph.nodes[device_id])
        return None
    
    def get_link_info(self, source: str, target: str) -> Optional[Dict]:
        """Get information about a specific link"""
        if self.graph.has_edge(source, target):
            return dict(self.graph.edges[source, target])
        return None
    
    def get_all_paths(self, source: str, target: str) -> List[List[str]]:
        """Get all possible paths between two devices"""
        try:
            return list(nx.all_simple_paths(self.graph, source, target))
        except nx.NetworkXNoPath:
            return []
    
    def get_shortest_path(self, source: str, target: str) -> Optional[List[str]]:
        """Get shortest path between two devices"""
        try:
            return nx.shortest_path(self.graph, source, target)
        except nx.NetworkXNoPath:
            return None
    
    def get_connected_components(self) -> List[Set[str]]:
        """Get connected components after link failures"""
        return list(nx.connected_components(self.graph))
    
    def is_device_reachable(self, source: str, target: str) -> bool:
        """Check if target device is reachable from source"""
        return nx.has_path(self.graph, source, target)
    
    def get_device_statistics(self) -> Dict[str, Dict]:
        """Get statistics for all devices"""
        stats = {}
        for device_id in self.graph.nodes():
            node_data = self.graph.nodes[device_id]
            neighbors = list(self.graph.neighbors(device_id))
            
            stats[device_id] = {
                'device_type': node_data['device_type'],
                'ip_address': node_data['ip_address'],
                'neighbor_count': len(neighbors),
                'neighbors': neighbors,
                'degree': self.graph.degree(device_id)
            }
        
        return stats
    
    def get_link_statistics(self) -> Dict[str, Dict]:
        """Get statistics for all links"""
        stats = {}
        for source, target, edge_data in self.graph.edges(data=True):
            link_id = edge_data['link_id']
            stats[link_id] = {
                'source': source,
                'target': target,
                'status': edge_data['status'],
                'bandwidth': edge_data['bandwidth'],
                'delay': edge_data['delay'],
                'mtu': edge_data['mtu']
            }
        
        return stats
    
    def update_link_status(self, source: str, target: str, status: str):
        """Update the status of a link (UP/DOWN)"""
        if self.graph.has_edge(source, target):
            self.graph.edges[source, target]['status'] = status
    
    def get_topology_summary(self) -> Dict:
        """Get a summary of the current topology"""
        return {
            'total_devices': self.graph.number_of_nodes(),
            'total_links': self.graph.number_of_edges(),
            'connected_components': len(list(nx.connected_components(self.graph))),
            'devices': self.get_device_statistics(),
            'links': self.get_link_statistics()
        }
    
    def visualize_topology(self, filename: Optional[str] = None, show_labels: bool = True):
        """Visualize the network topology"""
        plt.figure(figsize=(12, 8))
        
        # Draw the graph
        nx.draw(
            self.graph,
            pos=self.device_positions,
            with_labels=show_labels,
            node_color='lightblue',
            node_size=2000,
            font_size=10,
            font_weight='bold',
            edge_color='gray',
            width=2
        )
        
        # Add edge labels for link status
        edge_labels = {}
        for source, target, data in self.graph.edges(data=True):
            status = data['status']
            color = 'green' if status == "UP" else 'red'
            edge_labels[(source, target)] = f"{status}"
        
        nx.draw_networkx_edge_labels(self.graph, self.device_positions, edge_labels=edge_labels)
        
        plt.title(f"Network Topology: {self.topology_config.topology_name}")
        plt.axis('off')
        
        if filename:
            plt.savefig(filename, dpi=300, bbox_inches='tight')
        
        plt.show()
    
    def export_topology_json(self, filename: str):
        """Export current topology to JSON file"""
        topology_data = {
            'topology_name': self.topology_config.topology_name,
            'devices': [dict(self.graph.nodes[device_id]) for device_id in self.graph.nodes()],
            'links': [
                {
                    'source': source,
                    'target': target,
                    **dict(self.graph.edges[source, target])
                }
                for source, target in self.graph.edges()
            ]
        }
        
        with open(filename, 'w') as f:
            json.dump(topology_data, f, indent=2)
    
    def import_topology_json(self, filename: str):
        """Import topology from JSON file"""
        with open(filename, 'r') as f:
            data = json.load(f)
        
        # Clear existing topology
        self.graph.clear()
        
        # Update topology config
        self.topology_config.topology_name = data.get('topology_name', 'Imported Topology')
        
        # Add devices
        for device_data in data.get('devices', []):
            device_id = device_data.get('device_id')
            if device_id:
                self.graph.add_node(device_id, **device_data)
        
        # Add links
        for link_data in data.get('links', []):
            source = link_data.get('source')
            target = link_data.get('target')
            if source and target:
                # Remove device_id from link data before adding as edge attributes
                edge_attrs = {k: v for k, v in link_data.items() if k not in ['source', 'target']}
                self.graph.add_edge(source, target, **edge_attrs)
        
        # Recalculate positions
        self.calculate_positions()
