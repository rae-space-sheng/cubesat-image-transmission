import sys
import zlib

"""
    Reads a BMP file and returns its contents as a bytearray.
    file_path: str - path to the BMP file
    Returns: bytearray containing the file's contents
"""
def read_bmp_as_bytearray(file_path):
    try:
        with open(file_path, 'rb') as f:
            data = bytearray(f.read())
    except FileNotFoundError:
        print(f"ERROR: The file '{file_path}' was not found.", file=sys.stderr)
        sys.exit(1)
    return data

"""
    Compute CRC-32/ISO-HDLC? (as per your working system)
    polynomial = 0x04C11DB7, init = 0xFFFFFFFF, final XOR = 0xFFFFFFFF (or 0? keep your current)
    data: bytes or bytearray
    Returns: 8-character uppercase hex string as ASCII bytes, e.g. b'0ABE5D23'
"""
def get_crc32(data):
    # Precomputed table for polynomial 0x04C11DB7 (non-reflected, MSB-first)
    crc_table = []
    for i in range(256):
        crc = i << 24
        for _ in range(8):
            if crc & 0x80000000:
                crc = (crc << 1) ^ 0x04C11DB7
            else:
                crc <<= 1
            crc &= 0xFFFFFFFF
        crc_table.append(crc)

    crc = 0xFFFFFFFF
    for byte in data:
        index = (crc >> 24) ^ byte
        crc = ((crc << 8) & 0xFFFFFFFF) ^ crc_table[index]
    crc ^= 0xFFFFFFFF
    return f"{crc:08X}".encode('ascii')

"""
    Convert bytes/bytearray to a string like '\x45\x53\x2b...'.
    data: bytes or bytearray
    Returns: str
"""
def to_hex_escapes(data):
    return ''.join(f'\\x{b:02x}' for b in data)

"""
    Apply SLIP byte stuffing to raw bytes.
    data: bytes or bytearray (may contain 0x00 and 0xDB)
    Returns: bytes with no 0x00 (except the final delimiter added later)
"""
def slip_stuff(data):
    result = bytearray()
    for byte in data:
        if byte == 0x00:
            result.extend([0xDB, 0x01])
        elif byte == 0xDB:
            result.extend([0xDB, 0xDB])
        else:
            result.append(byte)
    return bytes(result)

"""
    Build a packet with ASCII hex length field (2 bytes) and CRC computed on stuffed payload.
    chunk: original raw bytes (may contain 0x00)
    address_bytes: b'\x45\x53...' (fixed)
    end_bytes: b'\x0d\x00'
    Returns: bytes object ready for transmission (after optional hex encoding if needed)
"""
def build_packet_from_stuffed(stuffed_payload):
    """
    Build a packet from an already-stuffed payload.
    stuffed_payload: bytes (guaranteed to contain no 0x00)
    Returns: complete packet bytes
    """
    address_bytes = b'\x45\x53\x2b\x57\x32\x32\x46\x42'   # "ES+W22FB"
    end_bytes = b'\x0d\x00'                               # CR + NUL

    # 1. Length of the stuffed payload (2 ASCII hex digits)
    length_val = len(stuffed_payload)
    length_ascii = f"{length_val:02X}".encode('ascii')

    # 2. Compute CRC over address + length + stuffed_payload
    crc_input = address_bytes + length_ascii + stuffed_payload
    crc_bytes = get_crc32(crc_input)   # returns 8 ASCII hex bytes

    # 3. Assemble packet
    space = b'\x20'
    packet = address_bytes + length_ascii + stuffed_payload + space + crc_bytes + end_bytes
    return packet

"""
    Main execution block.
"""
if __name__ == "__main__":
    # ---------- Configuration ----------
    PAYLOAD_SIZE = 97               # Maximum stuffed payload per packet (adjust based on testing)
    filename = "output_2_1.bmp"     # Your BMP file

    # ---------- Read and prepare raw data ----------
    raw_data = read_bmp_as_bytearray(filename)

    # ---------- Stuff the ENTIRE file ----------
    stuffed_data = slip_stuff(raw_data)          # now contains no 0x00

    # ---------- Split stuffed data into payload chunks ----------
    packets = []
    total_stuffed_len = len(stuffed_data)

    for i in range(0, total_stuffed_len, PAYLOAD_SIZE):
        payload_chunk = stuffed_data[i:i + PAYLOAD_SIZE]
        # build_packet expects an already-stuffed payload
        packet = build_packet_from_stuffed(payload_chunk)
        packets.append(packet)

    # ---------- Optional: Print or transmit ----------
    for idx, pkt in enumerate(packets):
        print(f"\n--- Packet {idx+1} of {len(packets)} ---")
        print(pkt)
        # For debug: print(to_hex_escapes(pkt))