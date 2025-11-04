"""
btda_fsi_examples.py

Examples for generating BTDA packets for various FSI observation scenarios.
"""

from main import (
    BTDAConfig,
    BTDAPacketGenerator,
    BTDAUnit,
    ObservationMode,
    print_apid_table,
    get_apid_info
)


def example_mission_sequence():
    """Example: Simulate a complete mission sequence."""
    print("\n" + "="*90)
    print("MISSION SEQUENCE SIMULATION")
    print("="*90)
    print("\nSimulating a typical observation sequence:")
    print("1. Earth Observation (10 seconds)")
    print("2. Black Body Calibration (5 seconds)")
    print("3. Deep Space Calibration (5 seconds)")
    print("4. Earth Observation (10 seconds)")
    
    sequence = [
        (BTDAUnit.BTDA1, ObservationMode.EARTH_OBSERVATION, 100, "Main observation"),
        (BTDAUnit.BTDA1, ObservationMode.BLACKBODY_CALIBRATION, 50, "BB calibration"),
        (BTDAUnit.BTDA1, ObservationMode.DEEPSPACE_CALIBRATION, 50, "DS calibration"),
        (BTDAUnit.BTDA1, ObservationMode.EARTH_OBSERVATION, 100, "Continue observation")
    ]
    
    all_packets = []
    seq_count = 1055
    
    for btda_unit, obs_mode, packet_count, description in sequence:
        print(f"\n{description}:")
        print(f"  Mode: {obs_mode.name}")
        
        config = BTDAConfig(
            btda_unit=btda_unit,
            observation_mode=obs_mode,
            sequence_count_start=seq_count,
            packet_count=packet_count,
            samples_per_packet=650
        )
        
        generator = BTDAPacketGenerator(config)
        packets = generator.generate_packets()
        all_packets.extend(packets)
        
        stats = generator.get_packet_statistics()
        print(f"  APID: {config.apid}")
        print(f"  Packets: {packet_count}")
        print(f"  Duration: ~{packet_count * 0.1:.1f}s")
        print(f"  Data: {stats['total_kb']:.2f} KB")
        
        seq_count += packet_count
    
    # Save complete sequence
    with open('btda_mission_sequence.bin', 'wb') as f:
        for packet in all_packets:
            f.write(packet)
    
    total_size = sum(len(p) for p in all_packets) / 1024
    print(f"\nTotal Mission Sequence:")
    print(f"  Total packets: {len(all_packets)}")
    print(f"  Total duration: ~{len(all_packets) * 0.1:.1f}s")
    print(f"  Total data: {total_size:.2f} KB")
    print(f"  Saved to: btda_mission_sequence.bin")


def example_dual_btda_operation():
    """Example: Simultaneous operation of both BTDAs."""
    print("\n" + "="*90)
    print("DUAL BTDA OPERATION")
    print("="*90)
    print("\nSimulating simultaneous operation of BTDA1 and BTDA2")
    
    # BTDA1 performing Earth observation
    config_btda1 = BTDAConfig(
        btda_unit=BTDAUnit.BTDA1,
        observation_mode=ObservationMode.EARTH_OBSERVATION,
        packet_count=100,
        samples_per_packet=650,
        hk_temp_det=2500,
        hk_temp_fee=2600
    )
    
    # BTDA2 performing Moon calibration
    config_btda2 = BTDAConfig(
        btda_unit=BTDAUnit.BTDA2,
        observation_mode=ObservationMode.MOON_CALIBRATION,
        packet_count=100,
        samples_per_packet=650,
        hk_temp_det=2550,
        hk_temp_fee=2650
    )
    
    print(f"\nBTDA1 Configuration:")
    print(f"  {config_btda1.get_description()}")
    print(f"  APID: {config_btda1.apid} (0x{config_btda1.apid:03X})")
    
    print(f"\nBTDA2 Configuration:")
    print(f"  {config_btda2.get_description()}")
    print(f"  APID: {config_btda2.apid} (0x{config_btda2.apid:03X})")
    
    # Generate packets
    gen1 = BTDAPacketGenerator(config_btda1)
    packets1 = gen1.generate_packets()
    gen1.save_packets('btda1_earth_obs_dual.bin')
    
    gen2 = BTDAPacketGenerator(config_btda2)
    packets2 = gen2.generate_packets()
    gen2.save_packets('btda2_moon_cal_dual.bin')
    
    # Interleave packets (simulating simultaneous operation)
    interleaved_packets = []
    for p1, p2 in zip(packets1, packets2):
        interleaved_packets.append(p1)
        interleaved_packets.append(p2)
    
    with open('btda_dual_interleaved.bin', 'wb') as f:
        for packet in interleaved_packets:
            f.write(packet)
    
    stats1 = gen1.get_packet_statistics()
    stats2 = gen2.get_packet_statistics()
    
    print(f"\nResults:")
    print(f"  BTDA1 packets: {stats1['packet_count']}, Size: {stats1['total_kb']:.2f} KB")
    print(f"  BTDA2 packets: {stats2['packet_count']}, Size: {stats2['total_kb']:.2f} KB")
    print(f"  Combined size: {stats1['total_kb'] + stats2['total_kb']:.2f} KB")
    print(f"  Files created:")
    print(f"    - btda1_earth_obs_dual.bin")
    print(f"    - btda2_moon_cal_dual.bin")
    print(f"    - btda_dual_interleaved.bin (time-multiplexed)")


def example_calibration_cycle():
    """Example: Complete calibration cycle for one BTDA."""
    print("\n" + "="*90)
    print("CALIBRATION CYCLE")
    print("="*90)
    print("\nPerforming complete calibration cycle for BTDA1:")
    
    calibration_modes = [
        (ObservationMode.BLACKBODY_CALIBRATION, 30, "Black Body Calibration"),
        (ObservationMode.DEEPSPACE_CALIBRATION, 30, "Deep Space Calibration"),
        (ObservationMode.EXTENDED_BLACKBODY, 20, "Extended Black Body"),
        (ObservationMode.EXTENDED_DEEPSPACE, 20, "Extended Deep Space"),
    ]
    
    all_packets = []
    seq_count = 0
    
    for obs_mode, packet_count, description in calibration_modes:
        print(f"\n{description}:")
        
        config = BTDAConfig(
            btda_unit=BTDAUnit.BTDA1,
            observation_mode=obs_mode,
            sequence_count_start=seq_count,
            packet_count=packet_count,
            samples_per_packet=650
        )
        
        apid_info = get_apid_info(BTDAUnit.BTDA1, obs_mode)
        print(f"  APID: {apid_info['apid']} (PID: 0x{apid_info['pid']:02X})")
        print(f"  Packets: {packet_count}")
        print(f"  Duration: ~{packet_count * 0.1:.1f}s")
        
        generator = BTDAPacketGenerator(config)
        packets = generator.generate_packets()
        all_packets.extend(packets)
        
        # Save individual calibration file
        filename = f"btda1_cal_{obs_mode.name.lower()}.bin"
        generator.save_packets(filename)
        
        seq_count += packet_count
    
    # Save complete calibration cycle
    with open('btda1_calibration_cycle.bin', 'wb') as f:
        for packet in all_packets:
            f.write(packet)
    
    total_size = sum(len(p) for p in all_packets) / 1024
    print(f"\nCalibration Cycle Summary:")
    print(f"  Total packets: {len(all_packets)}")
    print(f"  Total duration: ~{len(all_packets) * 0.1:.1f}s")
    print(f"  Total data: {total_size:.2f} KB")
    print(f"  Complete cycle saved to: btda1_calibration_cycle.bin")


def example_variable_sample_rates_per_mode():
    """Example: Different sample rates for different observation modes."""
    print("\n" + "="*90)
    print("VARIABLE SAMPLE RATES PER MODE")
    print("="*90)
    
    configs = [
        (ObservationMode.EARTH_OBSERVATION, 650, "Standard rate"),
        (ObservationMode.BLACKBODY_CALIBRATION, 1000, "High rate for calibration"),
        (ObservationMode.MOON_CALIBRATION, 1300, "Maximum rate for Moon"),
    ]
    
    for obs_mode, samples, description in configs:
        print(f"\n{obs_mode.name} - {description}:")
        
        config = BTDAConfig(
            btda_unit=BTDAUnit.BTDA1,
            observation_mode=obs_mode,
            packet_count=10,
            samples_per_packet=samples
        )
        
        generator = BTDAPacketGenerator(config)
        generator.generate_packets()
        
        stats = generator.get_packet_statistics()
        
        print(f"  APID: {config.apid}")
        print(f"  Samples per packet: {samples}")
        print(f"  User data size: {config.calculate_user_data_length()} bytes")
        print(f"  Total packet size: {stats['avg_bytes_per_packet']:.0f} bytes")
        print(f"  Packet rate: ~{10000 / samples:.1f} packets/s")
        
        filename = f"btda1_{obs_mode.name.lower()}_n{samples}.bin"
        generator.save_packets(filename)


def example_apid_reference():
    """Example: Generate reference samples for all APIDs."""
    print("\n" + "="*90)
    print("APID REFERENCE GENERATION")
    print("="*90)
    print("\nGenerating reference packets for all defined APIDs...")
    
    # Print the APID table first
    print_apid_table()
    
    # Generate a small reference file for each APID
    for btda_unit in [BTDAUnit.BTDA1, BTDAUnit.BTDA2]:
        print(f"\nGenerating references for {btda_unit.name}:")
        
        for obs_mode in ObservationMode:
            apid_info = get_apid_info(btda_unit, obs_mode)
            
            config = BTDAConfig(
                btda_unit=btda_unit,
                observation_mode=obs_mode,
                packet_count=3,  # Just 3 packets for reference
                samples_per_packet=100,  # Smaller for reference
                use_random_samples=False  # Predictable pattern
            )
            
            generator = BTDAPacketGenerator(config)
            generator.generate_packets()
            
            unit_name = "btda1" if btda_unit == BTDAUnit.BTDA1 else "btda2"
            filename = f"ref_{unit_name}_apid{apid_info['apid']:04d}.bin"
            generator.save_packets(filename)
            
            print(f"  APID {apid_info['apid']:4d} (0x{apid_info['apid']:03X}): {filename}")
    
    print("\nReference packets generated for all APIDs")


def main():
    """Run all FSI-specific examples."""
    print("\n" + "="*90)
    print("BTDA FSI PACKET GENERATOR - COMPREHENSIVE EXAMPLES")
    print("="*90)
    
    # Show APID configuration
    print_apid_table()
    
    # Run examples
    example_mission_sequence()
    example_dual_btda_operation()
    example_calibration_cycle()
    example_variable_sample_rates_per_mode()
    example_apid_reference()
    
    print("\n" + "="*90)
    print("ALL FSI EXAMPLES COMPLETED SUCCESSFULLY")
    print("="*90)
    print("\nFiles generated demonstrate:")
    print("  - Mission sequences with multiple observation modes")
    print("  - Dual BTDA operation")
    print("  - Complete calibration cycles")
    print("  - Variable sample rates")
    print("  - Reference packets for all APIDs")
    print("="*90 + "\n")


if __name__ == "__main__":
    main()
