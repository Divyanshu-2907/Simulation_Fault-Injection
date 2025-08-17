"""
Fault type definitions for network simulation
"""

from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, Optional
import time

class FaultType(Enum):
    """Types of network faults"""
    LINK_DOWN = "LINK_DOWN"
    LINK_UP = "LINK_UP"
    MTU_MISMATCH = "MTU_MISMATCH"
    DEVICE_DOWN = "DEVICE_DOWN"
    DEVICE_UP = "DEVICE_UP"
    PACKET_LOSS = "PACKET_LOSS"
    PACKET_DELAY = "PACKET_DELAY"
    PACKET_CORRUPTION = "PACKET_CORRUPTION"
    BANDWIDTH_LIMIT = "BANDWIDTH_LIMIT"
    INTERFACE_DOWN = "INTERFACE_DOWN"
    INTERFACE_UP = "INTERFACE_UP"

@dataclass
class BaseFault:
    """Base class for all faults"""
    fault_id: str
    fault_type: FaultType
    source: str
    target: str
    timestamp: float
    duration: Optional[float] = None  # None means permanent
    probability: float = 1.0  # Probability of fault occurring
    description: str = ""
    
    def __post_init__(self):
        if self.description == "":
            self.description = f"{self.fault_type.value} fault from {self.source} to {self.target}"
    
    def is_active(self) -> bool:
        """Check if fault is currently active"""
        if self.duration is None:
            return True  # Permanent fault
        return time.time() - self.timestamp < self.duration
    
    def get_remaining_time(self) -> Optional[float]:
        """Get remaining time for temporary faults"""
        if self.duration is None:
            return None  # Permanent fault
        remaining = self.duration - (time.time() - self.timestamp)
        return max(0, remaining)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert fault to dictionary"""
        return {
            'fault_id': self.fault_id,
            'fault_type': self.fault_type.value,
            'source': self.source,
            'target': self.target,
            'timestamp': self.timestamp,
            'duration': self.duration,
            'probability': self.probability,
            'description': self.description,
            'is_active': self.is_active(),
            'remaining_time': self.get_remaining_time()
        }

@dataclass
class LinkFault(BaseFault):
    """Link-specific fault (down, up, bandwidth, delay)"""
    link_id: str = ""
    bandwidth_limit: Optional[int] = None  # Mbps
    delay_ms: Optional[float] = None  # milliseconds
    packet_loss_rate: Optional[float] = None  # 0.0 to 1.0
    description: str = ""  # Override the default description
    
    def __post_init__(self):
        if self.link_id == "":
            self.link_id = f"{self.source}-{self.target}"
        
        # Update description based on fault type
        if self.description == "":
            if self.fault_type == FaultType.LINK_DOWN:
                self.description = f"Link {self.link_id} is DOWN"
            elif self.fault_type == FaultType.LINK_UP:
                self.description = f"Link {self.link_id} is UP"
            elif self.fault_type == FaultType.BANDWIDTH_LIMIT and self.bandwidth_limit:
                self.description = f"Link {self.link_id} bandwidth limited to {self.bandwidth_limit} Mbps"
            elif self.fault_type == FaultType.PACKET_DELAY and self.delay_ms:
                self.description = f"Link {self.link_id} has {self.delay_ms}ms delay"
            elif self.fault_type == FaultType.PACKET_LOSS and self.packet_loss_rate:
                self.description = f"Link {self.link_id} has {self.packet_loss_rate*100:.1f}% packet loss"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert link fault to dictionary"""
        base_dict = super().to_dict()
        base_dict.update({
            'link_id': self.link_id,
            'bandwidth_limit': self.bandwidth_limit,
            'delay_ms': self.delay_ms,
            'packet_loss_rate': self.packet_loss_rate
        })
        return base_dict

@dataclass
class MTUFault(BaseFault):
    """MTU mismatch fault"""
    actual_mtu: int = 1500
    expected_mtu: int = 1500
    packet_size: int = 0
    description: str = ""  # Override the default description
    
    def __post_init__(self):
        if self.description == "":
            self.description = f"MTU mismatch: packet size {self.packet_size} exceeds MTU {self.actual_mtu} (expected {self.expected_mtu})"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert MTU fault to dictionary"""
        base_dict = super().to_dict()
        base_dict.update({
            'actual_mtu': self.actual_mtu,
            'expected_mtu': self.expected_mtu,
            'packet_size': self.packet_size
        })
        return base_dict

@dataclass
class DeviceFault(BaseFault):
    """Device-specific fault (down, up, interface issues)"""
    device_id: str = ""
    interface: Optional[str] = None
    cpu_usage: Optional[float] = None  # 0.0 to 1.0
    memory_usage: Optional[float] = None  # 0.0 to 1.0
    temperature: Optional[float] = None  # Celsius
    description: str = ""  # Override the default description
    
    def __post_init__(self):
        if self.device_id == "":
            self.device_id = self.source
        
        # Update description based on fault type
        if self.description == "":
            if self.fault_type == FaultType.DEVICE_DOWN:
                self.description = f"Device {self.device_id} is DOWN"
            elif self.fault_type == FaultType.DEVICE_UP:
                self.description = f"Device {self.device_id} is UP"
            elif self.fault_type == FaultType.INTERFACE_DOWN and self.interface:
                self.description = f"Interface {self.interface} on {self.device_id} is DOWN"
            elif self.fault_type == FaultType.INTERFACE_UP and self.interface:
                self.description = f"Interface {self.interface} on {self.device_id} is UP"
            elif self.fault_type == FaultType.PACKET_CORRUPTION:
                self.description = f"Device {self.device_id} is corrupting packets"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert device fault to dictionary"""
        base_dict = super().to_dict()
        base_dict.update({
            'device_id': self.device_id,
            'interface': self.interface,
            'cpu_usage': self.cpu_usage,
            'memory_usage': self.memory_usage,
            'temperature': self.temperature
        })
        return base_dict

def create_fault(fault_type: str, source: str, target: str, **kwargs) -> BaseFault:
    """Factory function to create faults"""
    fault_id = f"{fault_type}_{int(time.time() * 1000)}"
    timestamp = time.time()
    
    if fault_type.startswith("LINK"):
        return LinkFault(
            fault_id=fault_id,
            fault_type=FaultType(fault_type),
            source=source,
            target=target,
            timestamp=timestamp,
            **kwargs
        )
    
    elif fault_type.startswith("MTU"):
        return MTUFault(
            fault_id=fault_id,
            fault_type=FaultType(fault_type),
            source=source,
            target=target,
            timestamp=timestamp,
            **kwargs
        )
    
    elif fault_type.startswith("DEVICE") or fault_type.startswith("INTERFACE"):
        return DeviceFault(
            fault_id=fault_id,
            fault_type=FaultType(fault_type),
            source=source,
            target=target,
            timestamp=timestamp,
            **kwargs
        )
    
    else:
        # Generic fault
        return BaseFault(
            fault_id=fault_id,
            fault_type=FaultType(fault_type),
            source=source,
            target=target,
            timestamp=timestamp,
            **kwargs
        )
