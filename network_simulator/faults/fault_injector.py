"""
Fault injection system for network simulation
"""

import threading
import time
import random
from typing import Dict, List, Optional, Any, Callable
from .fault_types import BaseFault, LinkFault, MTUFault, DeviceFault, FaultType, create_fault
from ..utils.logger import Logger
from ..topology.topology import Topology

class FaultInjector:
    """Main fault injection system for network simulation"""
    
    def __init__(self, topology: Topology):
        self.topology = topology
        self.logger = Logger("FaultInjector")
        
        # Active faults
        self.active_faults: Dict[str, BaseFault] = {}
        self.fault_history: List[BaseFault] = []
        
        # Fault injection settings
        self.automatic_faults_enabled = False
        self.automatic_fault_probability = 0.01  # 1% chance per check
        self.automatic_fault_interval = 30.0  # seconds
        
        # Fault monitoring
        self.fault_monitoring_thread = None
        self.is_monitoring = False
        
        # Fault callbacks
        self.fault_callbacks: Dict[str, List[Callable]] = {
            'fault_injected': [],
            'fault_recovered': [],
            'fault_expired': []
        }
        
        # Start fault monitoring
        self.start_monitoring()
    
    def start_monitoring(self):
        """Start automatic fault monitoring"""
        if not self.is_monitoring:
            self.is_monitoring = True
            self.fault_monitoring_thread = threading.Thread(target=self._fault_monitoring_loop, daemon=True)
            self.fault_monitoring_thread.start()
            self.logger.info("Fault monitoring started")
    
    def stop_monitoring(self):
        """Stop automatic fault monitoring"""
        self.is_monitoring = False
        if self.fault_monitoring_thread and self.fault_monitoring_thread.is_alive():
            self.fault_monitoring_thread.join(timeout=5.0)
        self.logger.info("Fault monitoring stopped")
    
    def _fault_monitoring_loop(self):
        """Main fault monitoring loop"""
        while self.is_monitoring:
            try:
                # Check for expired faults
                self._check_expired_faults()
                
                # Inject automatic faults if enabled
                if self.automatic_faults_enabled:
                    self._check_automatic_faults()
                
                # Wait for next check
                time.sleep(5.0)  # Check every 5 seconds
                
            except Exception as e:
                self.logger.error(f"Error in fault monitoring loop: {str(e)}")
                time.sleep(10.0)  # Wait longer on error
    
    def _check_expired_faults(self):
        """Check for expired faults and remove them"""
        expired_faults = []
        
        for fault_id, fault in self.active_faults.items():
            if not fault.is_active():
                expired_faults.append(fault_id)
                self.fault_history.append(fault)
                
                # Trigger recovery
                self._recover_fault(fault)
                
                # Notify callbacks
                self._notify_callbacks('fault_expired', fault)
        
        # Remove expired faults
        for fault_id in expired_faults:
            del self.active_faults[fault_id]
            self.logger.info(f"Fault {fault_id} expired and removed")
    
    def _check_automatic_faults(self):
        """Check if automatic faults should be injected"""
        if random.random() < self.automatic_fault_probability:
            self._inject_random_fault()
    
    def _inject_random_fault(self):
        """Inject a random fault for testing"""
        # Get random link
        link_stats = self.topology.get_link_statistics()
        if not link_stats:
            return
        
        link_id = random.choice(list(link_stats.keys()))
        link_info = link_stats[link_id]
        source = link_info['source']
        target = link_info['target']
        
        # Random fault type
        fault_types = [
            FaultType.LINK_DOWN,
            FaultType.PACKET_LOSS,
            FaultType.PACKET_DELAY,
            FaultType.BANDWIDTH_LIMIT
        ]
        
        fault_type = random.choice(fault_types)
        
        # Inject fault
        if fault_type == FaultType.LINK_DOWN:
            self.inject_link_fault(source, target, duration=60.0)  # 1 minute
        elif fault_type == FaultType.PACKET_LOSS:
            self.inject_packet_loss(source, target, loss_rate=0.1, duration=120.0)
        elif fault_type == FaultType.PACKET_DELAY:
            self.inject_packet_delay(source, target, delay_ms=100.0, duration=90.0)
        elif fault_type == FaultType.BANDWIDTH_LIMIT:
            self.inject_bandwidth_limit(source, target, bandwidth_mbps=100, duration=150.0)
        
        self.logger.info(f"Random fault injected: {fault_type.value} on {link_id}")
    
    def inject_link_fault(self, source: str, target: str, duration: Optional[float] = None) -> str:
        """Inject a link down fault"""
        fault = create_fault(
            "LINK_DOWN",
            source=source,
            target=target,
            duration=duration
        )
        
        return self._inject_fault(fault)
    
    def inject_link_recovery(self, source: str, target: str) -> str:
        """Inject a link up fault (recovery)"""
        fault = create_fault(
            "LINK_UP",
            source=source,
            target=target
        )
        
        return self._inject_fault(fault)
    
    def inject_mtu_mismatch(self, source: str, target: str, actual_mtu: int, expected_mtu: int, packet_size: int) -> str:
        """Inject an MTU mismatch fault"""
        fault = create_fault(
            "MTU_MISMATCH",
            source=source,
            target=target,
            actual_mtu=actual_mtu,
            expected_mtu=expected_mtu,
            packet_size=packet_size
        )
        
        return self._inject_fault(fault)
    
    def inject_packet_loss(self, source: str, target: str, loss_rate: float, duration: Optional[float] = None) -> str:
        """Inject packet loss fault"""
        fault = create_fault(
            "PACKET_LOSS",
            source=source,
            target=target,
            duration=duration
        )
        
        # Set packet loss rate
        if isinstance(fault, LinkFault):
            fault.packet_loss_rate = loss_rate
        
        return self._inject_fault(fault)
    
    def inject_packet_delay(self, source: str, target: str, delay_ms: float, duration: Optional[float] = None) -> str:
        """Inject packet delay fault"""
        fault = create_fault(
            "PACKET_DELAY",
            source=source,
            target=target,
            duration=duration
        )
        
        # Set delay
        if isinstance(fault, LinkFault):
            fault.delay_ms = delay_ms
        
        return self._inject_fault(fault)
    
    def inject_bandwidth_limit(self, source: str, target: str, bandwidth_mbps: int, duration: Optional[float] = None) -> str:
        """Inject bandwidth limitation fault"""
        fault = create_fault(
            "BANDWIDTH_LIMIT",
            source=source,
            target=target,
            duration=duration
        )
        
        # Set bandwidth limit
        if isinstance(fault, LinkFault):
            fault.bandwidth_limit = bandwidth_mbps
        
        return self._inject_fault(fault)
    
    def inject_device_fault(self, device_id: str, fault_type: str, duration: Optional[float] = None, **kwargs) -> str:
        """Inject a device fault"""
        fault = create_fault(
            fault_type,
            source=device_id,
            target=device_id,
            duration=duration,
            **kwargs
        )
        
        return self._inject_fault(fault)
    
    def _inject_fault(self, fault: BaseFault) -> str:
        """Internal method to inject a fault"""
        fault_id = fault.fault_id
        
        # Add to active faults
        self.active_faults[fault_id] = fault
        
        # Apply fault to topology
        self._apply_fault(fault)
        
        # Log fault injection
        self.logger.info(f"Fault injected: {fault.description}")
        
        # Notify callbacks
        self._notify_callbacks('fault_injected', fault)
        
        return fault_id
    
    def _apply_fault(self, fault: BaseFault):
        """Apply fault to the network topology"""
        try:
            if fault.fault_type == FaultType.LINK_DOWN:
                # Mark link as down in topology
                self.topology.update_link_status(fault.source, fault.target, "DOWN")
                
            elif fault.fault_type == FaultType.LINK_UP:
                # Mark link as up in topology
                self.topology.update_link_status(fault.source, fault.target, "UP")
                
            elif fault.fault_type == FaultType.MTU_MISMATCH:
                # MTU mismatch affects packet processing, not topology
                pass
                
            elif fault.fault_type == FaultType.DEVICE_DOWN:
                # Device down affects all its links
                self._mark_device_links_down(fault.device_id)
                
            elif fault.fault_type == FaultType.DEVICE_UP:
                # Device up affects all its links
                self._mark_device_links_up(fault.device_id)
                
            elif fault.fault_type == FaultType.INTERFACE_DOWN:
                # Interface down affects specific links
                if hasattr(fault, 'interface'):
                    self._mark_interface_links_down(fault.device_id, fault.interface)
                    
            elif fault.fault_type == FaultType.INTERFACE_UP:
                # Interface up affects specific links
                if hasattr(fault, 'interface'):
                    self._mark_interface_links_up(fault.device_id, fault.interface)
            
        except Exception as e:
            self.logger.error(f"Error applying fault {fault.fault_id}: {str(e)}")
    
    def _mark_device_links_down(self, device_id: str):
        """Mark all links connected to a device as down"""
        link_stats = self.topology.get_link_statistics()
        
        for link_id, link_info in link_stats.items():
            if link_info['source'] == device_id or link_info['target'] == device_id:
                self.topology.update_link_status(link_info['source'], link_info['target'], "DOWN")
    
    def _mark_device_links_up(self, device_id: str):
        """Mark all links connected to a device as up"""
        link_stats = self.topology.get_link_statistics()
        
        for link_id, link_info in link_stats.items():
            if link_info['source'] == device_id or link_info['target'] == device_id:
                self.topology.update_link_status(link_info['source'], link_info['target'], "UP")
    
    def _mark_interface_links_down(self, device_id: str, interface: str):
        """Mark links connected to a specific interface as down"""
        # This is a simplified implementation
        # In a real system, you'd need to know which links connect to which interfaces
        self.logger.debug(f"Interface {interface} on {device_id} marked as down")
    
    def _mark_interface_links_up(self, device_id: str, interface: str):
        """Mark links connected to a specific interface as up"""
        # This is a simplified implementation
        # In a real system, you'd need to know which links connect to which interfaces
        self.logger.debug(f"Interface {interface} on {device_id} marked as up")
    
    def _recover_fault(self, fault: BaseFault):
        """Recover from a fault"""
        try:
            if fault.fault_type == FaultType.LINK_DOWN:
                # Mark link as up
                self.topology.update_link_status(fault.source, fault.target, "UP")
                
            elif fault.fault_type == FaultType.DEVICE_DOWN:
                # Mark device links as up
                self._mark_device_links_up(fault.device_id)
                
            elif fault.fault_type == FaultType.INTERFACE_DOWN:
                # Mark interface links as up
                if hasattr(fault, 'interface'):
                    self._mark_interface_links_up(fault.device_id, fault.interface)
            
            self.logger.info(f"Fault {fault.fault_id} recovered: {fault.description}")
            
        except Exception as e:
            self.logger.error(f"Error recovering from fault {fault.fault_id}: {str(e)}")
    
    def remove_fault(self, fault_id: str) -> bool:
        """Manually remove a fault"""
        if fault_id in self.active_faults:
            fault = self.active_faults[fault_id]
            
            # Recover from fault
            self._recover_fault(fault)
            
            # Remove from active faults
            del self.active_faults[fault_id]
            
            # Add to history
            self.fault_history.append(fault)
            
            self.logger.info(f"Fault {fault_id} manually removed")
            return True
        else:
            self.logger.warning(f"Fault {fault_id} not found")
            return False
    
    def get_active_faults(self) -> Dict[str, BaseFault]:
        """Get all active faults"""
        return self.active_faults.copy()
    
    def get_fault_history(self) -> List[BaseFault]:
        """Get fault history"""
        return self.fault_history.copy()
    
    def get_fault_by_id(self, fault_id: str) -> Optional[BaseFault]:
        """Get a specific fault by ID"""
        return self.active_faults.get(fault_id)
    
    def get_faults_by_type(self, fault_type: FaultType) -> List[BaseFault]:
        """Get all faults of a specific type"""
        return [fault for fault in self.active_faults.values() if fault.fault_type == fault_type]
    
    def get_faults_by_device(self, device_id: str) -> List[BaseFault]:
        """Get all faults affecting a specific device"""
        return [fault for fault in self.active_faults.values() 
                if fault.source == device_id or fault.target == device_id]
    
    def clear_all_faults(self):
        """Clear all active faults"""
        fault_ids = list(self.active_faults.keys())
        
        for fault_id in fault_ids:
            self.remove_fault(fault_id)
        
        self.logger.info(f"All {len(fault_ids)} faults cleared")
    
    def enable_automatic_faults(self, enabled: bool = True, probability: float = 0.01):
        """Enable or disable automatic fault injection"""
        self.automatic_faults_enabled = enabled
        self.automatic_fault_probability = probability
        
        if enabled:
            self.logger.info(f"Automatic fault injection enabled (probability: {probability*100:.1f}%)")
        else:
            self.logger.info("Automatic fault injection disabled")
    
    def set_automatic_fault_interval(self, interval: float):
        """Set the interval for automatic fault checks"""
        self.automatic_fault_interval = interval
        self.logger.info(f"Automatic fault check interval set to {interval} seconds")
    
    def add_fault_callback(self, event: str, callback: Callable):
        """Add a callback for fault events"""
        if event in self.fault_callbacks:
            self.fault_callbacks[event].append(callback)
            self.logger.debug(f"Callback added for event: {event}")
        else:
            self.logger.warning(f"Unknown fault event: {event}")
    
    def remove_fault_callback(self, event: str, callback: Callable):
        """Remove a callback for fault events"""
        if event in self.fault_callbacks and callback in self.fault_callbacks[event]:
            self.fault_callbacks[event].remove(callback)
            self.logger.debug(f"Callback removed for event: {event}")
    
    def _notify_callbacks(self, event: str, fault: BaseFault):
        """Notify all callbacks for a specific event"""
        if event in self.fault_callbacks:
            for callback in self.fault_callbacks[event]:
                try:
                    callback(fault)
                except Exception as e:
                    self.logger.error(f"Error in fault callback: {str(e)}")
    
    def get_fault_statistics(self) -> Dict[str, Any]:
        """Get fault injection statistics"""
        active_faults = len(self.active_faults)
        total_faults = len(self.fault_history) + active_faults
        
        # Count faults by type
        fault_type_counts = {}
        for fault in self.active_faults.values():
            fault_type = fault.fault_type.value
            fault_type_counts[fault_type] = fault_type_counts.get(fault_type, 0) + 1
        
        return {
            'active_faults': active_faults,
            'total_faults_injected': total_faults,
            'faults_by_type': fault_type_counts,
            'automatic_faults_enabled': self.automatic_faults_enabled,
            'automatic_fault_probability': self.automatic_fault_probability,
            'monitoring_active': self.is_monitoring
        }
    
    def show_active_faults(self) -> str:
        """Get formatted display of active faults"""
        if not self.active_faults:
            return "No active faults"
        
        table = "Active Faults:\n"
        table += "ID              Type           Source    Target    Duration    Remaining    Description\n"
        table += "-" * 100 + "\n"
        
        for fault_id, fault in self.active_faults.items():
            duration_str = f"{fault.duration}s" if fault.duration else "Permanent"
            remaining_str = f"{fault.get_remaining_time():.1f}s" if fault.get_remaining_time() is not None else "N/A"
            
            table += f"{fault_id:<15} {fault.fault_type.value:<14} {fault.source:<9} {fault.target:<9} "
            table += f"{duration_str:<11} {remaining_str:<12} {fault.description}\n"
        
        return table
    
    def show_fault_history(self, limit: int = 10) -> str:
        """Get formatted display of fault history"""
        if not self.fault_history:
            return "No fault history"
        
        # Get recent faults
        recent_faults = sorted(self.fault_history, key=lambda x: x.timestamp, reverse=True)[:limit]
        
        table = f"Fault History (Last {len(recent_faults)}):\n"
        table += "ID              Type           Source    Target    Timestamp           Duration    Description\n"
        table += "-" * 110 + "\n"
        
        for fault in recent_faults:
            timestamp_str = time.strftime("%H:%M:%S", time.localtime(fault.timestamp))
            duration_str = f"{fault.duration}s" if fault.duration else "Permanent"
            
            table += f"{fault.fault_id:<15} {fault.fault_type.value:<14} {fault.source:<9} {fault.target:<9} "
            table += f"{timestamp_str:<19} {duration_str:<11} {fault.description}\n"
        
        return table
