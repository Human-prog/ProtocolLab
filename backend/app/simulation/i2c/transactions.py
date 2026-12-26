"""I²C transaction construction and validation."""

from typing import Optional

from app.schemas.events import I2cConfig


def build_transaction_bits(
    config: I2cConfig,
) -> dict:
    """Build the complete bit sequence for one I²C transaction.

    Returns a dict with address_bits, read_write_bit, address_ack,
    data_bytes, data_acks, start_bit, stop_bit.
    """
    address = config.address & 0x7F
    # 7 address bits, MSB first
    address_bits = [bool((address >> (6 - i)) & 1) for i in range(7)]
    read_write_bit = config.direction == "read"

    # ACK logic: ACK (low) for a recognized address; NACK (high) for general
    # call address (0x00) which no slave should acknowledge on write.
    # Default: slave ACKs (False = low).
    address_ack = address == 0 and config.direction == "write"

    # Build data bytes
    data_bytes: list[list[bool]] = []
    data_acks: list[bool] = []

    if config.direction == "write":
        bytes_to_send = list(config.data_bytes) if config.data_bytes else [0x00]
        for byte_value in bytes_to_send:
            bits = [bool((byte_value >> (7 - i)) & 1) for i in range(8)]
            data_bytes.append(bits)
            # Slave ACKs each data byte (low = ACK)
            data_acks.append(False)
    else:
        # Read: master reads num_bytes_to_read bytes from slave
        num = config.num_bytes_to_read if config.num_bytes_to_read > 0 else 1
        for _ in range(num):
            # Slave sends 0x00 by default; ACKed by master except last
            bits = [False] * 8
            data_bytes.append(bits)
            data_acks.append(False)

    return {
        "start_bit": True,
        "address_bits": address_bits,
        "read_write_bit": read_write_bit,
        "address_ack": address_ack,
        "data_bytes": data_bytes,
        "data_acks": data_acks,
        "stop_bit": True,
    }


def validate_transaction(
    transaction_bits: dict,
    config: I2cConfig,
) -> tuple[bool, list[str]]:
    """Validate an I²C transaction against its configuration.

    Returns (is_valid, list_of_errors).
    """
    errors: list[str] = []

    # START must be present
    if not transaction_bits.get("start_bit", False):
        errors.append("START condition missing")

    # STOP must be present
    if not transaction_bits.get("stop_bit", False):
        errors.append("STOP condition missing")

    # Address must be 7 bits
    addr_bits = transaction_bits.get("address_bits", [])
    if len(addr_bits) != 7:
        errors.append(f"Address bit count {len(addr_bits)} != 7")

    # General call address (0) with write is reserved
    if len(addr_bits) == 7 and all(b is False for b in addr_bits):
        if config.direction == "write":
            errors.append("General call address (0x00) reserved for write")

    # Data bytes count
    data_bytes = transaction_bits.get("data_bytes", [])
    if config.direction == "write" and len(data_bytes) == 0:
        errors.append("No data bytes for write transaction")
    if config.direction == "read" and len(data_bytes) == 0:
        errors.append("No data bytes for read transaction")

    return len(errors) == 0, errors


def half_period(clock_frequency: int) -> float:
    """Return the SCL half-period in seconds."""
    return 1.0 / (2.0 * clock_frequency)
