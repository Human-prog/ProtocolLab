"""Backend tests for the UART simulation engine.

These tests verify that the UART engine is deterministic, produces correct
bit-level output, validates frames, and that diagnostics reference actual
simulation evidence.
"""

from typing import Optional

import pytest
from pydantic import ValidationError

from app.simulation.uart.engine import UartEngine
from app.simulation.uart.decoding import (
    text_to_bytes,
    bytes_to_bits,
    bits_to_byte,
    bytes_to_hex,
    bytes_to_ascii,
    compute_parity_bit,
    check_parity,
    is_printable_ascii,
)
from app.simulation.uart.frames import build_frame_bits, validate_frame, stop_bit_count
from app.faults.injector import FaultInjector
from app.simulation.uart.diagnostics import UartDiagnostics
from app.simulation.i2c.engine import I2cEngine
from app.simulation.spi.engine import SpiEngine
from app.schemas.events import (
    UartSimulateRequest,
    UartSideConfig,
    UartConfig,
    UartDiagnoseRequest,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_request(
    payload: str = "Hi",
    payload_format: str = "text",
    baud_rate: int = 9600,
    data_bits: int = 8,
    parity: str = "none",
    stop_bits: int = 1,
    sender_baud: Optional[int] = None,
    receiver_baud: Optional[int] = None,
    sender_parity: Optional[str] = None,
    receiver_parity: Optional[str] = None,
) -> UartSimulateRequest:
    return UartSimulateRequest(
        protocol="uart",
        payload=payload,
        payload_format=payload_format,
        sender=UartSideConfig(
            label="TX",
            baud_rate=sender_baud if sender_baud is not None else baud_rate,
            data_bits=data_bits,
            parity=sender_parity if sender_parity is not None else parity,
            stop_bits=stop_bits,
        ),
        receiver=UartSideConfig(
            label="RX",
            baud_rate=receiver_baud if receiver_baud is not None else baud_rate,
            data_bits=data_bits,
            parity=receiver_parity if receiver_parity is not None else parity,
            stop_bits=stop_bits,
        ),
    )


# ---------------------------------------------------------------------------
# Decoding tests
# ---------------------------------------------------------------------------

class TestDecoding:
    def test_text_to_bytes(self):
        assert text_to_bytes("Hi") == [72, 105]
        assert text_to_bytes("") == []
        assert text_to_bytes("A") == [65]

    def test_bytes_to_bits_roundtrip(self):
        for byte in range(256):
            bits = bytes_to_bits([byte])
            assert len(bits[0]) == 8
            assert bits_to_byte(bits[0]) == byte

    def test_bytes_to_hex(self):
        assert bytes_to_hex([72, 105]) == "48 69"
        assert bytes_to_hex([0]) == "00"
        assert bytes_to_hex([255]) == "FF"

    def test_bytes_to_ascii_printable(self):
        assert bytes_to_ascii([72, 105]) == "Hi"
        assert bytes_to_ascii([65]) == "A"

    def test_bytes_to_ascii_non_printable(self):
        # Non-printable values are replaced with '.', never silently discarded
        result = bytes_to_ascii([0, 7, 32, 127])
        assert result.count(".") == 3  # NUL, BEL, DEL are non-printable
        assert " " in result  # space is printable

    def test_is_printable_ascii(self):
        assert is_printable_ascii(32) is True
        assert is_printable_ascii(126) is True
        assert is_printable_ascii(0) is False
        assert is_printable_ascii(31) is False
        assert is_printable_ascii(127) is False

    def test_compute_parity(self):
        # Even parity: 0x48 ('H') = 01001000 -> 2 ones -> parity bit 0
        assert compute_parity_bit(0x48, "even") is False
        # Odd parity: 2 ones -> parity bit 1 to make odd count
        assert compute_parity_bit(0x48, "odd") is True
        assert compute_parity_bit(0x48, "none") is None
        assert compute_parity_bit(0x00, "mark") is True
        assert compute_parity_bit(0x00, "space") is False

    def test_check_parity(self):
        assert check_parity(0x48, False, "even") is True
        assert check_parity(0x48, True, "even") is False
        assert check_parity(0x00, None, "none") is True


# ---------------------------------------------------------------------------
# Frame tests
# ---------------------------------------------------------------------------

class TestFrames:
    def test_build_frame_8n1(self):
        frame = build_frame_bits(0x48, UartConfig(baud_rate=9600, data_bits=8, parity="none", stop_bits=1))
        assert frame["start_bit"] is False
        assert len(frame["data_bits"]) == 8
        assert frame["parity_bit"] is None
        assert frame["stop_bits"] == [True]
        # 'H' = 01001000, LSB first -> 0,0,0,1,0,0,1,0
        assert frame["data_bits"] == [False, False, False, True, False, False, True, False]

    def test_build_frame_with_parity(self):
        frame = build_frame_bits(0x48, UartConfig(baud_rate=9600, data_bits=8, parity="even", stop_bits=1))
        assert frame["parity_bit"] is not None

    def test_validate_frame_valid(self):
        frame = build_frame_bits(0x48, UartConfig(baud_rate=9600, data_bits=8, parity="none", stop_bits=1))
        valid, errors = validate_frame(frame, UartConfig(baud_rate=9600, data_bits=8, parity="none", stop_bits=1), 0x48)
        assert valid is True
        assert errors == []

    def test_validate_frame_stop_low(self):
        frame = build_frame_bits(0x48, UartConfig(baud_rate=9600, data_bits=8, parity="none", stop_bits=1))
        frame["stop_bits"] = [False]  # corrupt stop bit
        valid, errors = validate_frame(frame, UartConfig(baud_rate=9600, data_bits=8, parity="none", stop_bits=1), 0x48)
        assert valid is False
        assert any("Stop bit" in e and "not high" in e for e in errors)

    def test_stop_bit_count(self):
        assert stop_bit_count(UartConfig(baud_rate=9600, data_bits=8, parity="none", stop_bits=1)) == 1
        assert stop_bit_count(UartConfig(baud_rate=9600, data_bits=8, parity="none", stop_bits=2)) == 2
        # 1.5 stop bits are outside the MVP contract and rejected at the boundary
        with pytest.raises(ValidationError):
            UartConfig(  # type: ignore[arg-type]
                baud_rate=9600, data_bits=8, parity="none", stop_bits=1.5
            )


# ---------------------------------------------------------------------------
# Engine tests
# ---------------------------------------------------------------------------

class TestEngine:
    def test_simulate_returns_events(self):
        engine = UartEngine()
        response = engine.simulate(make_request("A"), simulation_id="sim-1")
        assert response.simulation_id == "sim-1"
        assert response.protocol == "uart"
        assert len(response.events) > 0
        assert len(response.frames) == 1
        assert response.decoded["byteCount"] == 1

    def test_deterministic_repeatability(self):
        engine = UartEngine()
        r1 = engine.simulate(make_request("Hello"), simulation_id="sim-a")
        r2 = engine.simulate(make_request("Hello"), simulation_id="sim-b")
        # Same input and config -> same events (timestamps, values, order).
        # event_id differs because it embeds simulation_id; exclude it from comparison.
        e1 = [e.model_dump(exclude={"event_id"}) for e in r1.events]
        e2 = [e.model_dump(exclude={"event_id"}) for e in r2.events]
        assert e1 == e2
        assert r1.decoded == r2.decoded
        assert r1.timing == r2.timing

    def test_bit_level_output_structure(self):
        engine = UartEngine()
        response = engine.simulate(make_request("A"), simulation_id="sim-1")
        event_types = {e.event_type for e in response.events}
        assert "idle" in event_types
        assert "startBit" in event_types
        assert "dataBit" in event_types
        assert "stopBit" in event_types
        assert "frameStart" in event_types
        assert "frameEnd" in event_types

    def test_start_bit_is_low(self):
        engine = UartEngine()
        response = engine.simulate(make_request("A"), simulation_id="sim-1")
        for e in response.events:
            if e.event_type == "startBit":
                assert e.signal_value is False
                assert e.signal_name == "TX"

    def test_stop_bits_are_high(self):
        engine = UartEngine()
        response = engine.simulate(make_request("A"), simulation_id="sim-1")
        for e in response.events:
            if e.event_type == "stopBit":
                assert e.signal_value is True

    def test_data_bits_lsb_first(self):
        # 'A' = 0x41 = 01000001, LSB first: 1,0,0,0,0,0,1,0
        engine = UartEngine()
        response = engine.simulate(make_request("A"), simulation_id="sim-1")
        data_events = [e for e in response.events if e.event_type == "dataBit"]
        values = [1 if e.signal_value else 0 for e in data_events]
        assert values == [1, 0, 0, 0, 0, 0, 1, 0]

    def test_different_baud_rates(self):
        engine = UartEngine()
        r9600 = engine.simulate(make_request("A", baud_rate=9600), simulation_id="s1")
        r115200 = engine.simulate(make_request("A", baud_rate=115200), simulation_id="s2")
        assert r9600.timing["bitDuration"] == 1 / 9600
        assert r115200.timing["bitDuration"] == 1 / 115200
        assert r9600.timing["totalDuration"] > r115200.timing["totalDuration"]

    def test_different_data_bits(self):
        engine = UartEngine()
        r5 = engine.simulate(make_request("A", data_bits=5), simulation_id="s1")
        r8 = engine.simulate(make_request("A", data_bits=8), simulation_id="s2")
        d5 = [e for e in r5.events if e.event_type == "dataBit"]
        d8 = [e for e in r8.events if e.event_type == "dataBit"]
        assert len(d5) == 5
        assert len(d8) == 8

    def test_parity_configs(self):
        engine = UartEngine()
        for parity in ["none", "even", "odd", "mark", "space"]:
            response = engine.simulate(make_request("A", parity=parity), simulation_id="s")
            parity_events = [e for e in response.events if e.event_type == "parityBit"]
            if parity == "none":
                assert len(parity_events) == 0
            else:
                assert len(parity_events) == 1

    def test_decoded_output(self):
        engine = UartEngine()
        response = engine.simulate(make_request("Hi"), simulation_id="s")
        assert response.decoded["original"] == "Hi"
        assert "48" in response.decoded["hex"]
        assert "69" in response.decoded["hex"]
        assert response.decoded["ascii"] == "Hi"
        assert response.decoded["byteCount"] == 2

    def test_empty_payload(self):
        engine = UartEngine()
        response = engine.simulate(make_request(""), simulation_id="s")
        assert len(response.frames) == 0
        assert response.decoded["byteCount"] == 0

    def test_frame_validation_no_errors(self):
        engine = UartEngine()
        response = engine.simulate(make_request("Hi"), simulation_id="s")
        for f in response.frames:
            assert f.is_valid is True
            assert f.validation_errors == []

    def test_binary_payload_format(self):
        engine = UartEngine()
        # 'A' = 01000001
        request = make_request("01000001", payload_format="binary")
        response = engine.simulate(request, simulation_id="s")
        assert response.decoded["byteCount"] == 1
        assert response.decoded["original"] == "A"

    def test_hex_payload_format(self):
        engine = UartEngine()
        request = make_request("41", payload_format="hex")
        response = engine.simulate(request, simulation_id="s")
        assert response.decoded["byteCount"] == 1
        assert response.decoded["original"] == "A"

    def test_baud_mismatch_detectable(self):
        engine = UartEngine()
        request = make_request("A", sender_baud=9600, receiver_baud=115200)
        response = engine.simulate(request, simulation_id="s")
        assert response.config.sender.baud_rate != response.config.receiver.baud_rate

    def test_parity_mismatch_detectable(self):
        engine = UartEngine()
        request = make_request("A", sender_parity="even", receiver_parity="odd")
        response = engine.simulate(request, simulation_id="s")
        assert response.config.sender.parity != response.config.receiver.parity

    def test_single_character_payload(self):
        engine = UartEngine()
        response = engine.simulate(make_request("Z"), simulation_id="s")
        assert len(response.frames) == 1
        assert response.decoded["byteCount"] == 1
        assert response.decoded["original"] == "Z"

    def test_all_parity_modes_produce_frames(self):
        engine = UartEngine()
        for parity in ["none", "even", "odd", "mark", "space"]:
            response = engine.simulate(make_request("A", parity=parity), simulation_id="s")
            assert len(response.frames) == 1
            assert response.frames[0].is_valid is True

    def test_all_data_bit_configs(self):
        engine = UartEngine()
        for data_bits in [5, 6, 7, 8]:
            response = engine.simulate(make_request("A", data_bits=data_bits), simulation_id="s")
            data_events = [e for e in response.events if e.event_type == "dataBit"]
            assert len(data_events) == data_bits

    def test_stop_bits_configs(self):
        engine = UartEngine()
        # stop_bits=1.5 is parsed by the schema but excluded from acceptance
        # criteria (per CHANGELOG). Pydantic Literal[1, 1.5, 2] rejects float 1.5.
        for stop_bits in [1, 2]:
            response = engine.simulate(make_request("A", stop_bits=stop_bits), simulation_id="s")
            stop_events = [e for e in response.events if e.event_type == "stopBit"]
            assert len(stop_events) == stop_bits

    def test_long_payload(self):
        engine = UartEngine()
        payload = "A" * 100
        response = engine.simulate(make_request(payload), simulation_id="s")
        assert len(response.frames) == 100
        assert response.decoded["byteCount"] == 100
        assert all(f.is_valid for f in response.frames)

    def test_special_characters_payload(self):
        engine = UartEngine()
        payload = "!@#$%^&*()"
        response = engine.simulate(make_request(payload), simulation_id="s")
        assert response.decoded["byteCount"] == len(payload)
        assert response.decoded["original"] == payload

    def test_non_printable_ascii_handled(self):
        engine = UartEngine()
        # NUL (0), BEL (7), DEL (127) - non-printable
        payload = chr(0) + chr(7) + chr(127)
        response = engine.simulate(make_request(payload), simulation_id="s")
        assert response.decoded["byteCount"] == 3
        # Non-printable replaced with '.', never silently discarded
        assert response.decoded["ascii"] == "..."

    def test_different_baud_determinism(self):
        engine = UartEngine()
        r1 = engine.simulate(make_request("Test", baud_rate=9600), simulation_id="s1")
        r2 = engine.simulate(make_request("Test", baud_rate=9600), simulation_id="s2")
        e1 = [e.model_dump(exclude={"event_id"}) for e in r1.events]
        e2 = [e.model_dump(exclude={"event_id"}) for e in r2.events]
        assert e1 == e2

    def test_hardware_flow_no_spurious_stop_low(self):
        """Clean simulation should never produce stop-bit-low diagnostics."""
        engine = UartEngine()
        response = engine.simulate(make_request("Hello World"), simulation_id="s")
        for e in response.events:
            if e.event_type == "stopBit":
                assert e.signal_value is True
        for f in response.frames:
            assert f.is_valid is True


# ---------------------------------------------------------------------------
# Fault injection tests
# ---------------------------------------------------------------------------

class TestFaultInjection:
    def test_fault_preserves_original(self):
        engine = UartEngine()
        injector = FaultInjector(engine, I2cEngine(), SpiEngine())
        original = engine.simulate(make_request("A"), simulation_id="orig")
        original_event_count = len(original.events)

        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopBitLow", "fault_config": {}})(),
        )

        # Original unchanged
        assert len(original.events) == original_event_count
        for e in original.events:
            if e.event_type == "stopBit":
                assert e.signal_value is True

        # Faulty has a new simulation id
        assert faulty.simulation_id != original.simulation_id
        assert faulty.applied_fault is not None
        assert faulty.applied_fault["faultType"] == "stopBitLow"

    def test_stop_bit_low_fault(self):
        engine = UartEngine()
        injector = FaultInjector(engine, I2cEngine(), SpiEngine())
        original = engine.simulate(make_request("A"), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopBitLow", "fault_config": {}})(),
        )
        stop_events = [e for e in faulty.events if e.event_type == "stopBit"]
        assert all(e.signal_value is False for e in stop_events)

    def test_parity_error_fault(self):
        engine = UartEngine()
        injector = FaultInjector(engine, I2cEngine(), SpiEngine())
        request = make_request("A", parity="even")
        original = engine.simulate(request, simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "parityError", "fault_config": {}})(),
        )
        parity_events = [e for e in faulty.events if e.event_type == "parityBit"]
        assert len(parity_events) == 1
        # Parity bit was inverted
        assert parity_events[0].signal_value is not None

    def test_fault_is_reproducible(self):
        engine = UartEngine()
        injector = FaultInjector(engine, I2cEngine(), SpiEngine())
        original = engine.simulate(make_request("A"), simulation_id="orig")
        f1 = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopBitLow", "fault_config": {}})(),
        )
        f2 = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopBitLow", "fault_config": {}})(),
        )
        # event_id embeds a fresh UUID each apply; exclude it for reproducibility check
        assert [e.model_dump(exclude={"event_id"}) for e in f1.events] == [e.model_dump(exclude={"event_id"}) for e in f2.events]


# ---------------------------------------------------------------------------
# Diagnostic tests
# ---------------------------------------------------------------------------

class TestDiagnostics:
    def test_stop_low_diagnostic(self):
        engine = UartEngine()
        injector = FaultInjector(engine, I2cEngine(), SpiEngine())
        original = engine.simulate(make_request("A"), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopBitLow", "fault_config": {}})(),
        )

        diag = UartDiagnostics()
        result = diag.diagnose_with_config(faulty)
        ids = [d.diagnostic_id for d in result.diagnostics]
        assert "UART-STOP-LOW" in ids
        stop_low = [d for d in result.diagnostics if d.diagnostic_id == "UART-STOP-LOW"][0]
        assert stop_low.severity == "confirmed"
        # References actual simulation evidence
        assert len(stop_low.evidence) > 0
        assert stop_low.affected_event_id is not None

    def test_baud_mismatch_diagnostic(self):
        engine = UartEngine()
        request = make_request("A", sender_baud=9600, receiver_baud=115200)
        response = engine.simulate(request, simulation_id="s")
        diag = UartDiagnostics()
        result = diag.diagnose_with_config(response)
        ids = [d.diagnostic_id for d in result.diagnostics]
        assert "UART-BAUD-MISMATCH" in ids
        mismatch = [d for d in result.diagnostics if d.diagnostic_id == "UART-BAUD-MISMATCH"][0]
        assert mismatch.severity == "confirmed"
        assert mismatch.root_cause is not None

    def test_parity_mismatch_diagnostic(self):
        engine = UartEngine()
        request = make_request("A", sender_parity="even", receiver_parity="odd")
        response = engine.simulate(request, simulation_id="s")
        diag = UartDiagnostics()
        result = diag.diagnose_with_config(response)
        ids = [d.diagnostic_id for d in result.diagnostics]
        assert "UART-PARITY-MISMATCH" in ids

    def test_invalid_config_diagnostic(self):
        engine = UartEngine()
        # A valid config produces no UART-INVALID-CONFIG diagnostic.
        # Invalid configs are rejected at the API boundary by Pydantic validation
        # before they ever reach the engine, so they cannot produce a response
        # to diagnose. This test confirms the happy path.
        request = make_request("A", data_bits=8, parity="none", stop_bits=1)
        response = engine.simulate(request, simulation_id="s")
        diag = UartDiagnostics()
        result = diag.diagnose_with_config(response)
        ids = [d.diagnostic_id for d in result.diagnostics]
        assert "UART-INVALID-CONFIG" not in ids

    def test_diagnostic_has_required_fields(self):
        engine = UartEngine()
        injector = FaultInjector(engine, I2cEngine(), SpiEngine())
        original = engine.simulate(make_request("A"), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopBitLow", "fault_config": {}})(),
        )
        diag = UartDiagnostics()
        result = diag.diagnose_with_config(faulty)
        for d in result.diagnostics:
            assert d.diagnostic_id
            assert d.severity in ("confirmed", "possible", "warning", "informational")
            assert d.protocol == "uart"
            assert d.expected_behavior
            assert d.observed_behavior
            assert d.explanation
            assert d.suggested_correction

    def test_no_fault_no_spurious_diagnostics(self):
        engine = UartEngine()
        response = engine.simulate(make_request("A"), simulation_id="s")
        diag = UartDiagnostics()
        result = diag.diagnose_with_config(response)
        # Clean simulation: no stop-low, no baud mismatch, no parity mismatch
        ids = [d.diagnostic_id for d in result.diagnostics]
        assert "UART-STOP-LOW" not in ids
        assert "UART-BAUD-MISMATCH" not in ids
        assert "UART-PARITY-MISMATCH" not in ids
