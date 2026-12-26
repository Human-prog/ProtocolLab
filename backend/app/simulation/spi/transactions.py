"""SPI transaction construction and validation."""

from typing import Optional

from app.schemas.events import SpiConfig


def build_transaction_bits(
    config: SpiConfig,
) -> dict:
    """Build the complete bit sequence for one SPI transaction.

    Returns a dict with mosi_bytes, miso_bytes, and timing metadata.
    SPI is full-duplex: MOSI and MISO shift simultaneously on each clock edge.
    """
    mosi_bytes = list(config.data_bytes) if config.data_bytes else [0x00]
    num_miso = config.num_bytes_to_read if config.num_bytes_to_read > 0 else len(mosi_bytes)

    # MOSI bits: order depends on bit_order config
    mosi_bits_all: list[list[bool]] = []
    for byte_value in mosi_bytes:
        if config.bit_order == "lsb":
            bits = [bool((byte_value >> i) & 1) for i in range(8)]
        else:
            bits = [bool((byte_value >> (7 - i)) & 1) for i in range(8)]
        mosi_bits_all.append(bits)

    # MISO bits: slave response (simulated as echo of MOSI for demo, or 0x00)
    miso_bits_all: list[list[bool]] = []
    for _ in range(num_miso):
        # Simple model: MISO echoes MOSI if available, else 0x00
        miso_bits_all.append([False] * 8)

    return {
        "chip_select_active": config.chip_select,
        "clock_polarity": config.cpol,
        "clock_phase": config.cpha,
        "bit_order": config.bit_order,
        "mosi_bytes": mosi_bits_all,
        "miso_bytes": miso_bits_all,
    }


def validate_transaction(
    transaction_bits: dict,
    config: SpiConfig,
) -> tuple[bool, list[str]]:
    """Validate an SPI transaction against its configuration.

    Returns (is_valid, list_of_errors).
    """
    errors: list[str] = []

    # Chip select must be asserted
    if not transaction_bits.get("chip_select_active", False):
        errors.append("Chip select not asserted")

    # MOSI bytes must be present
    mosi_bytes = transaction_bits.get("mosi_bytes", [])
    if len(mosi_bytes) == 0:
        errors.append("No MOSI bytes in transaction")

    # Each MOSI byte must be 8 bits
    for i, byte_bits in enumerate(mosi_bytes):
        if len(byte_bits) != 8:
            errors.append(f"MOSI byte {i} has {len(byte_bits)} bits, expected 8")

    # MISO byte count must match expectation
    miso_bytes = transaction_bits.get("miso_bytes", [])
    expected_miso = config.num_bytes_to_read if config.num_bytes_to_read > 0 else len(mosi_bytes)
    if len(miso_bytes) != expected_miso:
        errors.append(
            f"MISO byte count {len(miso_bytes)} != expected {expected_miso}"
        )

    # Bit order must be valid
    if config.bit_order not in ("msb", "lsb"):
        errors.append(f"Invalid bit order: {config.bit_order}")

    return len(errors) == 0, errors


def half_period(clock_frequency: int) -> float:
    """Return the SCLK half-period in seconds."""
    return 1.0 / (2.0 * clock_frequency)
