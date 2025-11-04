"""
BTDA CCSDS Packet Generator with FSI APID Configuration

This module provides functionality to generate BTDA (Beam Tracking Detector Assembly)
CCSDS packets with SpaceWire frame headers, compliant with the BTDA interface specification.

Includes predefined APIDs for different FSI (Fourier Spectrometer Instrument) observation modes.

BTDA Packet Structure:
- SpaceWire Frame (4 bytes): Logical Address, Protocol ID, Reserved, User Application
- CCSDS Primary Header (6 bytes)
- CCSDS Secondary Header (40 bytes): Timestamp (8 bytes) + Ancillary Data (32 bytes)
- User Data Field (N * 6 bytes): N sets of 3 samples (pyro, sine, cosine)
- CRC16 (2 bytes)
"""

import struct
import random
import time
from typing import List, Optional, Tuple, Dict
from dataclasses import dataclass, field
from enum import Enum
import json


class BTDAUnit(Enum):
    """BTDA unit identifier."""
    BTDA1 = 1
    BTDA2 = 2


class ObservationMode(Enum):
    """FSI observation modes."""
    EARTH_OBSERVATION = "Earth Observation"
    BLACKBODY_CALIBRATION = "Black Body Calibration for Earth Observation"
    DEEPSPACE_CALIBRATION = "Deep Space Calibration for Earth Observation"
    EXTENDED_BLACKBODY = "Extended Black Body Calibration"
    EXTENDED_DEEPSPACE = "Extended Deep Space Calibration"
    MOON_CALIBRATION = "Moon Calibration for External Calibration"
    EARTH_CALIBRATION = "Earth Observation for Earth Calibration"


# APID Configuration Table
APID_CONFIG = {
    BTDAUnit.BTDA1: {
        ObservationMode.EARTH_OBSERVATION: {
            'apid': 698,
            'pid': 0x2B,
            'pcat': 0xA,
            'description': 'FSI Earth Observation BTDA1'
        },
        ObservationMode.BLACKBODY_CALIBRATION: {
            'apid': 714,
            'pid': 0x2C,
            'pcat': 0xA,
            'description': 'FSI Black Body Calibration for Earth Observation BTDA1'
        },
        ObservationMode.DEEPSPACE_CALIBRATION: {
            'apid': 730,
            'pid': 0x2D,
            'pcat': 0xA,
            'description': 'FSI Deep Space Calibration for Earth Observation BTDA1'
        },
        ObservationMode.EXTENDED_BLACKBODY: {
            'apid': 746,
            'pid': 0x2E,
            'pcat': 0xA,
            'description': 'FSI Extended Black Body Calibration BTDA1'
        },
        ObservationMode.EXTENDED_DEEPSPACE: {
            'apid': 762,
            'pid': 0x2F,
            'pcat': 0xA,
            'description': 'FSI Extended Deep Space BTDA1'
        },
        ObservationMode.MOON_CALIBRATION: {
            'apid': 778,
            'pid': 0x30,
            'pcat': 0xA,
            'description': 'FSI Moon Calibration for External Calibration BTDA1'
        },
        ObservationMode.EARTH_CALIBRATION: {
            'apid': 794,
            'pid': 0x31,
            'pcat': 0xA,
            'description': 'FSI Earth Observation for Earth Calibration BTDA1'
        }
    },
    BTDAUnit.BTDA2: {
        ObservationMode.EARTH_OBSERVATION: {
            'apid': 810,
            'pid': 0x32,
            'pcat': 0xA,
            'description': 'FSI Earth Observation BTDA2'
        },
        ObservationMode.BLACKBODY_CALIBRATION: {
            'apid': 826,
            'pid': 0x33,
            'pcat': 0xA,
            'description': 'FSI Black Body Calibration for Earth Observation BTDA2'
        },
        ObservationMode.DEEPSPACE_CALIBRATION: {
            'apid': 842,
            'pid': 0x34,
            'pcat': 0xA,
            'description': 'FSI Deep Space Calibration for Earth Observation BTDA2'
        },
        ObservationMode.EXTENDED_BLACKBODY: {
            'apid': 858,
            'pid': 0x35,
            'pcat': 0xA,
            'description': 'FSI Extended Black Body Calibration BTDA2'
        },
        ObservationMode.EXTENDED_DEEPSPACE: {
            'apid': 874,
            'pid': 0x36,
            'pcat': 0xA,
            'description': 'FSI Extended Deep Space Calibration BTDA2'
        },
        ObservationMode.MOON_CALIBRATION: {
            'apid': 890,
            'pid': 0x37,
            'pcat': 0xA,
            'description': 'FSI Moon Calibration for External Calibration BTDA2'
        },
        ObservationMode.EARTH_CALIBRATION: {
            'apid': 906,
            'pid': 0x38,
            'pcat': 0xA,
            'description': 'FSI Earth Observation for Earth Calibration BTDA2'
        }
    }
}


def get_apid_info(btda_unit: BTDAUnit, obs_mode: ObservationMode) -> Dict:
    """Get APID information for a specific BTDA unit and observation mode.
    
    Args:
        btda_unit: BTDA unit (BTDA1 or BTDA2)
        obs_mode: Observation mode
        
    Returns:
        Dictionary with APID, PID, PCAT, and description
    """
    return APID_CONFIG[btda_unit][obs_mode]


def print_apid_table():
    """Print the complete APID configuration table."""
    print("\n" + "="*90)
    print("BTDA FSI APID Configuration Table")
    print("="*90)
    
    for btda_unit in [BTDAUnit.BTDA1, BTDAUnit.BTDA2]:
        print(f"\n{btda_unit.name}:")
        print("-" * 90)
        print(f"{'Description':<55} {'APID (Dec)':<12} {'PID (Hex)':<12} {'PCAT (Hex)'}")
        print("-" * 90)
        
        for obs_mode in ObservationMode:
            info = get_apid_info(btda_unit, obs_mode)
            print(f"{info['description']:<55} {info['apid']:<12} 0x{info['pid']:02X} ({info['pid']:<2})  0x{info['pcat']:X} ({info['pcat']:<2})")
    
    print("="*90 + "\n")


@dataclass
class BTDAConfig:
    """Configuration for BTDA CCSDS packet generation.
    
    Attributes:
        # BTDA Unit and Observation Mode (simplified configuration)
        btda_unit: BTDA unit (BTDA1 or BTDA2)
        observation_mode: FSI observation mode
        
        # OR Manual Configuration
        apid: Application Process Identifier (if None, derived from btda_unit and observation_mode)
        logical_address: Logical address (if None, derived from btda_unit)
        
        # Packet Generation
        sequence_count_start: Starting sequence count (14 bits, 0-16383)
        packet_count: Number of packets to generate
        
        # User Data Configuration
        samples_per_packet: Number of sample sets per packet (default: 650)
        
        # Timestamp Configuration
        time_s_start: Starting TIME_S value (seconds since PPS)
        time_40_start: Starting TIME_40 value (40MHz counter)
        
        # Ancillary Data (HK - Housekeeping)
        hk_temp_det: Detector temperature (signed 16-bit)
        hk_temp_prox: PROXB temperature (signed 16-bit)
        hk_temp_fee: FEE temperature (signed 16-bit)
        hk_volt_det: Detector voltage (signed 16-bit, nominal 10V)
        hk_volt_5vp: +5V FEE voltage (signed 16-bit)
        hk_volt_5vn: -5V FEE voltage (signed 16-bit)
        
        # Ancillary Data (RMAP)
        operational_cycle_counter: Operational cycle counter
        zpd_timestamp_seconds: ZPD timestamp full seconds
        zpd_timestamp_fractions: ZPD timestamp fractions (1/100 seconds)
        zpd_dwell_number: ZPD Dwell number
        
        # Sample Generation
        use_random_samples: If True, generate random sample data
    """
    # Primary configuration (simplified)
    btda_unit: Optional[BTDAUnit] = None
    observation_mode: Optional[ObservationMode] = None
    
    # Manual override (for custom configurations)
    apid: Optional[int] = None
    logical_address: Optional[int] = None
    
    # Packet generation
    sequence_count_start: int = 0
    packet_count: int = 10
    
    # User Data
    samples_per_packet: int = 650  # Default N=650
    
    # Timestamp
    time_s_start: int = 0
    time_40_start: int = 0
    
    # Housekeeping Data (signed 16-bit values)
    hk_temp_det: int = 2500      # Example: 25.00°C (if scaled by 100)
    hk_temp_prox: int = 2450     # Example: 24.50°C
    hk_temp_fee: int = 2600      # Example: 26.00°C
    hk_volt_det: int = 1000      # Example: 10.00V (if scaled by 100)
    hk_volt_5vp: int = 500       # Example: 5.00V
    hk_volt_5vn: int = -500      # Example: -5.00V
    
    # RMAP Data
    operational_cycle_counter: int = 0
    zpd_timestamp_seconds: int = 0
    zpd_timestamp_fractions: int = 0
    zpd_dwell_number: int = 0
    
    # Sample Generation
    use_random_samples: bool = True
    
    # Fixed SpaceWire parameters
    protocol_identifier: int = 0x02
    
    def __post_init__(self):
        """Validate and set derived configuration parameters."""
        # Derive APID and logical address from btda_unit and observation_mode if not manually set
        if self.apid is None or self.logical_address is None:
            if self.btda_unit is None or self.observation_mode is None:
                raise ValueError("Must specify either (btda_unit + observation_mode) or (apid + logical_address)")
            
            # Get APID info from configuration table
            apid_info = get_apid_info(self.btda_unit, self.observation_mode)
            
            if self.apid is None:
                self.apid = apid_info['apid']
            
            if self.logical_address is None:
                self.logical_address = 0x29 if self.btda_unit == BTDAUnit.BTDA1 else 0x30
        
        # Validate parameters
        if self.logical_address not in [0x29, 0x30]:
            raise ValueError(f"Logical address must be 0x29 or 0x30, got {hex(self.logical_address)}")
        if self.protocol_identifier != 0x02:
            raise ValueError(f"Protocol identifier must be 0x02, got {hex(self.protocol_identifier)}")
        if not 0 <= self.apid <= 2047:
            raise ValueError(f"APID must be between 0 and 2047, got {self.apid}")
        if not 0 <= self.sequence_count_start <= 16383:
            raise ValueError(f"Sequence count must be between 0 and 16383")
        if self.samples_per_packet <= 0:
            raise ValueError(f"Samples per packet must be positive, got {self.samples_per_packet}")
    
    def get_description(self) -> str:
        """Get the description for this configuration.
        
        Returns:
            Description string
        """
        if self.btda_unit and self.observation_mode:
            return get_apid_info(self.btda_unit, self.observation_mode)['description']
        else:
            unit_name = "BTDA1" if self.logical_address == 0x29 else "BTDA2"
            return f"Custom {unit_name} (APID {self.apid})"
    
    def calculate_user_data_length(self) -> int:
        """Calculate user data length in bytes.
        
        Returns:
            User data length (N * 6 bytes)
        """
        return self.samples_per_packet * 6
    
    def calculate_packet_data_length(self) -> int:
        """Calculate CCSDS packet data length.
        
        According to CCSDS standard: Secondary Header + User Data + CRC - 1
        
        Returns:
            Packet data length value for CCSDS header
        """
        secondary_header_size = 40  # 8 bytes timestamp + 32 bytes ancillary
        user_data_size = self.calculate_user_data_length()
        crc_size = 2
        return secondary_header_size + user_data_size + crc_size - 1


class BTDAPacketGenerator:
    """Generator for BTDA CCSDS Space Packet Protocol packets with SpaceWire frames."""
    
    def __init__(self, config: BTDAConfig):
        """Initialize the BTDA packet generator with configuration.
        
        Args:
            config: BTDAConfig object containing generation parameters
        """
        self.config = config
        self.packets: List[bytes] = []
        
        # Constants
        self.PACKET_VERSION = 0b000
        self.PACKET_TYPE = 0  # Telemetry
        self.SECONDARY_HEADER_FLAG = 1  # Secondary header is used
        self.SEQUENCE_FLAGS = 0b11  # Unsegmented
    
    def _create_spacewire_frame(self) -> bytes:
        """Create SpaceWire frame header (4 bytes).
        
        Returns:
            4-byte SpaceWire frame header
        """
        logical_address = self.config.logical_address
        protocol_id = self.config.protocol_identifier
        reserved = 0x00
        user_application = 0x00
        
        return struct.pack('BBBB', logical_address, protocol_id, reserved, user_application)
    
    def _create_ccsds_primary_header(self, sequence_count: int) -> bytes:
        """Create CCSDS primary header (6 bytes).
        
        Args:
            sequence_count: Current packet sequence count
            
        Returns:
            6-byte CCSDS primary header
        """
        # Packet Identification (0x0800 || APID)
        packet_id = (
            (self.PACKET_VERSION << 13) |
            (self.PACKET_TYPE << 12) |
            (self.SECONDARY_HEADER_FLAG << 11) |
            self.config.apid
        )
        
        # Packet Sequence Control
        packet_seq_ctrl = (
            (self.SEQUENCE_FLAGS << 14) |
            (sequence_count & 0x3FFF)
        )
        
        # Packet Data Length
        packet_data_length = self.config.calculate_packet_data_length()
        
        return struct.pack('>HHH', packet_id, packet_seq_ctrl, packet_data_length)
    
    def _create_secondary_header(self, packet_index: int) -> bytes:
        """Create CCSDS secondary header (40 bytes).
        
        Secondary Header Structure:
        - Packet Time Code (8 bytes): TIME_S (4 bytes) + TIME_40 (4 bytes)
        - Ancillary Data (32 bytes): HK data + RMAP data
        
        Args:
            packet_index: Index of current packet for timestamp calculation
            
        Returns:
            40-byte secondary header
        """
        # Calculate timestamp (simulate progression)
        # Assuming 100ms per packet with 40MHz clock
        time_s = self.config.time_s_start + (packet_index // 10)  # Increment every 10 packets
        time_40 = (self.config.time_40_start + (packet_index * 4_000_000)) % 40_000_000
        
        # Packet Time Code (8 bytes)
        time_code = struct.pack('>II', time_s, time_40)
        
        # Ancillary Data - Housekeeping (12 bytes = 6 words)
        hk_data = struct.pack('>hhhhhh',
            self.config.hk_temp_det,
            self.config.hk_temp_prox,
            self.config.hk_temp_fee,
            self.config.hk_volt_det,
            self.config.hk_volt_5vp,
            self.config.hk_volt_5vn
        )
        
        # Ancillary Data - RMAP (20 bytes)
        # BTDA x APID (2 bytes)
        btda_apid = struct.pack('>H', self.config.apid)
        
        # Operational Cycle Counter (2 bytes)
        op_cycle = struct.pack('>H', 
            (self.config.operational_cycle_counter + packet_index) & 0xFFFF)
        
        # ZPD Timestamp seconds (4 bytes)
        zpd_time_s = struct.pack('>I', self.config.zpd_timestamp_seconds)
        
        # ZPD Timestamp fractions (4 bytes)
        zpd_time_frac = struct.pack('>I', self.config.zpd_timestamp_fractions)
        
        # ZPD Dwell number (4 bytes)
        zpd_dwell = struct.pack('>I', self.config.zpd_dwell_number)
        
        # Unused auxiliary data (4 bytes = 2 words)
        aux_data = struct.pack('>HH', 0, 0)
        
        # Combine all ancillary data (32 bytes total)
        ancillary_data = (hk_data + btda_apid + op_cycle + 
                         zpd_time_s + zpd_time_frac + zpd_dwell + aux_data)
        
        return time_code + ancillary_data
    
    def _create_user_data(self) -> bytes:
        """Create user data field (N * 6 bytes).
        
        Each set contains 3 samples (2 bytes each):
        - Pyro sample (signed 16-bit)
        - Sine sample (signed 16-bit)
        - Cosine sample (signed 16-bit)
        
        Returns:
            User data bytes
        """
        user_data = bytearray()
        
        for _ in range(self.config.samples_per_packet):
            if self.config.use_random_samples:
                # Generate random signed 16-bit values
                pyro = random.randint(-32768, 32767)
                sine = random.randint(-32768, 32767)
                cosine = random.randint(-32768, 32767)
            else:
                # Generate sample pattern for testing
                pyro = 0x1000
                sine = 0x2000
                cosine = 0x3000
            
            user_data.extend(struct.pack('>hhh', pyro, sine, cosine))
        
        return bytes(user_data)
    
    def _calculate_crc16(self, data: bytes) -> int:
        """Calculate CRC16 for the given data.
        
        Uses CRC-16-CCITT (polynomial 0x1021, initial value 0xFFFF).
        
        Args:
            data: Data to calculate CRC for
            
        Returns:
            CRC16 value
        """
        crc = 0xFFFF
        polynomial = 0x1021
        
        for byte in data:
            crc ^= (byte << 8)
            for _ in range(8):
                if crc & 0x8000:
                    crc = ((crc << 1) ^ polynomial) & 0xFFFF
                else:
                    crc = (crc << 1) & 0xFFFF
        
        return crc
    
    def generate_packet(self, packet_index: int) -> bytes:
        """Generate a single BTDA CCSDS packet.
        
        Args:
            packet_index: Index of packet in sequence
            
        Returns:
            Complete BTDA packet as bytes
        """
        sequence_count = (self.config.sequence_count_start + packet_index) & 0x3FFF
        
        # Create packet components
        spacewire_frame = self._create_spacewire_frame()
        primary_header = self._create_ccsds_primary_header(sequence_count)
        secondary_header = self._create_secondary_header(packet_index)
        user_data = self._create_user_data()
        
        # Calculate CRC over CCSDS headers and user data (not SpaceWire frame)
        crc_data = primary_header + secondary_header + user_data
        crc_value = self._calculate_crc16(crc_data)
        crc_bytes = struct.pack('>H', crc_value)
        
        # Combine all parts
        packet = spacewire_frame + primary_header + secondary_header + user_data + crc_bytes
        
        return packet
    
    def generate_packets(self) -> List[bytes]:
        """Generate all configured BTDA packets.
        
        Returns:
            List of generated BTDA packets
        """
        self.packets = []
        
        for i in range(self.config.packet_count):
            packet = self.generate_packet(i)
            self.packets.append(packet)
        
        return self.packets
    
    def save_packets(self, filename: str, format: str = 'binary') -> None:
        """Save generated packets to file.
        
        Args:
            filename: Output filename
            format: Output format ('binary' or 'hex')
        """
        if not self.packets:
            self.generate_packets()
        
        if format == 'binary':
            with open(filename, 'wb') as f:
                for packet in self.packets:
                    f.write(packet)
        elif format == 'hex':
            with open(filename, 'w') as f:
                for i, packet in enumerate(self.packets):
                    f.write(f"Packet {i}:\n")
                    f.write(packet.hex() + '\n\n')
        else:
            raise ValueError(f"Unknown format: {format}")
        
        print(f"Saved {len(self.packets)} packets to {filename}")
    
    def print_packet_info(self, packet_index: int = 0) -> None:
        """Print detailed information about a specific BTDA packet.
        
        Args:
            packet_index: Index of packet to display
        """
        if not self.packets or packet_index >= len(self.packets):
            print("No packets generated or invalid index")
            return
        
        packet = self.packets[packet_index]
        
        print(f"\n{'='*70}")
        print(f"BTDA Packet {packet_index} Information")
        print(f"Configuration: {self.config.get_description()}")
        print(f"{'='*70}")
        print(f"Total Packet Size: {len(packet)} bytes")
        
        # Parse SpaceWire Frame
        sw_logical_addr, sw_proto_id, sw_reserved, sw_user_app = struct.unpack('BBBB', packet[0:4])
        print(f"\nSpaceWire Frame (4 bytes):")
        print(f"  Logical Address:      0x{sw_logical_addr:02X} "
              f"({'BTDA 1' if sw_logical_addr == 0x29 else 'BTDA 2' if sw_logical_addr == 0x30 else 'Unknown'})")
        print(f"  Protocol Identifier:  0x{sw_proto_id:02X}")
        print(f"  Reserved:             0x{sw_reserved:02X}")
        print(f"  User Application:     0x{sw_user_app:02X}")
        
        # Parse CCSDS Primary Header
        packet_id, seq_ctrl, data_len = struct.unpack('>HHH', packet[4:10])
        
        version = (packet_id >> 13) & 0x7
        pkt_type = (packet_id >> 12) & 0x1
        sec_hdr_flag = (packet_id >> 11) & 0x1
        apid = packet_id & 0x7FF
        
        seq_flags = (seq_ctrl >> 14) & 0x3
        seq_count = seq_ctrl & 0x3FFF
        
        print(f"\nCCSDS Primary Header (6 bytes):")
        print(f"  Version:              {version}")
        print(f"  Packet Type:          {pkt_type} (TM)")
        print(f"  Secondary Header:     {sec_hdr_flag} (Yes)")
        print(f"  APID:                 {apid} (0x{apid:03X})")
        print(f"  Sequence Flags:       {seq_flags} (Unsegmented)")
        print(f"  Sequence Count:       {seq_count}")
        print(f"  Packet Data Length:   {data_len} (0x{data_len:04X})")
        
        # Parse Secondary Header - Time Code
        time_s, time_40 = struct.unpack('>II', packet[10:18])
        print(f"\nSecondary Header - Packet Time Code (8 bytes):")
        print(f"  TIME_S:               {time_s} seconds")
        print(f"  TIME_40:              {time_40} (40MHz cycles)")
        print(f"  Time fraction:        {time_40 / 40_000_000:.6f} seconds")
        
        # Parse Secondary Header - Ancillary Data (HK)
        hk_data = struct.unpack('>hhhhhh', packet[18:30])
        print(f"\nSecondary Header - Housekeeping Data (12 bytes):")
        print(f"  HK_TEMP_DET:          {hk_data[0]} (raw)")
        print(f"  HK_TEMP_PROX:         {hk_data[1]} (raw)")
        print(f"  HK_TEMP_FEE:          {hk_data[2]} (raw)")
        print(f"  HK_VOLT_DET:          {hk_data[3]} (raw)")
        print(f"  HK_VOLT_5VP:          {hk_data[4]} (raw)")
        print(f"  HK_VOLT_5VN:          {hk_data[5]} (raw)")
        
        # Parse Secondary Header - Ancillary Data (RMAP)
        btda_apid, op_cycle = struct.unpack('>HH', packet[30:34])
        zpd_time_s, zpd_time_frac, zpd_dwell = struct.unpack('>III', packet[34:46])
        aux8, aux9 = struct.unpack('>HH', packet[46:50])
        
        print(f"\nSecondary Header - RMAP Data (20 bytes):")
        print(f"  BTDA APID:            {btda_apid} (0x{btda_apid:03X})")
        print(f"  Op Cycle Counter:     {op_cycle}")
        print(f"  ZPD Time Seconds:     {zpd_time_s}")
        print(f"  ZPD Time Fractions:   {zpd_time_frac} (1/100 sec)")
        print(f"  ZPD Dwell Number:     {zpd_dwell}")
        print(f"  Aux Data 8:           {aux8}")
        print(f"  Aux Data 9:           {aux9}")
        
        # User Data
        user_data_size = self.config.calculate_user_data_length()
        print(f"\nUser Data ({user_data_size} bytes):")
        print(f"  Sample Sets:          {self.config.samples_per_packet}")
        print(f"  Bytes per Set:        6 (3 samples × 2 bytes)")
        
        # Show first sample set
        first_sample = struct.unpack('>hhh', packet[50:56])
        print(f"  First Sample Set:")
        print(f"    Pyro:               {first_sample[0]} (0x{first_sample[0] & 0xFFFF:04X})")
        print(f"    Sine:               {first_sample[1]} (0x{first_sample[1] & 0xFFFF:04X})")
        print(f"    Cosine:             {first_sample[2]} (0x{first_sample[2] & 0xFFFF:04X})")
        
        # CRC
        crc_offset = 50 + user_data_size
        crc_value = struct.unpack('>H', packet[crc_offset:crc_offset+2])[0]
        print(f"\nCRC16 (2 bytes):")
        print(f"  CRC Value:            0x{crc_value:04X}")
        
        print(f"\nPacket Hex Preview (first 32 bytes):")
        print(f"  {packet[:32].hex()}")
        print(f"{'='*70}\n")
    
    def get_packet_statistics(self) -> dict:
        """Get statistics about generated packets.
        
        Returns:
            Dictionary with packet statistics
        """
        if not self.packets:
            return {}
        
        total_bytes = sum(len(p) for p in self.packets)
        avg_bytes = total_bytes / len(self.packets) if self.packets else 0
        
        return {
            'packet_count': len(self.packets),
            'total_bytes': total_bytes,
            'avg_bytes_per_packet': avg_bytes,
            'total_kb': total_bytes / 1024,
            'total_mb': total_bytes / (1024 * 1024),
            'samples_per_packet': self.config.samples_per_packet,
            'total_samples': len(self.packets) * self.config.samples_per_packet,
            'description': self.config.get_description()
        }


def save_btda_config_template(filename: str = 'btda_config_template.json') -> None:
    """Save a template BTDA configuration file.
    
    Args:
        filename: Output filename for template
    """
    template = {
        "comment": "Use either btda_unit/observation_mode OR apid/logical_address",
        "btda_unit": "BTDA1",
        "observation_mode": "EARTH_OBSERVATION",
        "sequence_count_start": 0,
        "packet_count": 10,
        "samples_per_packet": 650,
        "time_s_start": 0,
        "time_40_start": 0,
        "hk_temp_det": 2500,
        "hk_temp_prox": 2450,
        "hk_temp_fee": 2600,
        "hk_volt_det": 1000,
        "hk_volt_5vp": 500,
        "hk_volt_5vn": -500,
        "operational_cycle_counter": 0,
        "zpd_timestamp_seconds": 0,
        "zpd_timestamp_fractions": 0,
        "zpd_dwell_number": 0,
        "use_random_samples": True,
        "available_btda_units": ["BTDA1", "BTDA2"],
        "available_observation_modes": [
            "EARTH_OBSERVATION",
            "BLACKBODY_CALIBRATION",
            "DEEPSPACE_CALIBRATION",
            "EXTENDED_BLACKBODY",
            "EXTENDED_DEEPSPACE",
            "MOON_CALIBRATION",
            "EARTH_CALIBRATION"
        ]
    }
    
    with open(filename, 'w') as f:
        json.dump(template, f, indent=4)
    
    print(f"BTDA configuration template saved to {filename}")


def load_btda_config_from_file(filename: str) -> BTDAConfig:
    """Load BTDA configuration from JSON file.
    
    Args:
        filename: Path to JSON configuration file
        
    Returns:
        BTDAConfig object
    """
    with open(filename, 'r') as f:
        config_dict = json.load(f)
    
    # Remove comment fields
    config_dict.pop('comment', None)
    config_dict.pop('available_btda_units', None)
    config_dict.pop('available_observation_modes', None)
    
    # Convert string enums to enum objects
    if 'btda_unit' in config_dict and isinstance(config_dict['btda_unit'], str):
        config_dict['btda_unit'] = BTDAUnit[config_dict['btda_unit']]
    
    if 'observation_mode' in config_dict and isinstance(config_dict['observation_mode'], str):
        config_dict['observation_mode'] = ObservationMode[config_dict['observation_mode']]
    
    return BTDAConfig(**config_dict)


def main():
    """Main function demonstrating the BTDA packet generator with FSI APIDs."""
    
    print("\n" + "="*90)
    print("BTDA CCSDS Packet Generator with FSI APID Configuration")
    print("="*90)
    
    # Display APID table
    print_apid_table()
    
    # Example 1: BTDA1 Earth Observation
    print("\n" + "="*90)
    print("Example 1: BTDA1 - Earth Observation")
    print("="*90)
    
    config1 = BTDAConfig(
        btda_unit=BTDAUnit.BTDA1,
        observation_mode=ObservationMode.EARTH_OBSERVATION,
        sequence_count_start=0,
        packet_count=10,
        samples_per_packet=650
    )
    
    print(f"\nConfiguration:")
    print(f"  Description: {config1.get_description()}")
    print(f"  APID: {config1.apid} (0x{config1.apid:03X})")
    print(f"  Logical Address: 0x{config1.logical_address:02X}")
    
    generator1 = BTDAPacketGenerator(config1)
    packets1 = generator1.generate_packets()
    
    generator1.print_packet_info(0)
    generator1.save_packets('btda1_earth_observation.bin')
    
    stats1 = generator1.get_packet_statistics()
    print(f"Statistics:")
    print(f"  {stats1['description']}")
    print(f"  Packets: {stats1['packet_count']}, Size: {stats1['total_kb']:.2f} KB")
    
    # Example 2: BTDA1 Black Body Calibration
    print("\n" + "="*90)
    print("Example 2: BTDA1 - Black Body Calibration")
    print("="*90)
    
    config2 = BTDAConfig(
        btda_unit=BTDAUnit.BTDA1,
        observation_mode=ObservationMode.BLACKBODY_CALIBRATION,
        sequence_count_start=0,
        packet_count=20,
        samples_per_packet=650
    )
    
    print(f"\nConfiguration:")
    print(f"  Description: {config2.get_description()}")
    print(f"  APID: {config2.apid} (0x{config2.apid:03X})")
    
    generator2 = BTDAPacketGenerator(config2)
    generator2.generate_packets()
    generator2.print_packet_info(0)
    generator2.save_packets('btda1_blackbody_calibration.bin')
    
    # Example 3: BTDA2 Deep Space Calibration
    print("\n" + "="*90)
    print("Example 3: BTDA2 - Deep Space Calibration")
    print("="*90)
    
    config3 = BTDAConfig(
        btda_unit=BTDAUnit.BTDA2,
        observation_mode=ObservationMode.DEEPSPACE_CALIBRATION,
        sequence_count_start=0,
        packet_count=15,
        samples_per_packet=650
    )
    
    print(f"\nConfiguration:")
    print(f"  Description: {config3.get_description()}")
    print(f"  APID: {config3.apid} (0x{config3.apid:03X})")
    print(f"  Logical Address: 0x{config3.logical_address:02X}")
    
    generator3 = BTDAPacketGenerator(config3)
    generator3.generate_packets()
    generator3.print_packet_info(0)
    generator3.save_packets('btda2_deepspace_calibration.bin')
    
    # Example 4: Generate packets for all observation modes (BTDA1)
    print("\n" + "="*90)
    print("Example 4: Generate All Observation Modes for BTDA1")
    print("="*90)
    
    for obs_mode in ObservationMode:
        config = BTDAConfig(
            btda_unit=BTDAUnit.BTDA1,
            observation_mode=obs_mode,
            packet_count=5,
            samples_per_packet=650
        )
        
        generator = BTDAPacketGenerator(config)
        generator.generate_packets()
        
        filename = f"btda1_{obs_mode.name.lower()}.bin"
        generator.save_packets(filename)
        
        print(f"\n{config.get_description()}")
        print(f"  APID: {config.apid}, File: {filename}")
    
    # Example 5: Generate packets for all observation modes (BTDA2)
    print("\n" + "="*90)
    print("Example 5: Generate All Observation Modes for BTDA2")
    print("="*90)
    
    for obs_mode in ObservationMode:
        config = BTDAConfig(
            btda_unit=BTDAUnit.BTDA2,
            observation_mode=obs_mode,
            packet_count=5,
            samples_per_packet=650
        )
        
        generator = BTDAPacketGenerator(config)
        generator.generate_packets()
        
        filename = f"btda2_{obs_mode.name.lower()}.bin"
        generator.save_packets(filename)
        
        print(f"\n{config.get_description()}")
        print(f"  APID: {config.apid}, File: {filename}")
    
    # Save configuration template
    save_btda_config_template()
    
    print("\n" + "="*90)
    print("BTDA Packet Generation Complete!")
    print("="*90)
    print("\nGenerated files for all observation modes of BTDA1 and BTDA2")
    print("Configuration template saved to: btda_config_template.json")
    print("="*90 + "\n")


if __name__ == "__main__":
    main()
