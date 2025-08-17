"""
Network Simulation & Fault Injection Tool
A modular Python-based network simulation framework
"""

__version__ = "1.0.0"
__author__ = "Network Simulation Team"

from .simulator import NetworkSimulator
from .topology import Topology
from .devices import Router, Switch, Endpoint
from .faults import FaultInjector

__all__ = [
    'NetworkSimulator',
    'Topology', 
    'Router',
    'Switch',
    'Endpoint',
    'FaultInjector'
]
