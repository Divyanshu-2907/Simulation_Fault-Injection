"""
Endpoint device class for network simulation
"""

import time
from typing import Dict, List, Optional, Any
from .base_device import BaseDevice
from ..utils.packet import Packet, PacketType, ARPPacket, ICMPPacket, create_packet
from ..utils.config import DeviceConfig

class Endpoint(BaseDevice):
    """Endpoint device (host/server) with basic networking capabilities"""
    
    def __init__(self, device_config: DeviceConfig):
        super().__init__(device_config)
        
        # Endpoint-specific attributes
        self.services = {}  # Service name -> Service info
        self.connections = {}  # Connection ID -> Connection info
        self.ping_responses = {}  # Sequence -> Response info
        
        # Endpoint statistics
        self.endpoint_stats = {
            'services_running': 0,
            'active_connections': 0,
            'ping_requests_sent': 0,
            'ping_responses_received': 0
        }
        
        # Initialize basic services
        self._setup_basic_services()
    
    def _setup_basic_services(self):
        """Setup basic network services"""
        self.services = {
            'ping': {
                'port': 0,  # ICMP doesn't use ports
                'status': 'running',
                'description': 'ICMP Echo Service'
            },
            'http': {
                'port': 80,
                'status': 'stopped',
                'description': 'HTTP Web Service'
            },
            'ssh': {
                'port': 22,
                'status': 'stopped',
                'description': 'SSH Service'
            }
        }
        self.endpoint_stats['services_running'] = 1  # Only ping is running by default
    
    def _send_boot_discovery(self):
        """Send initial discovery packets on boot"""
        super()._send_boot_discovery()
        
        # Endpoints don't send OSPF hello packets
        # They just respond to ARP requests and ICMP pings
    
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
                # Not for us, ignore
                self.logger.debug(f"ARP request for {target_ip} not for us, ignoring")
    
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
    
    def _handle_icmp_ping(self, packet: Packet):
        """Handle ICMP ping packet"""
        if packet.packet_type == PacketType.ICMP_PING:
            # Always respond to ICMP pings
            sequence = packet.payload.get('sequence', 0)
            
            icmp_reply = ICMPPacket(
                source=self.device_id,
                destination=packet.source,
                icmp_type="ECHO_REPLY",
                sequence=sequence
            )
            self.send_packet(icmp_reply)
            self.logger.info(f"ICMP REPLY sent to {packet.source} (sequence: {sequence})")
            
            # Update ping response tracking
            self.ping_responses[sequence] = {
                'source': packet.source,
                'timestamp': time.time(),
                'response_sent': True
            }
    
    def _handle_icmp_reply(self, packet: Packet):
        """Handle ICMP reply packet"""
        if packet.packet_type == PacketType.ICMP_REPLY:
            sequence = packet.payload.get('sequence', 0)
            
            # Update ping response tracking
            if sequence in self.ping_responses:
                self.ping_responses[sequence]['response_received'] = True
                self.ping_responses[sequence]['received_timestamp'] = time.time()
                self.endpoint_stats['ping_responses_received'] += 1
                
                # Calculate round-trip time
                sent_time = self.ping_responses[sequence]['timestamp']
                received_time = self.ping_responses[sequence]['received_timestamp']
                rtt = received_time - sent_time
                
                self.logger.info(f"ICMP REPLY received from {packet.source} (sequence: {sequence}, RTT: {rtt:.3f}s)")
            else:
                self.logger.debug(f"ICMP REPLY received from {packet.source} (sequence: {sequence})")
    
    def _handle_data_packet(self, packet: Packet):
        """Handle data packet"""
        if packet.packet_type == PacketType.DATA:
            # Process data packet based on payload
            payload = packet.payload
            
            if 'service' in payload:
                service_name = payload['service']
                if service_name in self.services:
                    self._handle_service_request(service_name, payload, packet.source)
                else:
                    self.logger.warning(f"Unknown service requested: {service_name}")
            else:
                self.logger.debug(f"Data packet received from {packet.source}")
    
    def _handle_service_request(self, service_name: str, payload: Dict[str, Any], source: str):
        """Handle service-specific requests"""
        if service_name == 'ping':
            # Handle ping request
            sequence = payload.get('sequence', 0)
            self._send_ping_response(source, sequence)
        elif service_name == 'http':
            # Handle HTTP request
            self._handle_http_request(source, payload)
        elif service_name == 'ssh':
            # Handle SSH request
            self._handle_ssh_request(source, payload)
        else:
            self.logger.warning(f"Service {service_name} not implemented")
    
    def _send_ping_response(self, destination: str, sequence: int):
        """Send ping response"""
        icmp_reply = ICMPPacket(
            source=self.device_id,
            destination=destination,
            icmp_type="ECHO_REPLY",
            sequence=sequence
        )
        self.send_packet(icmp_reply)
        self.logger.debug(f"Ping response sent to {destination} (sequence: {sequence})")
    
    def _handle_http_request(self, source: str, payload: Dict[str, Any]):
        """Handle HTTP request"""
        method = payload.get('method', 'GET')
        path = payload.get('path', '/')
        
        self.logger.info(f"HTTP {method} request from {source} for {path}")
        
        # Send HTTP response
        response_packet = create_packet(
            "DATA",
            self.device_id,
            source,
            service="http",
            method="RESPONSE",
            status_code=200,
            content="<html><body><h1>Hello from {}</h1></body></html>".format(self.device_id)
        )
        self.send_packet(response_packet)
    
    def _handle_ssh_request(self, source: str, payload: Dict[str, Any]):
        """Handle SSH request"""
        username = payload.get('username', 'unknown')
        
        self.logger.info(f"SSH connection attempt from {source} with username {username}")
        
        # Send SSH response
        response_packet = create_packet(
            "DATA",
            self.device_id,
            source,
            service="ssh",
            method="RESPONSE",
            status="connected",
            message=f"SSH connection established to {self.device_id}"
        )
        self.send_packet(response_packet)
    
    def send_ping(self, destination: str, count: int = 1, interval: float = 1.0):
        """Send ping to destination"""
        for i in range(count):
            sequence = self.endpoint_stats['ping_requests_sent'] + i + 1
            
            ping_packet = ICMPPacket(
                source=self.device_id,
                destination=destination,
                icmp_type="ECHO_REQUEST",
                sequence=sequence
            )
            
            self.send_packet(ping_packet)
            self.endpoint_stats['ping_requests_sent'] += 1
            
            # Track ping request
            self.ping_responses[sequence] = {
                'destination': destination,
                'timestamp': time.time(),
                'response_sent': False,
                'response_received': False
            }
            
            self.logger.info(f"Ping sent to {destination} (sequence: {sequence})")
            
            # Wait between pings if sending multiple
            if i < count - 1:
                time.sleep(interval)
    
    def start_service(self, service_name: str) -> bool:
        """Start a network service"""
        if service_name in self.services:
            if self.services[service_name]['status'] == 'stopped':
                self.services[service_name]['status'] = 'running'
                self.endpoint_stats['services_running'] += 1
                self.logger.info(f"Service {service_name} started")
                return True
            else:
                self.logger.warning(f"Service {service_name} is already running")
                return False
        else:
            self.logger.error(f"Service {service_name} not found")
            return False
    
    def stop_service(self, service_name: str) -> bool:
        """Stop a network service"""
        if service_name in self.services:
            if service_name == 'ping':
                self.logger.warning("Cannot stop ping service (required for basic connectivity)")
                return False
            
            if self.services[service_name]['status'] == 'running':
                self.services[service_name]['status'] = 'stopped'
                self.endpoint_stats['services_running'] -= 1
                self.logger.info(f"Service {service_name} stopped")
                return True
            else:
                self.logger.warning(f"Service {service_name} is already stopped")
                return False
        else:
            self.logger.error(f"Service {service_name} not found")
            return False
    
    def get_service_status(self, service_name: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific service"""
        return self.services.get(service_name)
    
    def get_all_services(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all services"""
        return self.services.copy()
    
    def get_ping_statistics(self) -> Dict[str, Any]:
        """Get ping statistics"""
        total_sent = self.endpoint_stats['ping_requests_sent']
        total_received = self.endpoint_stats['ping_responses_received']
        
        # Calculate success rate
        success_rate = (total_received / total_sent * 100) if total_sent > 0 else 0
        
        # Calculate average RTT
        rtts = []
        for sequence, info in self.ping_responses.items():
            if 'received_timestamp' in info and 'timestamp' in info:
                rtt = info['received_timestamp'] - info['timestamp']
                rtts.append(rtt)
        
        avg_rtt = sum(rtts) / len(rtts) if rtts else 0
        
        return {
            'total_sent': total_sent,
            'total_received': total_received,
            'success_rate': success_rate,
            'average_rtt': avg_rtt,
            'pending_responses': len([s for s in self.ping_responses.values() if not s.get('response_received', False)])
        }
    
    def get_endpoint_statistics(self) -> Dict[str, Any]:
        """Get endpoint-specific statistics"""
        return self.endpoint_stats.copy()
    
    def get_comprehensive_statistics(self) -> Dict[str, Any]:
        """Get comprehensive device statistics including endpoint info"""
        stats = self.get_statistics()
        stats.update(self.get_endpoint_statistics())
        stats.update(self.get_ping_statistics())
        stats['services_running'] = len([s for s in self.services.values() if s['status'] == 'running'])
        stats['total_services'] = len(self.services)
        return stats
    
    def show_services(self) -> str:
        """Get formatted service information"""
        table = "Service Information:\n"
        table += "Service    Status    Port    Description\n"
        table += "-" * 50 + "\n"
        
        for service_name, service_info in self.services.items():
            status = service_info['status']
            port = service_info['port']
            description = service_info['description']
            
            table += f"{service_name:<10} {status:<9} {port:<7} {description}\n"
        
        return table
    
    def show_ping_history(self) -> str:
        """Get formatted ping history"""
        if not self.ping_responses:
            return "No ping history available"
        
        table = "Ping History:\n"
        table += "Seq    Destination    Sent Time           RTT (s)    Status\n"
        table += "-" * 65 + "\n"
        
        for sequence, info in sorted(self.ping_responses.items()):
            sent_time = time.strftime("%H:%M:%S", time.localtime(info['timestamp']))
            
            if 'received_timestamp' in info:
                rtt = info['received_timestamp'] - info['timestamp']
                rtt_str = f"{rtt:.3f}"
                status = "OK"
            else:
                rtt_str = "N/A"
                status = "Pending"
            
            destination = info.get('destination', info.get('source', 'Unknown'))
            
            table += f"{sequence:<7} {destination:<14} {sent_time:<19} {rtt_str:<9} {status}\n"
        
        return table
