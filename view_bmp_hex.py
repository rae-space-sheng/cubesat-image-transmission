import sys

# ---------------------------- SLIP Stuffing & Unstuffing ----------------------------

def slip_stuff(data):
    """
    Apply SLIP byte stuffing to raw bytes.
    data: bytes or bytearray
    Returns: bytes with no 0x00 (except final delimiter added later)
    """
    result = bytearray()
    for byte in data:
        if byte == 0x00:
            result.extend([0xDB, 0x01])
        elif byte == 0xDB:
            result.extend([0xDB, 0xDB])
        else:
            result.append(byte)
    return bytes(result)

def slip_unstuff(data):
    """
    Reverse SLIP byte stuffing.
    data: bytes (stuffed stream, without framing delimiters)
    Returns: original raw bytes
    """
    result = bytearray()
    i = 0
    while i < len(data):
        if data[i] == 0xDB:
            if i + 1 >= len(data):
                raise ValueError("Incomplete escape sequence at end of data")
            next_byte = data[i+1]
            if next_byte == 0x01:
                result.append(0x00)
            elif next_byte == 0xDB:
                result.append(0xDB)
            else:
                # Unexpected escape – robust fallback
                result.append(0xDB)
                result.append(next_byte)
            i += 2
        else:
            result.append(data[i])
            i += 1
    return bytes(result)

# ---------------------------- File Reading ----------------------------

def read_file_as_bytes(file_path):
    """
    Read a file and return its content as bytes.
    If the file ends with '.txt', interpret it as space‑separated hex bytes.
    Otherwise, read as raw binary.
    """
    if file_path.lower().endswith('.txt'):
        with open(file_path, 'r') as f:
            content = f.read()
        tokens = content.split()
        data = bytearray()
        for token in tokens:
            if len(token) != 2 or not all(c in '0123456789abcdefABCDEF' for c in token):
                print(f"Warning: skipping invalid token '{token}'", file=sys.stderr)
                continue
            data.append(int(token, 16))
        return bytes(data)
    else:
        with open(file_path, 'rb') as f:
            return f.read()

# ---------------------------- Main ----------------------------

def print_file_hex(file_path: str, apply_stuffing: bool = False, apply_unstuffing: bool = False) -> None:
    """
    Reads a file (binary or hex text) and prints its content in hexadecimal.
    If apply_stuffing is True, SLIP stuffing is applied after reading.
    If apply_unstuffing is True, SLIP un‑stuffing is applied after reading.
    (Only one of stuffing/unstuffing should be enabled at a time.)
    """
    try:
        data = read_file_as_bytes(file_path)

        # Apply SLIP stuffing or un‑stuffing (mutually exclusive)
        if apply_stuffing:
            data = slip_stuff(data)
        elif apply_unstuffing:
            data = slip_unstuff(data)

        # Format as space‑separated hex bytes
        hex_data = data.hex()
        formatted_hex = ' '.join(hex_data[i:i+2] for i in range(0, len(hex_data), 2))
        print(formatted_hex)

    except FileNotFoundError:
        print(f"Error: The file '{file_path}' was not found.", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error during processing: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    # filename = "output_2_1.bmp"   # Change to your file (can be .txt)
    filename = "stuffed_hex.txt"   # Change to your file (can be .txt)

    # ----- Toggle these lines to test different operations -----
    APPLY_STUFFING = False      # Set to True to apply SLIP stuffing
    APPLY_UNSTUFFING = True     # Set to True to apply SLIP un‑stuffing
    # ------------------------------------------------------------

    # Ensure both are not True at the same time
    if APPLY_STUFFING and APPLY_UNSTUFFING:
        print("Error: Cannot apply both stuffing and un‑stuffing simultaneously.", file=sys.stderr)
        sys.exit(1)

    print_file_hex(filename, apply_stuffing=APPLY_STUFFING, apply_unstuffing=APPLY_UNSTUFFING)