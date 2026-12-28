"""UART frame construction and validation."""

from typing import Optional

from app.schemas.events import UartConfig, UartSideConfig
from app.simulation.uart.decoding import compute_parity_bit, check_parity


def build_frame_bits(
    byte_value: int,
    config: UartConfig,
) -> dict:
    """Build the complete bit sequence for one UART frame.

    Returns a dict with start_bit, data_bits (LSB first), parity_bit, stop_bits.
    """
    data_bits = [bool((byte_value >> i) & 1) for i in range(config.data_bits)]
    parity_bit = compute_parity_bit(byte_value & ((1 << config.data_bits) - 1), config.parity)

    if config.stop_bits == 1:
        stop_bits = [True]
    elif config.stop_bits == 2:
        stop_bits = [True, True]
    elif config.stop_bits == 1.5:
        # Model 1.5 stop bits as two stop bits for bit-level simulation
        stop_bits = [True, True]
    else:
        stop_bits = [True]

    return {
        "start_bit": False,
        "data_bits": data_bits,
        "parity_bit": parity_bit,
        "stop_bits": stop_bits,
    }


def validate_frame(
    frame_bits: dict,
    config: UartConfig,
    byte_value: int,
) -> tuple[bool, list[str]]:
    """Validate a UART frame against its configuration.

    Returns (is_valid, list_of_errors).
    """
    errors: list[str] = []

    # Start bit must be low
    if frame_bits["start_bit"] != False:
        errors.append("Start bit is not low")

    # Data bits count must match config
    if len(frame_bits["data_bits"]) != config.data_bits:
        errors.append(
            f"Data bit count {len(frame_bits['data_bits'])} != configured {config.data_bits}"
        )

    # Parity check
    parity_bit = frame_bits.get("parity_bit")
    if config.parity != "none":
        if parity_bit is None:
            errors.append("Parity bit missing but parity is enabled")
        elif not check_parity(byte_value & ((1 << config.data_bits) - 1), parity_bit, config.parity):
            errors.append("Parity bit does not match computed parity")

    # Stop bits must all be high
    for i, sb in enumerate(frame_bits["stop_bits"]):
        if sb != True:
            errors.append(f"Stop bit {i} is not high")

    return len(errors) == 0, errors


def stop_bit_count(config: UartConfig) -> int:
    """Return the number of stop bits to simulate."""
    if config.stop_bits == 1.5:
        return 2  # modeled as two stop bits at bit level
    return int(config.stop_bits)
