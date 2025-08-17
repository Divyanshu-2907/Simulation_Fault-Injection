"""
Router device class for network simulation
"""

import time
import threading
from typing import Dict, List, Optional, Any
from .base_device import BaseDevice
from ..utils.packet import Packet, PacketType, ARPPacket, OSPFPacket, ICMPPacket, create_packet
from ..utils.config import DeviceConfig

class Router(BaseDevice):
    """Router device with OSPF routing capabilities"""
    
    def __init__(self, device_config: DeviceConfig):
        super().__init__(device_config)
        
        # Router-specific attributes
        self.router_id = device_config.device_id
        self.ospf_area = device_config.ospf_area
        self.ospf_priority = device_config.ospf_priority
        
        # OSPF state
        self.ospf_neighbors = {}  # Router ID -> OSPF neighbor info
        self.ospf_adjacencies = {}  # Router ID -> adjacency state
        self.ospf_lsdb = {}  # Link State Database
        self.ospf_routing_table = {}  # Destination -> Next hop
        
        # OSPF timers
        self.ospf_hello_timer = None
        self.ospf_hello_interval = 10.0  # seconds
        self.ospf_dead_interval = 40.0   # seconds
        
        # ARP handling
        self.arp_requests = {}  # IP -> timestamp of last request
        self.arp_retry_count = 3
        self.arp_retry_interval = 1.0  # seconds
        
        # Routing table
        self.routing_table = {}
        self.default_gateway = None
        
        # Start OSPF hello timer
        self._start_ospf_timers()
    
    def _start_ospf_timers(self):
        """Start OSPF protocol timers"""
        self.ospf_hello_timer = threading.Timer(self.ospf_hello_interval, self._ospf_hello_timeout)
        self.ospf_hello_timer.daemon = True
        self.ospf_hello_timer.start()
    
    def _ospf_hello_timeout(self):
        """OSPF hello timeout handler"""
        if self.is_running:
            self._send_ospf_hello()
            # Restart timer
            self.ospf_hello_timer = threading.Timer(self.ospf_hello_interval, self._ospf_hello_timeout)
            self.ospf_hello_timer.daemon = True
            self.ospf_hello_timer.start()
    
    def _send_boot_discovery(self):
        """Send initial discovery packets on boot"""
        super()._send_boot_discovery()
        
        # Send OSPF hello to all interfaces
        self._send_ospf_hello()
        
        # Send ARP requests for known networks
        self._send_arp_requests()
    
    def _send_ospf_hello(self):
        """Send OSPF hello packets to establish adjacencies"""
        for neighbor in self.ospf_neighbors:
            hello_packet = OSPFPacket(
                source=self.device_id,
                destination=neighbor,
                ospf_type="HELLO",
                router_id=self.router_id,
                area_id=self.ospf_area
            )
            self.send_packet(hello_packet)
            self.logger.debug(f"OSPF HELLO sent to {neighbor}")
    
    def _send_arp_requests(self):
        """Send ARP requests for known networks"""
        # In a real implementation, this would scan local networks
        # For simulation, we'll just log it
        self.logger.debug("ARP requests sent for local networks")
    
    def _handle_arp_request(self, packet: Packet):
        """Handle ARP request packet"""
        if packet.packet_type == PacketType.ARP_REQUEST:
            target_ip = packet.payload.get('target_ip')
            
            # Check if this ARP request is for us
            if target_ip == self.ip_address:
                # Send ARP reply
                arp_reply = ARPPacket(
                    source=self.device_id,
                    destination=packet.source,
                    target_ip=target_ip,
                    operation="REPLY"
                )
                self.send_packet(arp_reply)
                self.logger.info(f"ARP REPLY sent to {packet.source} for {target_ip}")
                
                # Update ARP cache with requester's info
                self.update_arp_cache(packet.source, packet.payload.get('source_mac', 'unknown'))
            else:
                # Forward ARP request if we have a route
                self._forward_arp_request(packet)
    
    def _handle_arp_reply(self, packet: Packet):
        """Handle ARP reply packet"""
        if packet.packet_type == PacketType.ARP_REPLY:
            target_ip = packet.payload.get('target_ip')
            source_mac = packet.payload.get('source_mac', 'unknown')
            
            # Update ARP cache
            self.update_arp_cache(packet.source, source_mac)
            self.logger.info(f"ARP cache updated: {packet.source} -> {source_mac}")
            
            # Add to neighbors if not already present
            if source_mac not in self.neighbors:
                self.add_neighbor(source_mac, {
                    'ip_address': packet.source,
                    'device_type': 'unknown',
                    'last_seen': time.time()
                })
    
    def _handle_ospf_hello(self, packet: Packet):
        """Handle OSPF hello packet"""
        if packet.packet_type == PacketType.OSPF_HELLO:
            source_router = packet.source
            source_router_id = packet.payload.get('router_id')
            
            # Update OSPF neighbor info
            self.ospf_neighbors[source_router] = {
                'router_id': source_router_id,
                'last_hello': time.time(),
                'state': 'TWO_WAY'
            }
            
            # Send OSPF hello back
            hello_reply = OSPFPacket(
                source=self.device_id,
                destination=source_router,
                ospf_type="HELLO",
                router_id=self.router_id,
                area_id=self.ospf_area
            )
            self.send_packet(hello_reply)
            
            self.logger.info(f"OSPF HELLO received from {source_router}, adjacency established")
            
            # Try to establish adjacency
            self._establish_ospf_adjacency(source_router)
    
    def _handle_ospf_lsa(self, packet: Packet):
        """Handle OSPF LSA packet"""
        if packet.packet_type == PacketType.OSPF_LSA:
            source_router = packet.source
            lsa_data = packet.payload
            
            # Process LSA and update LSDB
            self._process_lsa(source_router, lsa_data)
            
            # Forward LSA to other neighbors
            self._flood_lsa(packet)
    
    def _handle_icmp_ping(self, packet: Packet):
        """Handle ICMP ping packet"""
        if packet.packet_type == PacketType.ICMP_PING:
            # Check if we have a route to the destination
            if self._can_route_to(packet.destination):
                # Send ICMP reply
                icmp_reply = ICMPPacket(
                    source=self.device_id,
                    destination=packet.source,
                    icmp_type="ECHO_REPLY",
                    sequence=packet.payload.get('sequence', 0)
                )
                self.send_packet(icmp_reply)
                self.logger.info(f"ICMP REPLY sent to {packet.source}")
            else:
                # Send ICMP destination unreachable
                self.logger.warning(f"No route to {packet.destination}, dropping ICMP ping")
    
    def _handle_icmp_reply(self, packet: Packet):
        """Handle ICMP reply packet"""
        if packet.packet_type == PacketType.ICMP_REPLY:
            # Just log it, routers typically don't process ICMP replies
            self.logger.debug(f"ICMP REPLY received from {packet.source}")
    
    def _handle_data_packet(self, packet: Packet):
        """Handle data packet"""
        if packet.packet_type == PacketType.DATA:
            # Check if we can route this packet
            if self._can_route_to(packet.destination):
                # Forward packet to next hop
                next_hop = self._get_next_hop(packet.destination)
                if next_hop:
                    # Update destination to next hop
                    packet.destination = next_hop
                    self.send_packet(packet)
                    self.logger.debug(f"Data packet forwarded to {next_hop}")
                else:
                    self.logger.warning(f"No next hop found for {packet.destination}")
            else:
                self.logger.warning(f"No route to {packet.destination}, dropping packet")
    
    def _forward_arp_request(self, packet: Packet):
        """Forward ARP request to appropriate interface"""
        target_ip = packet.payload.get('target_ip')
        
        # Check if we have a route to the target
        if self._can_route_to(target_ip):
            # Forward ARP request
            self.logger.debug(f"Forwarding ARP request for {target_ip}")
            # In a real implementation, this would be forwarded to the appropriate interface
        else:
            self.logger.debug(f"No route to {target_ip}, dropping ARP request")
    
    def _establish_ospf_adjacency(self, neighbor_router: str):
        """Establish OSPF adjacency with neighbor"""
        if neighbor_router in self.ospf_neighbors:
            neighbor_info = self.ospf_neighbors[neighbor_router]
            
            # Check if we should establish adjacency
            if neighbor_info['state'] == 'TWO_WAY':
                # Move to EXSTART state
                neighbor_info['state'] = 'EXSTART'
                self.logger.info(f"OSPF adjacency with {neighbor_router} moved to EXSTART state")
                
                # Send Database Description packet
                self._send_database_description(neighbor_router)
    
    def _send_database_description(self, neighbor_router: str):
        """Send OSPF Database Description packet"""
        dd_packet = OSPFPacket(
            source=self.device_id,
            destination=neighbor_router,
            ospf_type="DD",
            router_id=self.router_id,
            area_id=self.ospf_area
        )
        self.send_packet(dd_packet)
        self.logger.debug(f"OSPF DD sent to {neighbor_router}")
    
    def _process_lsa(self, source_router: str, lsa_data: Dict[str, Any]):
        """Process OSPF LSA and update LSDB"""
        # Update LSDB with new LSA
        lsa_id = lsa_data.get('lsa_id', f"{source_router}_{int(time.time())}")
        self.ospf_lsdb[lsa_id] = {
            'source': source_router,
            'data': lsa_data,
            'timestamp': time.time()
        }
        
        self.logger.debug(f"LSA {lsa_id} processed from {source_router}")
        
        # Trigger routing table recalculation
        self._recalculate_routing_table()
    
    def _flood_lsa(self, lsa_packet: Packet):
        """Flood LSA to other OSPF neighbors"""
        for neighbor in self.ospf_neighbors:
            if neighbor != lsa_packet.source:
                # Forward LSA to neighbor
                self.send_packet(lsa_packet)
                self.logger.debug(f"LSA flooded to {neighbor}")
    
    def _recalculate_routing_table(self):
        """Recalculate routing table based on LSDB"""
        # This is a simplified implementation
        # In a real OSPF implementation, this would use Dijkstra's algorithm
        
        self.logger.info("Routing table recalculation triggered")
        
        # For now, just log that it happened
        # In a full implementation, this would:
        # 1. Run SPF algorithm on LSDB
        # 2. Update routing table
        # 3. Update forwarding table
    
    def _can_route_to(self, destination: str) -> bool:
        """Check if we can route to destination"""
        # Simplified routing check
        # In a real implementation, this would check the routing table
        
        # For simulation, assume we can route to any destination
        # that's not our own IP
        return destination != self.ip_address
    
    def _get_next_hop(self, destination: str) -> Optional[str]:
        """Get next hop for destination"""
        # Simplified next hop lookup
        # In a real implementation, this would use the routing table
        
        # For simulation, return the first neighbor
        if self.ospf_neighbors:
            return list(self.ospf_neighbors.keys())[0]
        return None
    
    def get_ospf_neighbors(self) -> Dict[str, Dict[str, Any]]:
        """Get OSPF neighbor information"""
        return self.ospf_neighbors.copy()
    
    def get_ospf_adjacencies(self) -> Dict[str, str]:
        """Get OSPF adjacency states"""
        return self.ospf_adjacencies.copy()
    
    def get_routing_table(self) -> Dict[str, str]:
        """Get routing table"""
        return self.routing_table.copy()
    
    def get_ospf_lsdb(self) -> Dict[str, Dict[str, Any]]:
        """Get OSPF Link State Database"""
        return self.ospf_lsdb.copy()
    
    def add_static_route(self, destination: str, next_hop: str, interface: str = None):
        """Add static route to routing table"""
        self.routing_table[destination] = {
            'next_hop': next_hop,
            'interface': interface,
            'type': 'static',
            'metric': 1
        }
        self.logger.info(f"Static route added: {destination} -> {next_hop}")
    
    def remove_static_route(self, destination: str):
        """Remove static route from routing table"""
        if destination in self.routing_table:
            del self.routing_table[destination]
            self.logger.info(f"Static route removed: {destination}")
    
    def set_default_gateway(self, gateway_ip: str):
        """Set default gateway"""
        self.default_gateway = gateway_ip
        self.logger.info(f"Default gateway set to {gateway_ip}")
    
    def get_ospf_statistics(self) -> Dict[str, Any]:
        """Get OSPF-specific statistics"""
        return {
            'ospf_neighbors': len(self.ospf_neighbors),
            'ospf_adjacencies': len(self.ospf_adjacencies),
            'lsdb_entries': len(self.ospf_lsdb),
            'routing_table_entries': len(self.routing_table),
            'ospf_area': self.ospf_area,
            'ospf_priority': self.ospf_priority
        }
    
    def get_comprehensive_statistics(self) -> Dict[str, Any]:
        """Get comprehensive device statistics including OSPF info"""
        stats = self.get_statistics()
        stats.update(self.get_ospf_statistics())
        return stats
