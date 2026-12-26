"""Fault injection for UART simulations.

Faults are explicit, recorded, and reproducible. The original simulation is
never mutated; a new simulation is produced with the fault applied.
"""

from typing import Optional

from app.schemas.events import (
    UartSimulateResponse,
    UartSimulateRequest,
    UartFaultRequest,
    UartSideConfig,
    UartConfig,
)
from app.simulation.uart.engine import UartEngine


class FaultInjector:
    """Applies controlled, reproducible faults to UART simulations."""

    def __init__(self, uart_engine: UartEngine) -> None:
        self.uart_engine = uart_engine

    def apply(
        self,
        original: UartSimulateResponse,
        request: UartFaultRequest,
    ) -> UartSimulateResponse:
        """Apply a fault and return a new (non-mutated) simulation response."""
        fault_type = request.fault_type
        fault_config = request.fault_config or {}

        # Build a modified config based on the original request
        new_sender = UartSideConfig(
            label=original.config.sender.label,
            baud_rate=original.config.sender.baud_rate,
            data_bits=original.config.sender.data_bits,
            parity=original.config.sender.parity,
            stop_bits=original.config.sender.stop_bits,
        )
        new_receiver = UartSideConfig(
            label=original.config.receiver.label,
            baud_rate=original.config.receiver.baud_rate,
            data_bits=original.config.receiver.data_bits,
            parity=original.config.receiver.parity,
            stop_bits=original.config.receiver.stop_bits,
        )

        applied_fault: dict = {
            "faultType": fault_type,
            "faultConfig": dict(fault_config),
        }

        if fault_type == "baudMismatch":
            # Change receiver baud rate to create a mismatch
            new_baud = int(fault_config.get("receiverBaudRate", new_sender.baud_rate * 2))
            new_receiver.baud_rate = new_baud
            applied_fault["description"] = (
                f"Receiver baud rate changed to {new_baud} (sender: {new_sender.baud_rate})"
            )

        elif fault_type == "parityMismatch":
            # Change receiver parity to create a mismatch
            new_parity = fault_config.get("receiverParity", "even" if new_sender.parity != "even" else "odd")
            new_receiver.parity = new_parity  # type: ignore[assignment]
            applied_fault["description"] = (
                f"Receiver parity changed to {new_parity} (sender: {new_sender.parity})"
            )

        elif fault_type == "parityError":
            # Corrupt the parity bit in the transmitted frames (applied at event level below)
            applied_fault["description"] = "Parity bit(s) corrupted in transmitted frames"

        elif fault_type == "stopBitLow":
            # Drive stop bit(s) low
            applied_fault["description"] = "Stop bit(s) driven low"

        elif fault_type == "dataBitCorrupt":
            # Corrupt a specific data bit
            bit_index = int(fault_config.get("bitIndex", 0))
            frame_index = int(fault_config.get("frameIndex", 0))
            applied_fault["description"] = (
                f"Data bit {bit_index} in frame {frame_index} corrupted"
            )

        elif fault_type == "missingStopBit":
            applied_fault["description"] = "Stop bit removed from frames"

        elif fault_type == "malformedFrame":
            applied_fault["description"] = "Frame structure made malformed"

        else:
            applied_fault["description"] = f"Unknown fault type: {fault_type}"

        # Re-simulate with modified config (for baudMismatch, parityMismatch)
        new_request = UartSimulateRequest(
            protocol="uart",
            payload=original.config.payload,
            payload_format=original.config.payload_format,
            sender=new_sender,
            receiver=new_receiver,
        )
        response = self.uart_engine.simulate(new_request)

        # Override simulation_id and mark the applied fault
        response.simulation_id = str(__import__("uuid").uuid4())
        response.applied_fault = applied_fault

        # For event-level faults (parityError, stopBitLow, dataBitCorrupt, missingStopBit),
        # modify the events directly to introduce the observable difference
        response.events = self._apply_event_faults(
            response.events, fault_type, fault_config, response.frames
        )

        return response

    def _apply_event_faults(
        self,
        events,
        fault_type: str,
        fault_config: dict,
        frames,
    ):
        """Apply event-level faults without mutating the original list."""
        import copy

        events = copy.deepcopy(events)

        if fault_type == "stopBitLow":
            # Drive all stop bits low
            for ev in events:
                if ev.event_type == "stopBit":
                    ev.signal_value = False
                    ev.actual_state = "low"
        elif fault_type == "missingStopBit":
            # Remove stop bit events
            events = [ev for ev in events if ev.event_type != "stopBit"]
        elif fault_type == "parityError":
            # Invert parity bit events
            for ev in events:
                if ev.event_type == "parityBit":
                    ev.signal_value = not ev.signal_value
                    ev.data_value = str(int(ev.signal_value))
        elif fault_type == "dataBitCorrupt":
            bit_index = int(fault_config.get("bitIndex", 0))
            frame_index = int(fault_config.get("frameIndex", 0))
            count = 0
            for ev in events:
                if ev.event_type == "dataBit":
                    if count == frame_index * 8 + bit_index:  # rough mapping
                        ev.signal_value = not ev.signal_value
                        ev.data_value = str(int(ev.signal_value))
                        break
                    count += 1
        elif fault_type == "malformedFrame":
            # Remove the start bit from the first frame to make it malformed
            removed = False
            result = []
            for ev in events:
                if ev.event_type == "startBit" and not removed:
                    removed = True
                    continue  # drop the start bit -> malformed
                result.append(ev)
            events = result

        return events
