"""UART payload conversion: text, ASCII, binary, hexadecimal, bit arrays."""

from typing import Optional


def text_to_bytes(text: str) -> list[int]:
    """Convert a text string to a list of ASCII byte values (0-255)."""
    return [ord(c) & 0xFF for c in text]


def bytes_to_bits(byte_values: list[int], lsb_first: bool = True) -> list[list[bool]]:
    """Convert a list of bytes to a list of bit lists (one per byte).

    LSB first by default, matching UART convention.
    """
    frames: list[list[bool]] = []
    for byte in byte_values:
        bits: list[bool] = []
        for i in range(8):
            if lsb_first:
                bits.append(bool((byte >> i) & 1))
            else:
                bits.append(bool((byte >> (7 - i)) & 1))
        frames.append(bits)
    return frames


def bits_to_byte(bits: list[bool], lsb_first: bool = True) -> int:
    """Convert a list of 8 bits back to a byte value."""
    value = 0
    for i, bit in enumerate(bits):
        if lsb_first:
            if bit:
                value |= 1 << i
        else:
            if bit:
                value |= 1 << (7 - i)
    return value


def bytes_to_hex(byte_values: list[int]) -> str:
    """Convert bytes to a hexadecimal string."""
    return " ".join(f"{b:02X}" for b in byte_values)


def bytes_to_ascii(byte_values: list[int]) -> str:
    """Convert bytes to an ASCII string, replacing non-printable with '.'."""
    out = []
    for b in byte_values:
        if 32 <= b <= 126:
            out.append(chr(b))
        else:
            out.append(".")
    return "".join(out)


def byte_to_binary_string(byte_value: int) -> str:
    """Convert a byte to an 8-character binary string (MSB first for display)."""
    return format(byte_value, "08b")


def is_printable_ascii(byte_value: int) -> bool:
    """Return True if the byte is a printable ASCII character."""
    return 32 <= byte_value <= 126


def compute_parity_bit(byte_value: int, parity: str) -> Optional[bool]:
    """Compute the parity bit for a byte given the parity mode.

    Returns None for 'none'. For 'mark'/'space' returns True/False respectively.
    For 'even'/'odd' computes the parity bit.
    """
    if parity == "none":
        return None
    ones = bin(byte_value & 0xFF).count("1")
    # Even parity: parity bit = 1 when data has an odd number of 1s (to make total even)
    if parity == "even":
        return ones % 2 == 1
    # Odd parity: parity bit = 1 when data has an even number of 1s (to make total odd)
    if parity == "odd":
        return ones % 2 == 0
    if parity == "mark":
        return True
    if parity == "space":
        return False
    raise ValueError(f"Unknown parity mode: {parity}")


def check_parity(byte_value: int, parity_bit: Optional[bool], parity: str) -> bool:
    """Return True if the parity bit matches the computed parity for the byte."""
    expected = compute_parity_bit(byte_value, parity)
    if expected is None:
        return True
    return parity_bit == expected
