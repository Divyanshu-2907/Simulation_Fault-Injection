"""
Configuration management for network simulation
"""

import json
import os
from typing import Dict, Any, List
from dataclasses import dataclass, asdict

@dataclass
class SimulationConfig:
    """Configuration for network simulation"""
    
    # Simulation timing
    simulation_speed: float = 1.0  # Speed multiplier (1.0 = real-time)
    packet_interval: float = 1.0   # Seconds between protocol packets
    timeout_interval: float = 5.0   # Seconds for timeouts
    
    # Network parameters
    default_mtu: int = 1500
    default_ttl: int = 64
    arp_timeout: float = 300.0     # ARP cache timeout in seconds
    ospf_hello_interval: float = 10.0  # OSPF hello interval
    
    # Logging
    log_level: str = "INFO"
    log_to_file: bool = True
    log_to_console: bool = True
    log_directory: str = "logs"
    
    # Fault injection
    enable_faults: bool = True
    fault_probability: float = 0.01  # 1% chance of random fault
    
    # Visualization
    enable_visualization: bool = True
    update_interval: float = 2.0   # Seconds between topology updates
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary"""
        return asdict(self)
    
    def save_to_file(self, filename: str):
        """Save configuration to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load_from_file(cls, filename: str) -> 'SimulationConfig':
        """Load configuration from JSON file"""
        if os.path.exists(filename):
            with open(filename, 'r') as f:
                data = json.load(f)
            return cls(**data)
        else:
            # Return default config if file doesn't exist
            config = cls()
            config.save_to_file(filename)
            return config

@dataclass
class DeviceConfig:
    """Configuration for individual devices"""
    
    device_id: str
    device_type: str  # "router", "switch", "endpoint"
    ip_address: str
    mac_address: str
    interfaces: List[str]
    mtu: int = 1500
    ospf_area: str = "0.0.0.0"
    ospf_priority: int = 1
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert device config to dictionary"""
        return asdict(self)

@dataclass
class TopologyConfig:
    """Configuration for network topology"""
    
    topology_name: str
    devices: List[DeviceConfig]
    links: List[Dict[str, str]]  # List of {"source": "device1", "target": "device2"}
    link_bandwidths: Dict[str, int] = None  # Link bandwidths in Mbps
    link_delays: Dict[str, float] = None    # Link delays in milliseconds
    
    def __post_init__(self):
        if self.link_bandwidths is None:
            self.link_bandwidths = {}
        if self.link_delays is None:
            self.link_delays = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert topology config to dictionary"""
        return asdict(self)
    
    def save_to_file(self, filename: str):
        """Save topology configuration to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load_from_file(cls, filename: str) -> 'TopologyConfig':
        """Load topology configuration from JSON file"""
        with open(filename, 'r') as f:
            data = json.load(f)
        
        # Convert device configs back to DeviceConfig objects
        devices = [DeviceConfig(**device_data) for device_data in data.get('devices', [])]
        
        return cls(
            topology_name=data.get('topology_name', ''),
            devices=devices,
            links=data.get('links', []),
            link_bandwidths=data.get('link_bandwidths', {}),
            link_delays=data.get('link_delays', {})
        )

# Default configurations
DEFAULT_SIMULATION_CONFIG = SimulationConfig()
DEFAULT_TOPOLOGY_CONFIG = TopologyConfig(
    topology_name="Simple Network",
    devices=[
        DeviceConfig(
            device_id="R1",
            device_type="router",
            ip_address="192.168.1.1",
            mac_address="00:11:22:33:44:01",
            interfaces=["eth0", "eth1"]
        ),
        DeviceConfig(
            device_id="R2", 
            device_type="router",
            ip_address="192.168.1.2",
            mac_address="00:11:22:33:44:02",
            interfaces=["eth0", "eth1"]
        ),
        DeviceConfig(
            device_id="S1",
            device_type="switch",
            ip_address="192.168.1.10",
            mac_address="00:11:22:33:44:10",
            interfaces=["eth0", "eth1", "eth2"]
        )
    ],
    links=[
        {"source": "R1", "target": "S1"},
        {"source": "R2", "target": "S1"}
    ]
)
