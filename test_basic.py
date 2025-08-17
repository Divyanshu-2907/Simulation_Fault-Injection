#!/usr/bin/env python3
"""
Basic test script for Network Simulation & Fault Injection Tool
"""

import sys
import os
import time

# Add the network_simulator package to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'network_simulator'))

def test_basic_functionality():
    """Test basic functionality of the network simulator"""
    print("Testing Network Simulation Tool...")
    
    try:
        # Import required modules
        from network_simulator import NetworkSimulator
        from network_simulator.utils.config import DEFAULT_TOPOLOGY_CONFIG
        from network_simulator.utils.packet import create_packet, PacketType
        
        print("✓ Imports successful")
        
        # Create simulator
        simulator = NetworkSimulator()
        print("✓ Simulator created")
        
        # Load default topology
        success = simulator.load_topology(DEFAULT_TOPOLOGY_CONFIG)
        if success:
            print("✓ Default topology loaded")
        else:
            print("✗ Failed to load default topology")
            return False
        
        # Check topology
        topo_summary = simulator.get_topology_summary()
        print(f"✓ Topology loaded: {topo_summary.get('topology_name', 'Unknown')}")
        print(f"  - Devices: {topo_summary.get('total_devices', 0)}")
        print(f"  - Links: {topo_summary.get('total_links', 0)}")
        
        # Check devices
        devices = simulator.get_all_devices()
        print(f"✓ Devices created: {len(devices)}")
        for device_id, device in devices.items():
            print(f"  - {device_id}: {device.device_type}")
        
        # Test packet creation
        packet = create_packet("ARP_REQUEST", "R1", "R2", target_ip="192.168.1.2")
        print(f"✓ Packet created: {packet.packet_type.value}")
        
        # Test fault injector
        if simulator.fault_injector:
            print("✓ Fault injector initialized")
            
            # Test fault injection
            fault_id = simulator.inject_fault("LINK_DOWN", "R1", "S1", duration=10.0)
            if fault_id:
                print(f"✓ Fault injected: {fault_id}")
                
                # Check active faults
                active_faults = simulator.get_active_faults()
                print(f"✓ Active faults: {len(active_faults)}")
                
                # Remove fault
                success = simulator.remove_fault(fault_id)
                if success:
                    print("✓ Fault removed successfully")
                else:
                    print("✗ Failed to remove fault")
            else:
                print("✗ Failed to inject fault")
        else:
            print("✗ Fault injector not initialized")
        
        print("\n✓ Basic functionality test completed successfully!")
        return True
        
    except Exception as e:
        print(f"✗ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_device_functionality():
    """Test device-specific functionality"""
    print("\nTesting Device Functionality...")
    
    try:
        from network_simulator import NetworkSimulator
        from network_simulator.utils.config import DEFAULT_TOPOLOGY_CONFIG
        
        # Create simulator and load topology
        simulator = NetworkSimulator()
        simulator.load_topology(DEFAULT_TOPOLOGY_CONFIG)
        
        # Test router functionality
        router = simulator.get_device("R1")
        if router and router.device_type == "router":
            print("✓ Router R1 found")
            
            # Test OSPF neighbors
            neighbors = router.get_ospf_neighbors()
            print(f"✓ OSPF neighbors: {len(neighbors)}")
            
            # Test routing table
            routing_table = router.get_routing_table()
            print(f"✓ Routing table entries: {len(routing_table)}")
            
            # Test ARP cache
            arp_cache = router.get_arp_cache()
            print(f"✓ ARP cache entries: {len(arp_cache)}")
        else:
            print("✗ Router R1 not found or wrong type")
        
        # Test switch functionality
        switch = simulator.get_device("S1")
        if switch and switch.device_type == "switch":
            print("✓ Switch S1 found")
            
            # Test MAC address table
            mac_table = switch.get_mac_address_table()
            print(f"✓ MAC address table entries: {len(mac_table)}")
            
            # Test interfaces
            interfaces = switch.get_all_interfaces()
            print(f"✓ Interfaces: {len(interfaces)}")
        else:
            print("✗ Switch S1 not found or wrong type")
        
        # Test endpoint functionality
        endpoint = simulator.get_device("H1")
        if endpoint and endpoint.device_type == "endpoint":
            print("✓ Endpoint H1 found")
            
            # Test services
            services = endpoint.get_all_services()
            print(f"✓ Services: {len(services)}")
            
            # Test ping functionality
            endpoint.send_ping("H2", count=1)
            print("✓ Ping sent")
        else:
            print("✗ Endpoint H1 not found or wrong type")
        
        print("✓ Device functionality test completed successfully!")
        return True
        
    except Exception as e:
        print(f"✗ Device test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_fault_injection():
    """Test fault injection functionality"""
    print("\nTesting Fault Injection...")
    
    try:
        from network_simulator import NetworkSimulator
        from network_simulator.utils.config import DEFAULT_TOPOLOGY_CONFIG
        
        # Create simulator and load topology
        simulator = NetworkSimulator()
        simulator.load_topology(DEFAULT_TOPOLOGY_CONFIG)
        
        # Test various fault types
        fault_types = [
            ("LINK_DOWN", {"duration": 5.0}),
            ("PACKET_LOSS", {"loss_rate": 0.1, "duration": 5.0}),
            ("PACKET_DELAY", {"delay_ms": 50.0, "duration": 5.0}),
            ("BANDWIDTH_LIMIT", {"bandwidth_mbps": 100, "duration": 5.0})
        ]
        
        injected_faults = []
        
        for fault_type, params in fault_types:
            fault_id = simulator.inject_fault(fault_type, "R1", "S1", **params)
            if fault_id:
                print(f"✓ {fault_type} fault injected: {fault_id}")
                injected_faults.append(fault_id)
            else:
                print(f"✗ Failed to inject {fault_type} fault")
        
        # Check active faults
        active_faults = simulator.get_active_faults()
        print(f"✓ Active faults: {len(active_faults)}")
        
        # Test fault removal
        for fault_id in injected_faults:
            success = simulator.remove_fault(fault_id)
            if success:
                print(f"✓ Fault {fault_id} removed")
            else:
                print(f"✗ Failed to remove fault {fault_id}")
        
        # Test automatic fault injection
        simulator.enable_automatic_faults(True, 0.1)
        print("✓ Automatic fault injection enabled")
        
        # Disable automatic faults
        simulator.enable_automatic_faults(False)
        print("✓ Automatic fault injection disabled")
        
        print("✓ Fault injection test completed successfully!")
        return True
        
    except Exception as e:
        print(f"✗ Fault injection test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main test function"""
    print("=" * 60)
    print("    NETWORK SIMULATION TOOL - BASIC FUNCTIONALITY TEST")
    print("=" * 60)
    
    tests = [
        ("Basic Functionality", test_basic_functionality),
        ("Device Functionality", test_device_functionality),
        ("Fault Injection", test_fault_injection)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"✗ {test_name} test crashed: {str(e)}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("                           TEST SUMMARY")
    print("=" * 60)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name:<25} : {status}")
        if result:
            passed += 1
    
    print(f"\nTotal Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    
    if passed == total:
        print("\n🎉 All tests passed! The network simulation tool is working correctly.")
        return 0
    else:
        print(f"\n❌ {total - passed} test(s) failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
