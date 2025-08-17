"""
Switch device class for network simulation
"""

import time
from typing import Dict, List, Optional, Any
from .base_device import BaseDevice
from ..utils.packet import Packet, PacketType, ARPPacket, ICMPPacket
from ..utils.config import DeviceConfig

class Switch(BaseDevice):
    """Switch device with MAC address learning and packet forwarding"""
    
    def __init__(self, device_config: DeviceConfig):
        super().__init__(device_config)
        
        # Switch-specific attributes
        self.mac_address_table = {}  # MAC -> Interface mapping
        self.interface_status = {}  # Interface -> Status mapping
        self.vlan_config = {}  # Interface -> VLAN mapping
        
        # Initialize interface status
        for interface in self.interfaces:
            self.interface_status[interface] = "UP"
            self.vlan_config[interface] = 1  # Default VLAN 1
        
        # Switch statistics
        self.switch_stats = {
            'mac_table_entries': 0,
            'broadcasts_forwarded': 0,
            'unicasts_forwarded': 0,
            'unknown_destinations': 0
        }
    
    def _send_boot_discovery(self):
        """Send initial discovery packets on boot"""
        super()._send_boot_discovery()
        
        # Switches don't send OSPF hello packets
        # They just learn MAC addresses from traffic
    
    def _handle_arp_request(self, packet: Packet):
        """Handle ARP request packet"""
        if packet.packet_type == PacketType.ARP_REQUEST:
            # Learn source MAC address
            self._learn_mac_address(packet.source, packet.payload.get('source_mac', 'unknown'))
            
            # Flood ARP request to all interfaces except source
            self._flood_packet(packet, exclude_source=True)
            
            self.logger.debug(f"ARP request flooded from {packet.source}")
    
    def _handle_arp_reply(self, packet: Packet):
        """Handle ARP reply packet"""
        if packet.packet_type == PacketType.ARP_REPLY:
            # Learn source MAC address
            self._learn_mac_address(packet.source, packet.payload.get('source_mac', 'unknown'))
            
            # Forward ARP reply to destination if known
            target_ip = packet.payload.get('target_ip')
            target_mac = self._get_mac_for_ip(target_ip)
            
            if target_mac:
                # Forward to specific interface
                self._forward_packet(packet, target_mac)
                self.logger.debug(f"ARP reply forwarded to {target_mac}")
            else:
                # Flood if destination unknown
                self._flood_packet(packet, exclude_source=True)
                self.logger.debug(f"ARP reply flooded (destination unknown)")
    
    def _handle_icmp_ping(self, packet: Packet):
        """Handle ICMP ping packet"""
        if packet.packet_type == PacketType.ICMP_PING:
            # Learn source MAC address
            self._learn_mac_address(packet.source, packet.payload.get('source_mac', 'unknown'))
            
            # Forward ICMP ping to destination
            self._forward_packet_by_destination(packet)
    
    def _handle_icmp_reply(self, packet: Packet):
        """Handle ICMP reply packet"""
        if packet.packet_type == PacketType.ICMP_REPLY:
            # Learn source MAC address
            self._learn_mac_address(packet.source, packet.payload.get('source_mac', 'unknown'))
            
            # Forward ICMP reply to destination
            self._forward_packet_by_destination(packet)
    
    def _handle_data_packet(self, packet: Packet):
        """Handle data packet"""
        if packet.packet_type == PacketType.DATA:
            # Learn source MAC address
            self._learn_mac_address(packet.source, packet.payload.get('source_mac', 'unknown'))
            
            # Forward data packet to destination
            self._forward_packet_by_destination(packet)
    
    def _learn_mac_address(self, device_id: str, mac_address: str):
        """Learn MAC address and associate with interface"""
        if mac_address != 'unknown':
            # Find which interface this device is connected to
            # For simulation, we'll assume it's the first interface
            interface = self.interfaces[0] if self.interfaces else 'eth0'
            
            self.mac_address_table[mac_address] = {
                'interface': interface,
                'device_id': device_id,
                'timestamp': time.time(),
                'vlan': self.vlan_config.get(interface, 1)
            }
            
            self.switch_stats['mac_table_entries'] = len(self.mac_address_table)
            self.logger.debug(f"MAC address learned: {mac_address} -> {interface}")
    
    def _get_mac_for_ip(self, ip_address: str) -> Optional[str]:
        """Get MAC address for IP address from ARP cache"""
        # This is a simplified implementation
        # In a real switch, this would require ARP snooping or similar
        return None
    
    def _forward_packet_by_destination(self, packet: Packet):
        """Forward packet based on destination"""
        destination = packet.destination
        
        # Check if destination is in MAC address table
        if destination in self.mac_address_table:
            # Unicast forwarding
            self._forward_packet(packet, destination)
            self.switch_stats['unicasts_forwarded'] += 1
            self.logger.debug(f"Packet forwarded to {destination}")
        else:
            # Unknown destination - flood to all interfaces
            self._flood_packet(packet, exclude_source=True)
            self.switch_stats['unknown_destinations'] += 1
            self.logger.debug(f"Packet flooded (unknown destination: {destination})")
    
    def _forward_packet(self, packet: Packet, destination: str):
        """Forward packet to specific destination"""
        if destination in self.mac_address_table:
            dest_info = self.mac_address_table[destination]
            interface = dest_info['interface']
            
            # Check if interface is up
            if self.interface_status.get(interface, "DOWN") == "UP":
                # Forward packet to interface
                self.logger.debug(f"Packet forwarded to {destination} via {interface}")
                # In a real implementation, this would send to the specific interface
            else:
                self.logger.warning(f"Interface {interface} is down, dropping packet to {destination}")
                self.stats['packets_dropped'] += 1
        else:
            self.logger.warning(f"Destination {destination} not in MAC table")
            self.stats['packets_dropped'] += 1
    
    def _flood_packet(self, packet: Packet, exclude_source: bool = False):
        """Flood packet to all interfaces"""
        for interface in self.interfaces:
            if self.interface_status.get(interface, "DOWN") == "UP":
                # Don't flood back to source interface if requested
                if exclude_source and hasattr(packet, 'source_interface'):
                    if packet.source_interface == interface:
                        continue
                
                # Flood packet to interface
                self.logger.debug(f"Packet flooded to {interface}")
                self.switch_stats['broadcasts_forwarded'] += 1
    
    def set_interface_status(self, interface: str, status: str):
        """Set interface status (UP/DOWN)"""
        if interface in self.interfaces:
            old_status = self.interface_status.get(interface, "DOWN")
            self.interface_status[interface] = status
            
            if old_status != status:
                self.logger.info(f"Interface {interface} status changed: {old_status} -> {status}")
                
                # If interface went down, remove associated MAC addresses
                if status == "DOWN":
                    self._remove_interface_mac_addresses(interface)
        else:
            self.logger.warning(f"Interface {interface} not found")
    
    def _remove_interface_mac_addresses(self, interface: str):
        """Remove MAC addresses associated with a down interface"""
        macs_to_remove = []
        for mac, info in self.mac_address_table.items():
            if info['interface'] == interface:
                macs_to_remove.append(mac)
        
        for mac in macs_to_remove:
            del self.mac_address_table[mac]
        
        self.switch_stats['mac_table_entries'] = len(self.mac_address_table)
        self.logger.info(f"Removed {len(macs_to_remove)} MAC addresses for interface {interface}")
    
    def set_vlan_config(self, interface: str, vlan: int):
        """Set VLAN configuration for interface"""
        if interface in self.interfaces:
            old_vlan = self.vlan_config.get(interface, 1)
            self.vlan_config[interface] = vlan
            
            if old_vlan != vlan:
                self.logger.info(f"Interface {interface} VLAN changed: {old_vlan} -> {vlan}")
                
                # Update VLAN for existing MAC addresses on this interface
                for mac, info in self.mac_address_table.items():
                    if info['interface'] == interface:
                        info['vlan'] = vlan
        else:
            self.logger.warning(f"Interface {interface} not found")
    
    def get_mac_address_table(self) -> Dict[str, Dict[str, Any]]:
        """Get MAC address table"""
        return self.mac_address_table.copy()
    
    def get_interface_status(self) -> Dict[str, str]:
        """Get interface status"""
        return self.interface_status.copy()
    
    def get_vlan_config(self) -> Dict[str, int]:
        """Get VLAN configuration"""
        return self.vlan_config.copy()
    
    def clear_mac_address_table(self):
        """Clear MAC address table"""
        self.mac_address_table.clear()
        self.switch_stats['mac_table_entries'] = 0
        self.logger.info("MAC address table cleared")
    
    def get_switch_statistics(self) -> Dict[str, Any]:
        """Get switch-specific statistics"""
        return self.switch_stats.copy()
    
    def get_comprehensive_statistics(self) -> Dict[str, Any]:
        """Get comprehensive device statistics including switch info"""
        stats = self.get_statistics()
        stats.update(self.get_switch_statistics())
        stats['mac_table_entries'] = len(self.mac_address_table)
        stats['interface_count'] = len(self.interfaces)
        stats['up_interfaces'] = sum(1 for status in self.interface_status.values() if status == "UP")
        return stats
    
    def show_mac_address_table(self) -> str:
        """Get formatted MAC address table"""
        if not self.mac_address_table:
            return "MAC Address Table is empty"
        
        table = "MAC Address Table:\n"
        table += "MAC Address         Interface    Device ID    VLAN    Age\n"
        table += "-" * 60 + "\n"
        
        current_time = time.time()
        for mac, info in self.mac_address_table.items():
            age = int(current_time - info['timestamp'])
            table += f"{mac:<18} {info['interface']:<12} {info['device_id']:<12} {info['vlan']:<7} {age}s\n"
        
        return table
    
    def show_interfaces(self) -> str:
        """Get formatted interface information"""
        table = "Interface Information:\n"
        table += "Interface    Status    VLAN    Description\n"
        table += "-" * 45 + "\n"
        
        for interface in self.interfaces:
            status = self.interface_status.get(interface, "DOWN")
            vlan = self.vlan_config.get(interface, 1)
            description = f"Interface {interface}"
            
            table += f"{interface:<12} {status:<9} {vlan:<7} {description}\n"
        
        return table
