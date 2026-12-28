"""UART simulation engine.

Produces deterministic bit-level output, timing information, frames, and
decoded representations from a payload + configuration.
"""

import uuid
from typing import Optional

from app.schemas.events import (
    UartSimulateRequest,
    UartSimulateResponse,
    UartSideConfig,
    UartConfig,
    SimulationEvent,
    UartFrame,
)
from app.simulation.uart.decoding import (
    text_to_bytes,
    bytes_to_bits,
    bytes_to_hex,
    bytes_to_ascii,
    byte_to_binary_string,
    compute_parity_bit,
    is_printable_ascii,
)
from app.simulation.uart.frames import build_frame_bits, validate_frame, stop_bit_count


class UartEngine:
    """Deterministic UART simulation engine."""

    def simulate(
        self,
        request: UartSimulateRequest,
        simulation_id: Optional[str] = None,
    ) -> UartSimulateResponse:
        """Run a UART simulation and return structured results."""
        sim_id = simulation_id or str(uuid.uuid4())

        sender = request.sender
        receiver = request.receiver

        # Use sender config for transmission; receiver config for decoding expectations
        tx_config = UartConfig(
            baud_rate=sender.baud_rate,
            data_bits=sender.data_bits,
            parity=sender.parity,
            stop_bits=sender.stop_bits,
        )
        rx_config = UartConfig(
            baud_rate=receiver.baud_rate,
            data_bits=receiver.data_bits,
            parity=receiver.parity,
            stop_bits=receiver.stop_bits,
        )

        bit_duration = 1.0 / tx_config.baud_rate

        # Convert payload to bytes
        byte_values = self._payload_to_bytes(request.payload, request.payload_format)

        # Build frames
        frames: list[UartFrame] = []
        events: list[SimulationEvent] = []
        time = 0.0
        event_index = 0

        def add_event(
            event_type: str,
            signal_name: str,
            signal_value: bool,
            bit_index: Optional[int] = None,
            data_value: Optional[str] = None,
        ) -> None:
            nonlocal event_index, time
            events.append(
                SimulationEvent(
                    event_id=f"{sim_id}-evt-{event_index}",
                    protocol="uart",
                    event_type=event_type,
                    timestamp=time,
                    signal_name=signal_name,
                    signal_value=signal_value,
                    bit_index=bit_index,
                    data_value=data_value,
                )
            )
            event_index += 1

        # Idle before first frame
        add_event("idle", sender.label, True)

        for frame_idx, byte_value in enumerate(byte_values):
            frame_bits = build_frame_bits(byte_value, tx_config)
            sb_count = stop_bit_count(tx_config)

            # Frame start
            add_event("frameStart", sender.label, True, bit_index=None,
                      data_value=f"frame {frame_idx}")

            # Start bit (low)
            add_event("startBit", sender.label, False, bit_index=0)
            time += bit_duration

            # Data bits (LSB first)
            for bit_idx, bit_value in enumerate(frame_bits["data_bits"]):
                add_event("dataBit", sender.label, bit_value, bit_index=bit_idx + 1,
                          data_value=str(int(bit_value)))
                time += bit_duration

            # Parity bit
            if tx_config.parity != "none" and frame_bits["parity_bit"] is not None:
                parity_bit_index = tx_config.data_bits + 1
                add_event("parityBit", sender.label, frame_bits["parity_bit"],
                          bit_index=parity_bit_index,
                          data_value=str(int(frame_bits["parity_bit"])))
                time += bit_duration

            # Stop bits
            for stop_i in range(sb_count):
                add_event("stopBit", sender.label, True,
                          bit_index=tx_config.data_bits + (1 if tx_config.parity != "none" else 0) + stop_i + 1)
                time += bit_duration

            # Frame end / idle
            add_event("frameEnd", sender.label, True, bit_index=None,
                      data_value=f"frame {frame_idx}")
            add_event("idle", sender.label, True)
            time += bit_duration

            # Validate frame
            is_valid, validation_errors = validate_frame(frame_bits, tx_config, byte_value)
            frames.append(
                UartFrame(
                    frame_index=frame_idx,
                    start_bit=frame_bits["start_bit"],
                    data_bits=frame_bits["data_bits"],
                    parity_bit=frame_bits["parity_bit"],
                    stop_bits=[True] * sb_count,
                    is_valid=is_valid,
                    validation_errors=validation_errors,
                )
            )

        # Decoded output
        decoded = self._build_decoded([b & ((1 << sender.data_bits) - 1) for b in byte_values], request.payload_format)

        # Timing
        total_bits = sum(
            1 + len(f.data_bits) + (1 if f.parity_bit is not None else 0) + len(f.stop_bits)
            for f in frames
        )
        total_duration = total_bits * bit_duration

        response = UartSimulateResponse(
            simulation_id=sim_id,
            protocol="uart",
            config=request,
            events=events,
            frames=frames,
            decoded=decoded,
            timing={
                "bitDuration": bit_duration,
                "baudRate": tx_config.baud_rate,
                "totalBits": total_bits,
                "totalDuration": total_duration,
            },
            applied_fault=None,
        )
        return response

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _payload_to_bytes(self, payload: str, payload_format: str) -> list[int]:
        """Convert payload string to a list of byte values."""
        if payload_format == "text":
            return text_to_bytes(payload)
        if payload_format == "ascii":
            return text_to_bytes(payload)
        if payload_format == "binary":
            # Expect a string of 0/1, multiple of 8
            bits = [c for c in payload if c in "01"]
            if len(bits) % 8 != 0:
                raise ValueError("Binary payload length must be a multiple of 8")
            bytes_out = []
            for i in range(0, len(bits), 8):
                byte_str = "".join(bits[i:i + 8])
                bytes_out.append(int(byte_str, 2))
            return bytes_out
        if payload_format == "hex":
            # Expect hex pairs, optionally separated by spaces
            clean = payload.replace(" ", "").replace(":", "")
            if len(clean) % 2 != 0:
                raise ValueError("Hex payload must have an even number of digits")
            return [int(clean[i:i + 2], 16) for i in range(0, len(clean), 2)]
        # Default: treat as text
        return text_to_bytes(payload)

    def _build_decoded(self, byte_values: list[int], payload_format: str) -> dict:
        """Build the decoded output dictionary."""
        original = ""
        try:
            original = bytes(byte_values).decode("ascii", errors="replace")
        except Exception:
            original = ""

        hex_values = bytes_to_hex(byte_values)
        ascii_values = bytes_to_ascii(byte_values)
        binary_values = " ".join(byte_to_binary_string(b) for b in byte_values)

        return {
            "original": original,
            "hex": hex_values,
            "ascii": ascii_values,
            "binary": binary_values,
            "byteCount": len(byte_values),
            "payloadFormat": payload_format,
        }
