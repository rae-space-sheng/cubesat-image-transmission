#!/usr/bin/env python3
"""
Ground station decoder – reads a hex text file containing the SLIP‑stuffed
binary data (after packet reassembly), un‑stuffs it, and saves the original file.

Run by opening a Terminal at the folder and running:
python3 image_compiler.py stuffed_image.txt output.bmp
(or whatever your input and output file names are).
"""

import sys
import os

# ---------------------------- SLIP Unstuffing ----------------------------

def slip_unstuff(data):
    """
    Reverse SLIP byte stuffing.
    data: bytes (stuffed stream, without any framing delimiters)
    Returns: original raw bytes
    """
    result = bytearray()
    i = 0
    while i < len(data):
        if data[i] == 0xDB:
            # Escape sequence encountered
            if i + 1 >= len(data):
                raise ValueError("Incomplete escape sequence at end of data")
            next_byte = data[i+1]
            if next_byte == 0x01:
                result.append(0x00)
            elif next_byte == 0xDB:
                result.append(0xDB)
            else:
                # Unexpected escape – keep both bytes (robust fallback)
                result.append(0xDB)
                result.append(next_byte)
            i += 2
        else:
            result.append(data[i])
            i += 1
    return bytes(result)

# ---------------------------- Hex to Bytes ----------------------------

def hex_txt_to_bytes(txt_file_path):
    """Read a text file with hex bytes (space-separated) and return a bytes object."""
    with open(txt_file_path, 'r') as f:
        content = f.read()
    hex_tokens = content.split()
    raw_bytes = bytearray()
    for token in hex_tokens:
        if len(token) != 2 or not all(c in '0123456789abcdefABCDEF' for c in token):
            print(f"Warning: skipping invalid token '{token}'", file=sys.stderr)
            continue
        raw_bytes.append(int(token, 16))
    return bytes(raw_bytes)

# ---------------------------- Main ----------------------------

def main():
    if len(sys.argv) < 2:
        print("Usage: python image_compiler.py <input_hex.txt> [output_file]")
        sys.exit(1)

    input_txt = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "reconstructed.bmp"

    if not os.path.exists(input_txt):
        print(f"Error: File '{input_txt}' not found.", file=sys.stderr)
        sys.exit(1)

    print(f"Reading hex bytes from '{input_txt}'...")
    stuffed_bytes = hex_txt_to_bytes(input_txt)
    print(f"Read {len(stuffed_bytes)} stuffed bytes.")

    # Un-stuff the entire stream
    try:
        original_bytes = slip_unstuff(stuffed_bytes)
    except ValueError as e:
        print(f"Error during un‑stuffing: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Unstuffed to {len(original_bytes)} bytes (original file size).")

    # Write the recovered file
    with open(output_file, 'wb') as f:
        f.write(original_bytes)
    print(f"Saved as '{output_file}'")

if __name__ == "__main__":
    main()