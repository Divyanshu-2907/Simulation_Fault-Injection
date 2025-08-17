"""
Base device class for network simulation
"""

import threading
import time
import queue
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod
from ..utils.logger import Logger
from ..utils.packet import Packet, PacketType
from ..utils.config import DeviceConfig

class BaseDevice(ABC):
    """Abstract base class for all network devices"""
    
    def __init__(self, device_config: DeviceConfig):
        self.config = device_config
        self.device_id = device_config.device_id
        self.device_type = device_config.device_type
        self.ip_address = device_config.ip_address
        self.mac_address = device_config.mac_address
        self.interfaces = device_config.interfaces
        self.mtu = device_config.mtu
        
        # Device state
        self.is_running = False
        self.is_booted = False
        self.boot_time = None
        
        # Communication queues
        self.incoming_queue = queue.Queue()
        self.outgoing_queue = queue.Queue()
        
        # Statistics
        self.stats = {
            'packets_sent': 0,
            'packets_received': 0,
            'packets_dropped': 0,
            'errors': 0,
            'bytes_sent': 0,
            'bytes_received': 0,
            'uptime': 0
        }
        
        # ARP cache
        self.arp_cache = {}  # IP -> MAC mapping
        self.arp_cache_timeout = 300  # 5 minutes
        
        # Neighbor discovery
        self.neighbors = {}  # MAC -> Device info mapping
        
        # Threading
        self.device_thread = None
        self.logger = Logger(self.device_id)
        
        # Protocol handlers
        self.protocol_handlers = {}
        self._setup_protocol_handlers()
    
    def _setup_protocol_handlers(self):
        """Setup protocol handlers for different packet types"""
        self.protocol_handlers = {
            PacketType.ARP_REQUEST: self._handle_arp_request,
            PacketType.ARP_REPLY: self._handle_arp_reply,
            PacketType.OSPF_HELLO: self._handle_ospf_hello,
            PacketType.OSPF_LSA: self._handle_ospf_lsa,
            PacketType.ICMP_PING: self._handle_icmp_ping,
            PacketType.ICMP_REPLY: self._handle_icmp_reply,
            PacketType.DATA: self._handle_data_packet
        }
    
    def start(self):
        """Start the device thread"""
        if not self.is_running:
            self.is_running = True
            self.device_thread = threading.Thread(target=self._device_loop, daemon=True)
            self.device_thread.start()
            self.logger.info(f"Device {self.device_id} started")
    
    def stop(self):
        """Stop the device thread"""
        self.is_running = False
        if self.device_thread and self.device_thread.is_alive():
            self.device_thread.join(timeout=5.0)
        self.logger.info(f"Device {self.device_id} stopped")
    
    def boot(self):
        """Boot up the device"""
        if not self.is_booted:
            self.is_booted = True
            self.boot_time = time.time()
            self.logger.info(f"Device {self.device_id} booted up")
            
            # Send initial discovery packets
            self._send_boot_discovery()
    
    def _send_boot_discovery(self):
        """Send initial discovery packets on boot"""
        # Send ARP broadcast to discover neighbors
        self._send_arp_broadcast()
        
        # Send OSPF hello to establish adjacencies
        if self.device_type == "router":
            self._send_ospf_hello()
    
    def _send_arp_broadcast(self):
        """Send ARP broadcast to discover neighbors"""
        # This will be implemented by subclasses
        pass
    
    def _send_ospf_hello(self):
        """Send OSPF hello to establish adjacencies"""
        # This will be implemented by subclasses
        pass
    
    def _device_loop(self):
        """Main device processing loop"""
        self.logger.info(f"Device {self.device_id} main loop started")
        
        while self.is_running:
            try:
                # Process incoming packets
                self._process_incoming_packets()
                
                # Process outgoing packets
                self._process_outgoing_packets()
                
                # Update statistics
                self._update_statistics()
                
                # Protocol-specific processing
                self._protocol_processing()
                
                # Small delay to prevent busy waiting
                time.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Error in device loop: {str(e)}")
                self.stats['errors'] += 1
                time.sleep(1.0)  # Wait before retrying
        
        self.logger.info(f"Device {self.device_id} main loop stopped")
    
    def _process_incoming_packets(self):
        """Process incoming packets from the queue"""
        try:
            while not self.incoming_queue.empty():
                packet = self.incoming_queue.get_nowait()
                self._handle_packet(packet)
        except queue.Empty:
            pass
    
    def _process_outgoing_packets(self):
        """Process outgoing packets from the queue"""
        try:
            while not self.outgoing_queue.empty():
                packet = self.outgoing_queue.get_nowait()
                self._send_packet(packet)
        except queue.Empty:
            pass
    
    def _handle_packet(self, packet: Packet):
        """Handle incoming packet based on type"""
        try:
            # Check if packet is expired
            if packet.is_expired():
                self.logger.packet_dropped(packet.packet_type.value, "TTL expired")
                self.stats['packets_dropped'] += 1
                return
            
            # Check MTU
            if hasattr(packet, 'size') and packet.size > self.mtu:
                self.logger.packet_dropped(packet.packet_type.value, f"MTU exceeded ({packet.size} > {self.mtu})")
                self.stats['packets_dropped'] += 1
                return
            
            # Update statistics
            self.stats['packets_received'] += 1
            if hasattr(packet, 'size'):
                self.stats['bytes_received'] += packet.size
            
            # Log packet received
            self.logger.packet_received(packet.packet_type.value, packet.source)
            
            # Handle packet based on type
            handler = self.protocol_handlers.get(packet.packet_type)
            if handler:
                handler(packet)
            else:
                self.logger.warning(f"No handler for packet type: {packet.packet_type}")
                
        except Exception as e:
            self.logger.error(f"Error handling packet: {str(e)}")
            self.stats['errors'] += 1
    
    def _send_packet(self, packet: Packet):
        """Send packet to destination"""
        try:
            # Update statistics
            self.stats['packets_sent'] += 1
            if hasattr(packet, 'size'):
                self.stats['bytes_sent'] += packet.size
            
            # Log packet sent
            self.logger.packet_sent(packet.packet_type.value, packet.destination)
            
            # Decrement TTL
            packet.decrement_ttl()
            
            # In a real implementation, this would send to the network
            # For simulation, we'll just log it
            self.logger.debug(f"Packet {packet.packet_id} sent to {packet.destination}")
            
        except Exception as e:
            self.logger.error(f"Error sending packet: {str(e)}")
            self.stats['errors'] += 1
    
    def receive_packet(self, packet: Packet):
        """Receive a packet from another device (external interface)"""
        self.incoming_queue.put(packet)
    
    def send_packet(self, packet: Packet):
        """Queue a packet for sending (external interface)"""
        self.outgoing_queue.put(packet)
    
    def _update_statistics(self):
        """Update device statistics"""
        if self.boot_time:
            self.stats['uptime'] = time.time() - self.boot_time
    
    def _protocol_processing(self):
        """Protocol-specific processing (to be implemented by subclasses)"""
        pass
    
    # Protocol handlers (to be implemented by subclasses)
    def _handle_arp_request(self, packet: Packet):
        """Handle ARP request packet"""
        pass
    
    def _handle_arp_reply(self, packet: Packet):
        """Handle ARP reply packet"""
        pass
    
    def _handle_ospf_hello(self, packet: Packet):
        """Handle OSPF hello packet"""
        pass
    
    def _handle_ospf_lsa(self, packet: Packet):
        """Handle OSPF LSA packet"""
        pass
    
    def _handle_icmp_ping(self, packet: Packet):
        """Handle ICMP ping packet"""
        pass
    
    def _handle_icmp_reply(self, packet: Packet):
        """Handle ICMP reply packet"""
        pass
    
    def _handle_data_packet(self, packet: Packet):
        """Handle data packet"""
        pass
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get device statistics"""
        stats = self.stats.copy()
        stats['device_id'] = self.device_id
        stats['device_type'] = self.device_type
        stats['is_running'] = self.is_running
        stats['is_booted'] = self.is_booted
        stats['neighbor_count'] = len(self.neighbors)
        stats['arp_cache_size'] = len(self.arp_cache)
        return stats
    
    def get_neighbors(self) -> Dict[str, Any]:
        """Get neighbor information"""
        return self.neighbors.copy()
    
    def get_arp_cache(self) -> Dict[str, str]:
        """Get ARP cache"""
        return self.arp_cache.copy()
    
    def clear_arp_cache(self):
        """Clear ARP cache"""
        self.arp_cache.clear()
        self.logger.info("ARP cache cleared")
    
    def add_neighbor(self, mac_address: str, device_info: Dict[str, Any]):
        """Add a neighbor device"""
        self.neighbors[mac_address] = device_info
        self.logger.info(f"Neighbor added: {mac_address}")
    
    def remove_neighbor(self, mac_address: str):
        """Remove a neighbor device"""
        if mac_address in self.neighbors:
            del self.neighbors[mac_address]
            self.logger.info(f"Neighbor removed: {mac_address}")
    
    def update_arp_cache(self, ip_address: str, mac_address: str):
        """Update ARP cache with new mapping"""
        self.arp_cache[ip_address] = mac_address
        self.logger.debug(f"ARP cache updated: {ip_address} -> {mac_address}")
    
    def get_mac_address(self, ip_address: str) -> Optional[str]:
        """Get MAC address for IP address from ARP cache"""
        return self.arp_cache.get(ip_address)
    
    def is_neighbor(self, mac_address: str) -> bool:
        """Check if device is a neighbor"""
        return mac_address in self.neighbors
    
    def get_interface_info(self, interface: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific interface"""
        if interface in self.interfaces:
            return {
                'interface': interface,
                'ip_address': self.ip_address,
                'mac_address': self.mac_address,
                'mtu': self.mtu,
                'status': 'UP' if self.is_running else 'DOWN'
            }
        return None
    
    def get_all_interfaces(self) -> List[Dict[str, Any]]:
        """Get information about all interfaces"""
        return [self.get_interface_info(iface) for iface in self.interfaces]
