# Network Simulation & Fault Injection Tool

A comprehensive Python-based network simulation framework for testing network protocols, fault tolerance, and network behavior under various failure conditions.

## Features

### 🏗️ **Architecture**
- **Multi-threaded simulation**: Each network device runs in its own thread
- **Inter-process communication**: Devices communicate using packet queues
- **Modular design**: Clean separation of concerns with extensible components
- **Real-time logging**: Comprehensive logging system with colored output

### 🌐 **Network Simulation (Day-1)**
- **Device boot-up simulation**: ARP broadcast, neighbor discovery, OSPF hello exchange
- **Protocol support**: ARP, OSPF, ICMP, and custom data packets
- **Routing tables**: Dynamic routing table management and updates
- **Neighbor discovery**: Automatic neighbor detection and adjacency establishment

### ⚡ **Fault Injection (Day-2)**
- **Link failures**: Bring links up/down with configurable duration
- **MTU mismatches**: Simulate packet size issues
- **Packet loss/delay**: Configurable packet loss rates and delays
- **Bandwidth limitations**: Simulate bandwidth constraints
- **Device failures**: Bring entire devices or interfaces down
- **Automatic fault injection**: Random fault generation for stress testing

### 📊 **Monitoring & Visualization**
- **Real-time statistics**: Packet counts, device status, fault tracking
- **Topology visualization**: Network graph visualization using matplotlib
- **Comprehensive logging**: Per-device logs with different verbosity levels
- **Status monitoring**: Device health, link status, and fault status

## Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Dependencies
- `networkx`: Graph-based topology management
- `matplotlib`: Network visualization
- `pyvis`: Interactive network visualization
- `colorama`: Cross-platform colored terminal output
- `rich`: Enhanced terminal formatting
- `psutil`: System resource monitoring

## Quick Start

### 1. Run the Simulation Tool
```bash
python main.py
```

### 2. Load a Topology
Choose option `1` from the main menu:
- Use default topology (3 routers + 2 switches + endpoints)
- Load from JSON file (use `sample_topology.json`)
- Create custom topology

### 3. Start Simulation
Choose option `2` to start the network simulation. Devices will:
- Boot up and initialize
- Send ARP broadcasts for neighbor discovery
- Establish OSPF adjacencies (routers)
- Learn MAC addresses (switches)

### 4. Inject Faults
Choose option `5` to inject various types of faults:
- **LINK_DOWN**: Bring a link down
- **MTU_MISMATCH**: Create MTU configuration issues
- **PACKET_LOSS**: Simulate packet loss
- **PACKET_DELAY**: Add network delays

### 5. Monitor Results
Use options `7`, `8`, and `9` to monitor:
- Overall simulation status
- Individual device status
- Active faults and their impact

## Usage Examples

### Basic Network Simulation
```python
from network_simulator import NetworkSimulator
from network_simulator.utils.config import DEFAULT_TOPOLOGY_CONFIG

# Create simulator
simulator = NetworkSimulator()

# Load default topology
simulator.load_topology(DEFAULT_TOPOLOGY_CONFIG)

# Start simulation
simulator.start_simulation()

# Wait for devices to boot
import time
time.sleep(5)

# Check status
print(simulator.get_simulation_status())
```

### Fault Injection
```python
# Inject a link failure
fault_id = simulator.inject_fault(
    "LINK_DOWN", 
    source="R1", 
    target="S1", 
    duration=60.0  # 60 seconds
)

# Inject packet loss
fault_id = simulator.inject_fault(
    "PACKET_LOSS",
    source="R1",
    target="S1",
    loss_rate=0.1,  # 10% packet loss
    duration=120.0  # 2 minutes
)

# Check fault status
print(simulator.show_fault_status())
```

### Device Interaction
```python
# Get a specific device
router = simulator.get_device("R1")

# Check OSPF neighbors
neighbors = router.get_ospf_neighbors()

# Send ping from endpoint
endpoint = simulator.get_device("H1")
endpoint.send_ping("H2", count=5)
```

## Topology Configuration

### JSON Format
Topologies are defined in JSON format with the following structure:

```json
{
  "topology_name": "My Network",
  "devices": [
    {
      "device_id": "R1",
      "device_type": "router",
      "ip_address": "192.168.1.1",
      "mac_address": "00:11:22:33:44:01",
      "interfaces": ["eth0", "eth1"],
      "mtu": 1500,
      "ospf_area": "0.0.0.0",
      "ospf_priority": 1
    }
  ],
  "links": [
    {
      "source": "R1",
      "target": "S1",
      "bandwidth": 1000,
      "delay": 1.0
    }
  ]
}
```

### Device Types
- **Router**: OSPF routing, ARP handling, packet forwarding
- **Switch**: MAC address learning, packet flooding, VLAN support
- **Endpoint**: Host/server with services, ping capabilities

## Fault Types

### Link Faults
- `LINK_DOWN`/`LINK_UP`: Bring links down or up
- `PACKET_LOSS`: Simulate packet loss with configurable rate
- `PACKET_DELAY`: Add network delays
- `BANDWIDTH_LIMIT`: Limit link bandwidth

### Device Faults
- `DEVICE_DOWN`/`DEVICE_UP`: Bring entire devices down
- `INTERFACE_DOWN`/`INTERFACE_UP`: Bring specific interfaces down
- `PACKET_CORRUPTION`: Simulate packet corruption

### Configuration Faults
- `MTU_MISMATCH`: MTU configuration issues

## CLI Commands

### Main Menu Options
1. **Load Topology**: Load network configuration
2. **Start Simulation**: Begin network simulation
3. **Stop Simulation**: Stop the simulation
4. **Pause/Resume**: Pause or resume simulation
5. **Inject Fault**: Inject various types of faults
6. **Remove Fault**: Remove specific faults
7. **Show Status**: Display simulation status
8. **Show Device Status**: Display device information
9. **Show Fault Status**: Display active faults
10. **Visualize Topology**: Show network graph
11. **Save Topology**: Save current topology
12. **Configure Automatic Faults**: Enable random fault injection
13. **Clear All Faults**: Remove all active faults
14. **Device Commands**: Interact with specific devices
15. **Show Logs**: Display log files

### Device Commands
- **Routers**: Show OSPF neighbors, routing tables, ARP cache
- **Switches**: Show MAC address table, interfaces, clear MAC table
- **Endpoints**: Show services, ping history, send ping

## Logging

### Log Files
Logs are stored in the `logs/` directory:
- `NetworkSimulator.log`: Main simulator logs
- `TopologyManager.log`: Topology management logs
- `FaultInjector.log`: Fault injection logs
- `{DeviceID}.log`: Per-device logs

### Log Levels
- **INFO**: General information and status updates
- **WARNING**: Non-critical issues
- **ERROR**: Critical errors and failures
- **DEBUG**: Detailed debugging information

## Architecture Details

### Core Components
```
network_simulator/
├── __init__.py              # Package initialization
├── simulator.py             # Main simulator orchestrator
├── topology/                # Topology management
│   ├── __init__.py
│   ├── topology.py          # Main topology class
│   └── graph_manager.py     # NetworkX graph management
├── devices/                 # Network device implementations
│   ├── __init__.py
│   ├── base_device.py       # Abstract base device
│   ├── router.py            # Router with OSPF
│   ├── switch.py            # Switch with MAC learning
│   └── endpoint.py          # Host/server endpoints
├── faults/                  # Fault injection system
│   ├── __init__.py
│   ├── fault_injector.py    # Main fault injector
│   └── fault_types.py       # Fault type definitions
└── utils/                   # Utility functions
    ├── __init__.py
    ├── logger.py            # Logging system
    ├── packet.py            # Packet classes
    └── config.py            # Configuration management
```

### Threading Model
- **Main Thread**: CLI interface and user interaction
- **Simulation Thread**: Main simulation loop and coordination
- **Device Threads**: Individual device processing (one per device)
- **Fault Monitor Thread**: Automatic fault injection and monitoring

### Communication Model
- **Packet Queues**: Each device has incoming/outgoing packet queues
- **Event-Driven**: Devices respond to packet arrivals and timers
- **Protocol Handlers**: Each packet type has dedicated handlers

## Performance Considerations

### Scalability
- **Device Count**: Tested with up to 50 devices
- **Link Count**: Tested with up to 100 links
- **Packet Rate**: Limited by Python threading performance

### Optimization Tips
- Use appropriate log levels (DEBUG can be slow)
- Limit automatic fault injection frequency
- Monitor memory usage with large topologies
- Use temporary faults instead of permanent ones when possible

## Troubleshooting

### Common Issues
1. **Import Errors**: Ensure all dependencies are installed
2. **Visualization Issues**: Check matplotlib backend configuration
3. **Performance Issues**: Reduce log verbosity and fault frequency
4. **Memory Issues**: Monitor device count and packet queues

### Debug Mode
Enable debug logging for detailed troubleshooting:
```python
# In the logger configuration
log_level = "DEBUG"
```

## Contributing

### Development Setup
1. Clone the repository
2. Install development dependencies
3. Run tests (when implemented)
4. Follow PEP 8 coding standards

### Adding New Features
1. **Device Types**: Extend `BaseDevice` class
2. **Protocols**: Add new packet types and handlers
3. **Fault Types**: Extend fault type system
4. **Visualization**: Add new visualization options

## License

This project is open source. Please check the license file for details.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review log files for error details
3. Create an issue with detailed information
4. Include topology configuration and error logs

## Future Enhancements

### Planned Features
- **Web Interface**: Web-based management and monitoring
- **Real-time Metrics**: Prometheus/Grafana integration
- **Network Emulation**: Integration with real network tools
- **Advanced Protocols**: BGP, MPLS, VLAN support
- **Performance Testing**: Automated performance benchmarks
- **Configuration Management**: Ansible/Chef integration

### Roadmap
- **v1.1**: Enhanced protocol support
- **v1.2**: Web interface and API
- **v1.3**: Advanced fault injection
- **v2.0**: Real network integration

---

**Happy Network Simulating! 🚀**
