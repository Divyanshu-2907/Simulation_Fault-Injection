"""
Packet classes for network simulation
"""

from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, Optional
import json
import time

class PacketType(Enum):
    """Types of network packets"""
    ARP_REQUEST = "ARP_REQUEST"
    ARP_REPLY = "ARP_REPLY"
    OSPF_HELLO = "OSPF_HELLO"
    OSPF_LSA = "OSPF_LSA"
    OSPF_DD = "OSPF_DD"
    ICMP_PING = "ICMP_PING"
    ICMP_REPLY = "ICMP_REPLY"
    DATA = "DATA"

@dataclass
class Packet:
    """Base packet class for network simulation"""
    packet_id: str
    packet_type: PacketType
    source: str
    destination: str
    timestamp: float
    ttl: int = 64
    payload: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert packet to dictionary for serialization"""
        return {
            'packet_id': self.packet_id,
            'packet_type': self.packet_type.value,
            'source': self.source,
            'destination': self.destination,
            'timestamp': self.timestamp,
            'ttl': self.ttl,
            'payload': self.payload
        }
    
    def to_json(self) -> str:
        """Convert packet to JSON string"""
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Packet':
        """Create packet from dictionary"""
        return cls(
            packet_id=data['packet_id'],
            packet_type=PacketType(data['packet_type']),
            source=data['source'],
            destination=data['destination'],
            timestamp=data['timestamp'],
            ttl=data.get('ttl', 64),
            payload=data.get('payload', {})
        )
    
    @classmethod
    def from_json(cls, json_str: str) -> 'Packet':
        """Create packet from JSON string"""
        data = json.loads(json_str)
        return cls.from_dict(data)
    
    def is_expired(self) -> bool:
        """Check if packet TTL has expired"""
        return self.ttl <= 0
    
    def decrement_ttl(self):
        """Decrement TTL by 1"""
        self.ttl -= 1

class ARPPacket(Packet):
    """ARP packet for address resolution"""
    
    def __init__(self, source: str, destination: str, target_ip: str, operation: str = "REQUEST"):
        super().__init__(
            packet_id=f"ARP_{int(time.time() * 1000)}",
            packet_type=PacketType.ARP_REQUEST if operation == "REQUEST" else PacketType.ARP_REPLY,
            source=source,
            destination=destination,
            timestamp=time.time(),
            payload={
                'target_ip': target_ip,
                'operation': operation
            }
        )

class OSPFPacket(Packet):
    """OSPF packet for routing protocol"""
    
    def __init__(self, source: str, destination: str, ospf_type: str, router_id: str, area_id: str = "0.0.0.0"):
        super().__init__(
            packet_id=f"OSPF_{int(time.time() * 1000)}",
            packet_type=PacketType.OSPF_HELLO if ospf_type == "HELLO" else PacketType.OSPF_LSA,
            source=source,
            destination=destination,
            timestamp=time.time(),
            payload={
                'ospf_type': ospf_type,
                'router_id': router_id,
                'area_id': area_id,
                'sequence': int(time.time() * 1000)
            }
        )

class ICMPPacket(Packet):
    """ICMP packet for ping and error messages"""
    
    def __init__(self, source: str, destination: str, icmp_type: str, sequence: int = 0):
        super().__init__(
            packet_id=f"ICMP_{int(time.time() * 1000)}",
            packet_type=PacketType.ICMP_PING if icmp_type == "ECHO_REQUEST" else PacketType.ICMP_REPLY,
            source=source,
            destination=destination,
            timestamp=time.time(),
            payload={
                'icmp_type': icmp_type,
                'sequence': sequence,
                'data': f"ICMP {icmp_type} from {source}"
            }
        )

def create_packet(packet_type: str, source: str, destination: str, **kwargs) -> Packet:
    """Factory function to create packets"""
    if packet_type.startswith("ARP"):
        operation = "REQUEST" if packet_type == "ARP_REQUEST" else "REPLY"
        target_ip = kwargs.get('target_ip', destination)
        return ARPPacket(source, destination, target_ip, operation)
    
    elif packet_type.startswith("OSPF"):
        ospf_type = kwargs.get('ospf_type', "HELLO")
        router_id = kwargs.get('router_id', source)
        area_id = kwargs.get('area_id', "0.0.0.0")
        return OSPFPacket(source, destination, ospf_type, router_id, area_id)
    
    elif packet_type.startswith("ICMP"):
        icmp_type = "ECHO_REQUEST" if packet_type == "ICMP_PING" else "ECHO_REPLY"
        sequence = kwargs.get('sequence', 0)
        return ICMPPacket(source, destination, icmp_type, sequence)
    
    else:
        # Generic data packet
        return Packet(
            packet_id=f"DATA_{int(time.time() * 1000)}",
            packet_type=PacketType.DATA,
            source=source,
            destination=destination,
            timestamp=time.time(),
            payload=kwargs
        )
