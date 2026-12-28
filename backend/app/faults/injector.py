"""Fault injection for UART and I²C simulations.

Faults are explicit, recorded, and reproducible. The original simulation is
never mutated; a new simulation is produced with the fault applied.
"""

import copy
import uuid
from typing import Optional, Union

from app.schemas.events import (
    UartSimulateResponse,
    UartSimulateRequest,
    UartFaultRequest,
    UartSideConfig,
    UartConfig,
    I2cSimulateResponse,
    I2cSimulateRequest,
    I2cFaultRequest,
    I2cConfig,
    SpiSimulateResponse,
    SpiSimulateRequest,
    SpiFaultRequest,
    SpiConfig,
)
from app.simulation.uart.engine import UartEngine
from app.simulation.i2c.engine import I2cEngine
from app.simulation.spi.engine import SpiEngine


class FaultInjector:
    """Applies controlled, reproducible faults to protocol simulations."""

    def __init__(
        self,
        uart_engine: UartEngine,
        i2c_engine: I2cEngine,
        spi_engine: SpiEngine,
    ) -> None:
        self.uart_engine = uart_engine
        self.i2c_engine = i2c_engine
        self.spi_engine = spi_engine

    # ------------------------------------------------------------------
    # Dispatch
    # ------------------------------------------------------------------

    def apply(
        self,
        original: Union[
            UartSimulateResponse, I2cSimulateResponse, SpiSimulateResponse
        ],
        request: Union[UartFaultRequest, I2cFaultRequest, SpiFaultRequest],
    ) -> Union[
        UartSimulateResponse, I2cSimulateResponse, SpiSimulateResponse
    ]:
        """Apply a fault and return a new (non-mutated) simulation response."""
        protocol = original.protocol
        fault_type = request.fault_type
        fault_config = request.fault_config or {}

        if protocol == "uart":
            return self._apply_uart(
                original,  # type: ignore[arg-type]
                request,  # type: ignore[arg-type]
                fault_type,
                fault_config,
            )
        if protocol == "i2c":
            return self._apply_i2c(
                original,  # type: ignore[arg-type]
                request,  # type: ignore[arg-type]
                fault_type,
                fault_config,
            )
        if protocol == "spi":
            return self._apply_spi(
                original,  # type: ignore[arg-type]
                request,  # type: ignore[arg-type]
                fault_type,
                fault_config,
            )
        raise ValueError(f"Unknown protocol: {protocol}")

    # ------------------------------------------------------------------
    # UART faults
    # ------------------------------------------------------------------

    def _apply_uart(
        self,
        original: UartSimulateResponse,
        request: UartFaultRequest,
        fault_type: str,
        fault_config: dict,
    ) -> UartSimulateResponse:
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
            # Receiver tolerance is 1..4,000,000 baud (UartSideConfig). When no
            # explicit receiverBaudRate is supplied, choose the mismatch so it
            # stays inside that window: double up to 2,000,000 baud, and halve
            # above 2,000,000 because doubling would exceed the 4,000,000 cap.
            if "receiverBaudRate" in fault_config:
                new_baud = int(fault_config["receiverBaudRate"])
                baud_policy = "explicit"
            elif new_sender.baud_rate <= 2_000_000:
                new_baud = new_sender.baud_rate * 2
                baud_policy = "default-double"
            else:
                new_baud = new_sender.baud_rate // 2
                baud_policy = "default-halve"
            new_receiver.baud_rate = new_baud
            applied_fault["effectiveBaudRate"] = new_baud
            applied_fault["baudPolicy"] = baud_policy
            applied_fault["description"] = (
                f"Receiver baud rate changed to {new_baud} "
                f"(sender: {new_sender.baud_rate}; policy: {baud_policy})"
            )
        elif fault_type == "parityMismatch":
            new_parity = fault_config.get(
                "receiverParity", "even" if new_sender.parity != "even" else "odd"
            )
            new_receiver.parity = new_parity  # type: ignore[assignment]
            applied_fault["description"] = (
                f"Receiver parity changed to {new_parity} (sender: {new_sender.parity})"
            )
        elif fault_type == "parityError":
            applied_fault["description"] = "Parity bit(s) corrupted in transmitted frames"
        elif fault_type == "stopBitLow":
            applied_fault["description"] = "Stop bit(s) driven low"
        elif fault_type == "dataBitCorrupt":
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

        new_request = UartSimulateRequest(
            protocol="uart",
            payload=original.config.payload,
            payload_format=original.config.payload_format,
            sender=new_sender,
            receiver=new_receiver,
        )
        response = self.uart_engine.simulate(new_request)

        response.simulation_id = str(uuid.uuid4())
        response.applied_fault = applied_fault

        response.events = self._apply_uart_event_faults(
            response.events, fault_type, fault_config
        )
        self._refresh_decoded(response)
        return response

    def _apply_uart_event_faults(self, events, fault_type: str, fault_config: dict):
        events = copy.deepcopy(events)

        if fault_type == "stopBitLow":
            for ev in events:
                if ev.event_type == "stopBit":
                    ev.signal_value = False
        elif fault_type == "missingStopBit":
            events = [ev for ev in events if ev.event_type != "stopBit"]
        elif fault_type == "parityError":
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
                    if count == frame_index * 8 + bit_index:
                        ev.signal_value = not ev.signal_value
                        ev.data_value = str(int(ev.signal_value))
                        break
                    count += 1
        elif fault_type == "malformedFrame":
            removed = False
            result = []
            for ev in events:
                if ev.event_type == "startBit" and not removed:
                    removed = True
                    continue
                result.append(ev)
            events = result

        return events

    # ------------------------------------------------------------------
    # I²C faults
    # ------------------------------------------------------------------

    def _apply_i2c(
        self,
        original: I2cSimulateResponse,
        request: I2cFaultRequest,
        fault_type: str,
        fault_config: dict,
    ) -> I2cSimulateResponse:
        new_config = I2cConfig(
            clock_frequency=original.config.config.clock_frequency,
            address=original.config.config.address,
            direction=original.config.config.direction,
            data_bytes=list(original.config.config.data_bytes),
            num_bytes_to_read=original.config.config.num_bytes_to_read,
        )

        applied_fault: dict = {
            "faultType": fault_type,
            "faultConfig": dict(fault_config),
        }

        if fault_type == "nackOnAddress":
            applied_fault["description"] = "Slave NACKs the address"
        elif fault_type == "nackOnData":
            applied_fault["description"] = "Receiver NACKs a data byte"
        elif fault_type == "startMissing":
            applied_fault["description"] = "START condition removed"
        elif fault_type == "stopMissing":
            applied_fault["description"] = "STOP condition removed"
        elif fault_type == "addressNack":
            applied_fault["description"] = "Address NACKed"
        elif fault_type == "sdaStuckLow":
            applied_fault["description"] = "SDA line stuck low"
        elif fault_type == "sclStuckLow":
            applied_fault["description"] = "SCL line stuck low"
        elif fault_type == "glitchOnSda":
            applied_fault["description"] = "Glitch injected on SDA"
        else:
            applied_fault["description"] = f"Unknown fault type: {fault_type}"

        new_request = I2cSimulateRequest(
            protocol="i2c",
            config=new_config,
        )
        response = self.i2c_engine.simulate(new_request)

        response.simulation_id = str(uuid.uuid4())
        response.applied_fault = applied_fault

        response.events = self._apply_i2c_event_faults(
            response.events, fault_type, fault_config, response.transactions
        )
        self._refresh_decoded(response)
        return response

    def _apply_i2c_event_faults(
        self, events, fault_type: str, fault_config: dict, transactions
    ):
        events = copy.deepcopy(events)

        def ev_type(ev):
            return ev.get("eventType") if isinstance(ev, dict) else ev.event_type

        def ev_name(ev):
            return ev.get("signalName") if isinstance(ev, dict) else ev.signal_name

        if fault_type == "startMissing":
            events = [ev for ev in events if ev_type(ev) != "startCondition"]
        elif fault_type == "stopMissing":
            events = [ev for ev in events if ev_type(ev) != "stopCondition"]
        elif fault_type == "nackOnAddress":
            # Force address ACK to NACK (SDA high during address ack)
            for ev in events:
                if ev_type(ev) == "addressAck":
                    if isinstance(ev, dict):
                        ev["signalValue"] = True
                        ev["dataValue"] = "NACK"
                    else:
                        ev.signal_value = True
                        ev.data_value = "NACK"
        elif fault_type == "nackOnData":
            # Force first data ACK to NACK
            done = False
            for ev in events:
                if ev_type(ev) == "dataAck" and not done:
                    if isinstance(ev, dict):
                        ev["signalValue"] = True
                        ev["dataValue"] = "NACK"
                    else:
                        ev.signal_value = True
                        ev.data_value = "NACK"
                    done = True
        elif fault_type == "sdaStuckLow":
            for ev in events:
                if ev_name(ev) == "SDA":
                    if isinstance(ev, dict):
                        ev["signalValue"] = False
                    else:
                        ev.signal_value = False
        elif fault_type == "sclStuckLow":
            for ev in events:
                if ev_name(ev) == "SCL":
                    if isinstance(ev, dict):
                        ev["signalValue"] = False
                    else:
                        ev.signal_value = False
        elif fault_type == "glitchOnSda":
            # Invert the first SDA data bit event
            for ev in events:
                et = ev_type(ev)
                if et == "dataBit" or et == "addressBit":
                    if isinstance(ev, dict):
                        ev["signalValue"] = not ev["signalValue"]
                        ev["dataValue"] = str(int(ev["signalValue"]))
                    else:
                        ev.signal_value = not ev.signal_value
                        ev.data_value = str(int(ev.signal_value))
                    break

        return events

    # ------------------------------------------------------------------
    # SPI faults
    # ------------------------------------------------------------------

    def _apply_spi(
        self,
        original: SpiSimulateResponse,
        request: SpiFaultRequest,
        fault_type: str,
        fault_config: dict,
    ) -> SpiSimulateResponse:
        new_config = SpiConfig(
            clock_frequency=original.config.config.clock_frequency,
            cpol=original.config.config.cpol,
            cpha=original.config.config.cpha,
            bit_order=original.config.config.bit_order,
            chip_select=original.config.config.chip_select,
            data_bytes=list(original.config.config.data_bytes),
            num_bytes_to_read=original.config.config.num_bytes_to_read,
        )

        applied_fault: dict = {
            "faultType": fault_type,
            "faultConfig": dict(fault_config),
        }

        if fault_type == "cpolMismatch":
            new_config.cpol = not new_config.cpol
            applied_fault["description"] = (
                f"Clock polarity changed to CPOL={new_config.cpol}"
            )
        elif fault_type == "cphaMismatch":
            new_config.cpha = not new_config.cpha
            applied_fault["description"] = (
                f"Clock phase changed to CPHA={new_config.cpha}"
            )
        elif fault_type == "csGlitch":
            new_config.chip_select = False
            applied_fault["description"] = "Chip select deasserted mid-transaction"
        elif fault_type == "mosiStuckLow":
            applied_fault["description"] = "MOSI line stuck low"
        elif fault_type == "misoStuckLow":
            applied_fault["description"] = "MISO line stuck low"
        elif fault_type == "sclkStuckLow":
            applied_fault["description"] = "SCLK line stuck low"
        elif fault_type == "bitOrderMismatch":
            new_config.bit_order = "lsb" if new_config.bit_order == "msb" else "msb"
            applied_fault["description"] = (
                f"Bit order changed to {new_config.bit_order}"
            )
        elif fault_type == "glitchOnMosi":
            applied_fault["description"] = "Glitch injected on MOSI"
        else:
            applied_fault["description"] = f"Unknown fault type: {fault_type}"

        new_request = SpiSimulateRequest(
            protocol="spi",
            config=new_config,
        )
        response = self.spi_engine.simulate(new_request)

        response.simulation_id = str(uuid.uuid4())
        response.applied_fault = applied_fault

        response.events = self._apply_spi_event_faults(
            response.events, fault_type, fault_config, response.transactions
        )
        self._refresh_decoded(response)
        return response

    def _apply_spi_event_faults(
        self, events, fault_type: str, fault_config: dict, transactions
    ):
        events = copy.deepcopy(events)

        def ev_type(ev):
            return ev.get("eventType") if isinstance(ev, dict) else ev.event_type

        def ev_name(ev):
            return ev.get("signalName") if isinstance(ev, dict) else ev.signal_name

        if fault_type == "csGlitch":
            # Re-assert CS (drive high) in the middle - remove later CS assertions
            cs_events = [i for i, ev in enumerate(events) if ev_type(ev) == "chipSelect"]
            if len(cs_events) > 1:
                # Keep first CS low, drive rest high (simulating glitch)
                for i in cs_events[1:]:
                    if isinstance(events[i], dict):
                        events[i]["signalValue"] = True
                    else:
                        events[i].signal_value = True
        elif fault_type == "mosiStuckLow":
            for ev in events:
                if ev_name(ev) == "MOSI" and ev_type(ev) == "dataBit":
                    if isinstance(ev, dict):
                        ev["signalValue"] = False
                        ev["dataValue"] = "0"
                    else:
                        ev.signal_value = False
                        ev.data_value = "0"
        elif fault_type == "misoStuckLow":
            for ev in events:
                if ev_name(ev) == "MISO" and ev_type(ev) == "dataBit":
                    if isinstance(ev, dict):
                        ev["signalValue"] = False
                        ev["dataValue"] = "0"
                    else:
                        ev.signal_value = False
                        ev.data_value = "0"
        elif fault_type == "sclkStuckLow":
            for ev in events:
                if ev_name(ev) == "SCLK" and ev_type(ev) == "clockTransition":
                    if isinstance(ev, dict):
                        ev["signalValue"] = False
                    else:
                        ev.signal_value = False
        elif fault_type == "glitchOnMosi":
            # Invert the first MOSI data bit
            for ev in events:
                if ev_name(ev) == "MOSI" and ev_type(ev) == "dataBit":
                    if isinstance(ev, dict):
                        ev["signalValue"] = not ev["signalValue"]
                        ev["dataValue"] = str(int(ev["signalValue"]))
                    else:
                        ev.signal_value = not ev.signal_value
                        ev.data_value = str(int(ev.signal_value))
                    break

        return events

    def _refresh_decoded(self, response):
        """Decode observed data events after a fault, preserving source payload separately."""
        def get(event, key):
            if isinstance(event, dict):
                return event[key]
            return getattr(event, {"eventType": "event_type", "signalName": "signal_name", "signalValue": "signal_value"}[key])
        def values(signal, size, lsb):
            bits = [get(e, "signalValue") for e in response.events if get(e, "eventType") == "dataBit" and get(e, "signalName") == signal]
            return [sum(int(b) << (j if lsb else size - 1 - j) for j, b in enumerate(bits[i:i+size])) for i in range(0, len(bits), size)]
        def update(prefix, data):
            response.decoded[prefix + "Hex" if prefix else "hex"] = " ".join(f"{v:02X}" for v in data)
            response.decoded[prefix + "Ascii" if prefix else "ascii"] = "".join(chr(v) if 32 <= v <= 126 else "." for v in data)
            response.decoded[prefix + "Binary" if prefix else "binary"] = " ".join(format(v, "08b") for v in data)
        if response.protocol == "uart":
            update("", values(response.config.sender.label, response.config.sender.data_bits, True))
        elif response.protocol == "i2c":
            update("data", values("SDA", 8, False))
        else:
            for signal in ("MOSI", "MISO"):
                update(signal.lower(), values(signal, 8, response.config.config.bit_order == "lsb"))
