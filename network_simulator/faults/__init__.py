"""
Fault injection system for network simulation
"""

from .fault_injector import FaultInjector
from .fault_types import FaultType, LinkFault, MTUFault, DeviceFault

__all__ = ['FaultInjector', 'FaultType', 'LinkFault', 'MTUFault', 'DeviceFault']
