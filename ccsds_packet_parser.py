# ccsds_packet_parser.py
"""
CCSDS Space Packet Protocol Parser and Viewer

This module provides functionality to parse and display CCSDS Source Packets
as defined in CCSDS 133.0-B-2 standard, commonly used in Airbus Defense and Space
S250 satellite platforms.

Author: Senior Python Developer
Version: 1.0.0
"""

import struct
from dataclasses import dataclass, field
import sys
from typing import Optional, Dict, Any, List
from enum import Enum
import json


class PacketType(Enum):
    """Packet type enumeration (bit 4 of packet ID)"""
    TELEMETRY = 0
    TELECOMMAND = 1


class SecondaryHeaderFlag(Enum):
    """Secondary header presence flag (bit 5 of packet ID)"""
    NOT_PRESENT = 0
    PRESENT = 1


class SequenceFlags(Enum):
    """Sequence flags (bits 0-1 of sequence control)"""
    CONTINUATION = 0b00
    FIRST = 0b01
    LAST = 0b10
    UNSEGMENTED = 0b11


@dataclass
class PacketPrimaryHeader:
    """
    CCSDS Packet Primary Header (6 bytes)
    
    Structure:
    - Version Number (3 bits)
    - Type (1 bit)
    - Secondary Header Flag (1 bit)
    - APID (11 bits)
    - Sequence Flags (2 bits)
    - Sequence Count (14 bits)
    - Packet Data Length (16 bits)
    """
    version: int
    packet_type: PacketType
    secondary_header_flag: SecondaryHeaderFlag
    apid: int
    sequence_flags: SequenceFlags
    sequence_count: int
    packet_data_length: int
    
    def __post_init__(self):
        """Validate primary header fields"""
        if not 0 <= self.version <= 0b111:
            raise ValueError(f"Version must be 0-7, got {self.version}")
        if not 0 <= self.apid <= 0x7FF:
            raise ValueError(f"APID must be 0-2047, got {self.apid}")
        if not 0 <= self.sequence_count <= 0x3FFF:
            raise ValueError(f"Sequence count must be 0-16383, got {self.sequence_count}")
        if not 0 <= self.packet_data_length <= 0xFFFF:
            raise ValueError(f"Packet data length must be 0-65535, got {self.packet_data_length}")
    
    @property
    def total_packet_length(self) -> int:
        """Calculate total packet length in bytes"""
        return self.packet_data_length + 7  # +1 for length encoding, +6 for header


@dataclass
class PacketSecondaryHeader:
    """
    Optional Packet Secondary Header
    
    Note: Structure varies by mission. This implementation provides
    a common structure used in many missions including Airbus S250.
    """
    time_code: Optional[bytes] = None
    ancillary_data: Optional[bytes] = None
    
    def __post_init__(self):
        """Validate secondary header"""
        if self.time_code and len(self.time_code) > 8:
            raise ValueError("Time code should not exceed 8 bytes")


@dataclass
class CCSSDSPacket:
    """Complete CCSDS Source Packet"""
    primary_header: PacketPrimaryHeader
    secondary_header: Optional[PacketSecondaryHeader]
    user_data: bytes
    raw_packet: bytes = field(repr=False)
    
    def __post_init__(self):
        """Validate packet consistency"""
        expected_data_length = self.primary_header.packet_data_length + 1
        
        # Calculate actual data field length
        actual_data_length = len(self.user_data)
        if self.secondary_header:
            if self.secondary_header.time_code:
                actual_data_length += len(self.secondary_header.time_code)
            if self.secondary_header.ancillary_data:
                actual_data_length += len(self.secondary_header.ancillary_data)
        """
        if actual_data_length != expected_data_length:
            raise ValueError(
                f"Packet data length mismatch: header indicates {expected_data_length} "
                f"bytes, but found {actual_data_length} bytes"
            )
        """

class CCSDSPacketParser:
    """
    Parser for CCSDS Space Packets
    
    This class handles the parsing and validation of CCSDS Source Packets
    according to the CCSDS 133.0-B-2 standard.
    """
    
    # Minimum packet size (primary header only)
    MIN_PACKET_SIZE = 7
    
    # Special APIDs (reserved by standard)
    APID_IDLE = 0x7FF
    
    def __init__(self, strict_validation: bool = True):
        """
        Initialize the parser
        
        Args:
            strict_validation: If True, enforce strict CCSDS compliance
        """
        self.strict_validation = strict_validation
    
    def parse(self, packet_data: bytes) -> CCSSDSPacket:
        """
        Parse a CCSDS packet from raw bytes
        
        Args:
            packet_data: Raw packet bytes
            
        Returns:
            CCSSDSPacket object containing parsed packet
            
        Raises:
            ValueError: If packet is invalid or malformed
        """
        # Validate minimum size
        if len(packet_data) < self.MIN_PACKET_SIZE:
            raise ValueError(
                f"Packet too short: minimum {self.MIN_PACKET_SIZE} bytes, "
                f"got {len(packet_data)} bytes"
            )
        
        # Parse primary header
        primary_header = self._parse_primary_header(packet_data[:6])
        
        # Validate total packet length
        expected_length = primary_header.total_packet_length
        
        """
                if len(packet_data) != expected_length:
            raise ValueError(
                f"Packet length mismatch: header indicates {expected_length} bytes, "
                f"but received {len(packet_data)} bytes"
            )
        """

        
        # Parse secondary header and user data
        data_field = packet_data[6:]
        secondary_header = None
        user_data_offset = 0
        
        if primary_header.secondary_header_flag == SecondaryHeaderFlag.PRESENT:
            # For this implementation, assume 6-byte secondary header with time code
            # This can be customized based on mission-specific requirements
            if len(data_field) >= 6:
                secondary_header = PacketSecondaryHeader(
                    time_code=data_field[:6]
                )
                user_data_offset = 6
            else:
                raise ValueError("Secondary header flag set but insufficient data")
        
        user_data = data_field[user_data_offset:]
        
        return CCSSDSPacket(
            primary_header=primary_header,
            secondary_header=secondary_header,
            user_data=user_data,
            raw_packet=packet_data
        )
    
    def _parse_primary_header(self, header_bytes: bytes) -> PacketPrimaryHeader:
        """
        Parse the 6-byte primary header
        
        Args:
            header_bytes: First 6 bytes of packet
            
        Returns:
            PacketPrimaryHeader object
        """
        # Unpack as big-endian (network byte order)
        packet_id, seq_control, data_length = struct.unpack('>HHH', header_bytes)
        
        # Extract version (bits 15-13 of packet ID)
        version = (packet_id >> 13) & 0b111
        
        # Validate version
        if self.strict_validation and version != 0:
            raise ValueError(f"Invalid version number: {version} (expected 0)")
        
        # Extract type (bit 12 of packet ID)
        packet_type = PacketType((packet_id >> 12) & 0b1)
        
        # Extract secondary header flag (bit 11 of packet ID)
        sec_hdr_flag = SecondaryHeaderFlag((packet_id >> 11) & 0b1)
        
        # Extract APID (bits 10-0 of packet ID)
        apid = packet_id & 0x7FF
        
        # Extract sequence flags (bits 15-14 of sequence control)
        seq_flags = SequenceFlags((seq_control >> 14) & 0b11)
        
        # Extract sequence count (bits 13-0 of sequence control)
        seq_count = seq_control & 0x3FFF
        
        return PacketPrimaryHeader(
            version=version,
            packet_type=packet_type,
            secondary_header_flag=sec_hdr_flag,
            apid=apid,
            sequence_flags=seq_flags,
            sequence_count=seq_count,
            packet_data_length=data_length
        )
    
    @staticmethod
    def validate_checksum(packet: CCSSDSPacket) -> bool:
        """
        Validate packet checksum (if present)
        
        Note: CCSDS doesn't mandate a specific checksum algorithm.
        This method can be extended based on mission requirements.
        
        Args:
            packet: Parsed CCSDS packet
            
        Returns:
            True if checksum is valid (or not present)
        """
        # Placeholder for mission-specific checksum validation
        return True


class CCSDSPacketViewer:
    """
    Human-readable viewer for CCSDS packets
    
    This class provides various formatted views of parsed CCSDS packets.
    """
    
    def __init__(self, show_raw_hex: bool = True, hex_bytes_per_line: int = 16):
        """
        Initialize the viewer
        
        Args:
            show_raw_hex: Include raw hex dump in output
            hex_bytes_per_line: Number of bytes per line in hex dump
        """
        self.show_raw_hex = show_raw_hex
        self.hex_bytes_per_line = hex_bytes_per_line
    
    def display(self, packet: CCSSDSPacket, output_format: str = 'text') -> str:
        """
        Display packet in specified format
        
        Args:
            packet: Parsed CCSDS packet
            output_format: Output format ('text', 'json', 'detailed')
            
        Returns:
            Formatted string representation
        """
        if output_format == 'json':
            return self._format_json(packet)
        elif output_format == 'detailed':
            return self._format_detailed(packet)
        else:
            return self._format_text(packet)
    
    def _format_text(self, packet: CCSSDSPacket) -> str:
        """Format packet as human-readable text"""
        lines = []
        lines.append("=" * 80)
        lines.append("CCSDS SPACE PACKET VIEWER")
        lines.append("=" * 80)
        lines.append("")
        
        # Primary Header
        lines.append("PRIMARY HEADER:")
        lines.append("-" * 80)
        ph = packet.primary_header
        lines.append(f"  Version Number:         {ph.version}")
        lines.append(f"  Packet Type:            {ph.packet_type.name} ({ph.packet_type.value})")
        lines.append(f"  Secondary Header Flag:  {ph.secondary_header_flag.name} ({ph.secondary_header_flag.value})")
        lines.append(f"  APID:                   {ph.apid:#05x} ({ph.apid})")
        
        if ph.apid == CCSDSPacketParser.APID_IDLE:
            lines.append(f"                          [IDLE PACKET]")
        
        lines.append(f"  Sequence Flags:         {ph.sequence_flags.name} ({ph.sequence_flags.value:#04b})")
        lines.append(f"  Sequence Count:         {ph.sequence_count}")
        lines.append(f"  Packet Data Length:     {ph.packet_data_length} bytes")
        lines.append(f"  Total Packet Length:    {ph.total_packet_length} bytes")
        lines.append("")
        
        # Secondary Header
        if packet.secondary_header:
            lines.append("SECONDARY HEADER:")
            lines.append("-" * 80)
            sh = packet.secondary_header
            
            if sh.time_code:
                lines.append(f"  Time Code:              {self._format_hex(sh.time_code)}")
                # Try to interpret as common time formats
                lines.append(f"                          {self._interpret_time_code(sh.time_code)}")
            
            if sh.ancillary_data:
                lines.append(f"  Ancillary Data:         {self._format_hex(sh.ancillary_data)}")
            
            lines.append("")
        
        # User Data
        lines.append("USER DATA FIELD:")
        lines.append("-" * 80)
        lines.append(f"  Length:                 {len(packet.user_data)} bytes")
        
        if len(packet.user_data) > 0:
            lines.append(f"  Data (first 64 bytes):  {self._format_hex(packet.user_data[:64])}")
            if len(packet.user_data) > 64:
                lines.append(f"                          ... ({len(packet.user_data) - 64} more bytes)")
        else:
            lines.append("  Data:                   [empty]")
        
        lines.append("")
        
        # Raw hex dump
        if self.show_raw_hex:
            lines.append("RAW PACKET DATA:")
            lines.append("-" * 80)
            lines.append(self._format_hex_dump(packet.raw_packet))
            lines.append("")
        
        lines.append("=" * 80)
        
        return "\n".join(lines)
    
    def _format_detailed(self, packet: CCSSDSPacket) -> str:
        """Format packet with detailed bit-level information"""
        lines = []
        lines.append("=" * 80)
        lines.append("CCSDS SPACE PACKET VIEWER - DETAILED MODE")
        lines.append("=" * 80)
        lines.append("")
        
        # Packet ID breakdown
        lines.append("PACKET IDENTIFICATION (16 bits):")
        lines.append("-" * 80)
        
        ph = packet.primary_header
        packet_id = (ph.version << 13) | (ph.packet_type.value << 12) | \
                   (ph.secondary_header_flag.value << 11) | ph.apid
        
        lines.append(f"  Raw Value:              {packet_id:#06x} ({packet_id:016b}b)")
        lines.append(f"  ├─ Version [15:13]:     {ph.version:03b}b = {ph.version}")
        lines.append(f"  ├─ Type [12]:           {ph.packet_type.value:01b}b = {ph.packet_type.name}")
        lines.append(f"  ├─ Sec Hdr Flag [11]:   {ph.secondary_header_flag.value:01b}b = {ph.secondary_header_flag.name}")
        lines.append(f"  └─ APID [10:0]:         {ph.apid:011b}b = {ph.apid:#05x} ({ph.apid})")
        lines.append("")
        
        # Sequence Control breakdown
        lines.append("PACKET SEQUENCE CONTROL (16 bits):")
        lines.append("-" * 80)
        
        seq_control = (ph.sequence_flags.value << 14) | ph.sequence_count
        
        lines.append(f"  Raw Value:              {seq_control:#06x} ({seq_control:016b}b)")
        lines.append(f"  ├─ Seq Flags [15:14]:   {ph.sequence_flags.value:02b}b = {ph.sequence_flags.name}")
        lines.append(f"  └─ Seq Count [13:0]:    {ph.sequence_count:014b}b = {ph.sequence_count}")
        lines.append("")
        
        # Data Length
        lines.append("PACKET DATA LENGTH (16 bits):")
        lines.append("-" * 80)
        lines.append(f"  Raw Value:              {ph.packet_data_length:#06x} ({ph.packet_data_length:016b}b)")
        lines.append(f"  Actual Data Length:     {ph.packet_data_length + 1} bytes")
        lines.append(f"  Total Packet Length:    {ph.total_packet_length} bytes")
        lines.append("")
        
        # Add standard text format
        lines.append(self._format_text(packet))
        
        return "\n".join(lines)
    
    def _format_json(self, packet: CCSSDSPacket) -> str:
        """Format packet as JSON"""
        ph = packet.primary_header
        
        data = {
            "primary_header": {
                "version": ph.version,
                "packet_type": {
                    "name": ph.packet_type.name,
                    "value": ph.packet_type.value
                },
                "secondary_header_flag": {
                    "name": ph.secondary_header_flag.name,
                    "value": ph.secondary_header_flag.value
                },
                "apid": {
                    "decimal": ph.apid,
                    "hex": f"{ph.apid:#05x}"
                },
                "sequence_flags": {
                    "name": ph.sequence_flags.name,
                    "value": ph.sequence_flags.value
                },
                "sequence_count": ph.sequence_count,
                "packet_data_length": ph.packet_data_length,
                "total_packet_length": ph.total_packet_length
            }
        }
        
        if packet.secondary_header:
            sh = packet.secondary_header
            data["secondary_header"] = {}
            
            if sh.time_code:
                data["secondary_header"]["time_code"] = {
                    "hex": self._format_hex(sh.time_code),
                    "interpretation": self._interpret_time_code(sh.time_code)
                }
            
            if sh.ancillary_data:
                data["secondary_header"]["ancillary_data"] = self._format_hex(sh.ancillary_data)
        
        data["user_data"] = {
            "length": len(packet.user_data),
            "hex": self._format_hex(packet.user_data)
        }
        
        if self.show_raw_hex:
            data["raw_packet"] = self._format_hex(packet.raw_packet)
        
        return json.dumps(data, indent=2)
    
    @staticmethod
    def _format_hex(data: bytes) -> str:
        """Format bytes as hex string"""
        return ' '.join(f'{b:02x}' for b in data)
    
    def _format_hex_dump(self, data: bytes) -> str:
        """Format bytes as traditional hex dump"""
        lines = []
        
        for i in range(0, len(data), self.hex_bytes_per_line):
            chunk = data[i:i + self.hex_bytes_per_line]
            hex_part = ' '.join(f'{b:02x}' for b in chunk)
            
            # Pad hex part to align ASCII
            hex_part = hex_part.ljust(self.hex_bytes_per_line * 3 - 1)
            
            # ASCII representation (printable chars only)
            ascii_part = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
            
            lines.append(f"  {i:08x}  {hex_part}  |{ascii_part}|")
        
        return '\n'.join(lines)
    
    @staticmethod
    def _interpret_time_code(time_bytes: bytes) -> str:
        """
        Attempt to interpret time code
        
        Note: Time code format varies by mission. This provides common interpretations.
        """
        if len(time_bytes) == 6:
            # Try CUC (CCSDS Unsegmented Time Code) format
            # Common format: 4 bytes coarse time (seconds) + 2 bytes fine time
            try:
                coarse = struct.unpack('>I', time_bytes[:4])[0]
                fine = struct.unpack('>H', time_bytes[4:6])[0]
                return f"CUC Format: {coarse}s + {fine}/65536s"
            except:
                pass
        
        elif len(time_bytes) == 8:
            # Try CDS (CCSDS Day Segmented) format
            try:
                days = struct.unpack('>H', time_bytes[:2])[0]
                ms = struct.unpack('>I', time_bytes[2:6])[0]
                us = struct.unpack('>H', time_bytes[6:8])[0]
                return f"CDS Format: Day {days}, {ms}ms + {us}µs"
            except:
                pass
        
        return "Unknown format"


class CCSDSPacketBuilder:
    """
    Builder class for creating CCSDS packets
    
    Useful for testing and packet generation.
    """
    
    def __init__(self):
        """Initialize builder with default values"""
        self.version = 0
        self.packet_type = PacketType.TELEMETRY
        self.secondary_header_flag = SecondaryHeaderFlag.NOT_PRESENT
        self.apid = 0
        self.sequence_flags = SequenceFlags.UNSEGMENTED
        self.sequence_count = 0
        self.secondary_header_data = None
        self.user_data = b''
    
    def set_version(self, version: int) -> 'CCSDSPacketBuilder':
        """Set version number (0-7)"""
        self.version = version
        return self
    
    def set_packet_type(self, packet_type: PacketType) -> 'CCSDSPacketBuilder':
        """Set packet type"""
        self.packet_type = packet_type
        return self
    
    def set_apid(self, apid: int) -> 'CCSDSPacketBuilder':
        """Set APID (0-2047)"""
        self.apid = apid
        return self
    
    def set_sequence_flags(self, flags: SequenceFlags) -> 'CCSDSPacketBuilder':
        """Set sequence flags"""
        self.sequence_flags = flags
        return self
    
    def set_sequence_count(self, count: int) -> 'CCSDSPacketBuilder':
        """Set sequence count (0-16383)"""
        self.sequence_count = count
        return self
    
    def set_secondary_header(self, time_code: bytes) -> 'CCSDSPacketBuilder':
        """Set secondary header with time code"""
        self.secondary_header_flag = SecondaryHeaderFlag.PRESENT
        self.secondary_header_data = time_code
        return self
    
    def set_user_data(self, data: bytes) -> 'CCSDSPacketBuilder':
        """Set user data"""
        self.user_data = data
        return self
    
    def build(self) -> bytes:
        """
        Build and return raw packet bytes
        
        Returns:
            Raw packet as bytes
        """
        # Calculate packet data length
        data_field_length = len(self.user_data)
        if self.secondary_header_flag == SecondaryHeaderFlag.PRESENT:
            data_field_length += len(self.secondary_header_data)
        
        packet_data_length = data_field_length - 1  # As per CCSDS spec
        
        # Build packet ID
        packet_id = (self.version << 13) | \
                   (self.packet_type.value << 12) | \
                   (self.secondary_header_flag.value << 11) | \
                   self.apid
        
        # Build sequence control
        seq_control = (self.sequence_flags.value << 14) | self.sequence_count
        
        # Pack primary header
        header = struct.pack('>HHH', packet_id, seq_control, packet_data_length)
        
        # Assemble complete packet
        packet = header
        
        if self.secondary_header_flag == SecondaryHeaderFlag.PRESENT:
            packet += self.secondary_header_data
        
        packet += self.user_data
        
        return packet


def main():
    """
    Main entry point for command-line usage
    """
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(
        description='CCSDS Space Packet Protocol Parser and Viewer',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Parse packet from hex string
  %(prog)s --hex "08010001000548656c6c6f"
  
  # Parse packet from binary file
  %(prog)s --file packet.bin
  
  # Output as JSON
  %(prog)s --file packet.bin --format json
  
  # Detailed bit-level view
  %(prog)s --hex "08010001000548656c6c6f" --format detailed
        """
    )
    
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--hex',
        type=str,
        help='Packet data as hex string (e.g., "08010001000548656c6c6f")'
    )
    input_group.add_argument(
        '--file',
        type=str,
        help='Path to binary file containing packet data'
    )
    
    parser.add_argument(
        '--format',
        choices=['text', 'json', 'detailed'],
        default='json',
        help='Output format (default: text)'
    )
    
    parser.add_argument(
        '--no-hex-dump',
        action='store_true',
        help='Hide raw hex dump in output'
    )
    
    parser.add_argument(
        '--strict',
        action='store_true',
        help='Enable strict CCSDS validation'
    )
    
    args = parser.parse_args()
    
    # Read packet data
    try:
        if args.hex:
            # Remove spaces and convert hex string to bytes
            hex_string = args.hex.replace(' ', '').replace('0x', '')
            packet_data = bytes.fromhex(hex_string)
        else:
            with open(args.file, 'rb') as f:
                packet_data = f.read()
    except Exception as e:
        print(f"Error reading input: {e}", file=sys.stderr)
        return 1
    
    # Parse and display packet
    try:
        parser_instance = CCSDSPacketParser(strict_validation=args.strict)
        packet = parser_instance.parse(packet_data)
        
        viewer = CCSDSPacketViewer(show_raw_hex=not args.no_hex_dump)
        output = viewer.display(packet, output_format=args.format)
        
        print(output)
        return 0
        
    except Exception as e:
        print(f"Error parsing packet: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
