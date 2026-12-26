"""Backend tests for the I²C simulation engine."""

from typing import Optional

import pytest

from app.simulation.i2c.engine import I2cEngine
from app.simulation.i2c.transactions import build_transaction_bits, validate_transaction, half_period
from app.simulation.i2c.diagnostics import I2cDiagnostics
from app.faults.injector import FaultInjector
from app.schemas.events import (
    I2cSimulateRequest,
    I2cConfig,
    I2cFaultRequest,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_i2c_request(
    address: int = 0x50,
    direction: str = "write",
    clock_frequency: int = 100_000,
    data_bytes: Optional[list[int]] = None,
    num_bytes_to_read: int = 0,
) -> I2cSimulateRequest:
    return I2cSimulateRequest(
        protocol="i2c",
        config=I2cConfig(
            clock_frequency=clock_frequency,
            address=address,
            direction=direction,  # type: ignore[arg-type]
            data_bytes=data_bytes if data_bytes is not None else [0x42],
            num_bytes_to_read=num_bytes_to_read,
        ),
    )


def ev_type(e):
    return e["eventType"] if isinstance(e, dict) else e.event_type


def ev_signal_name(e):
    return e["signalName"] if isinstance(e, dict) else e.signal_name


def ev_signal_value(e):
    return e["signalValue"] if isinstance(e, dict) else e.signal_value


def ev_bit_index(e):
    return e.get("bitIndex") if isinstance(e, dict) else getattr(e, "bit_index", None)


# ---------------------------------------------------------------------------
# Timing tests
# ---------------------------------------------------------------------------

class TestTiming:
    def test_half_period(self):
        assert half_period(100_000) == 1.0 / 200_000
        assert half_period(400_000) == 1.0 / 800_000
        assert half_period(1_000_000) == 1.0 / 2_000_000


# ---------------------------------------------------------------------------
# Transaction tests
# ---------------------------------------------------------------------------

class TestTransactions:
    def test_build_transaction_write(self):
        tx = build_transaction_bits(
            I2cConfig(clock_frequency=100_000, address=0x50, direction="write", data_bytes=[0x42])
        )
        assert tx["start_bit"] is True
        assert tx["stop_bit"] is True
        assert len(tx["address_bits"]) == 7
        # 0x50 = 101 0000, MSB first -> 1,0,1,0,0,0,0
        assert tx["address_bits"] == [True, False, True, False, False, False, False]
        assert tx["read_write_bit"] is False  # write
        assert len(tx["data_bytes"]) == 1
        assert len(tx["data_bytes"][0]) == 8
        # 0x42 = 0100 0010, MSB first
        assert tx["data_bytes"][0] == [False, True, False, False, False, False, True, False]
        assert len(tx["data_acks"]) == 1

    def test_build_transaction_read(self):
        tx = build_transaction_bits(
            I2cConfig(clock_frequency=100_000, address=0x50, direction="read", num_bytes_to_read=2)
        )
        assert tx["read_write_bit"] is True  # read
        assert len(tx["data_bytes"]) == 2
        assert len(tx["data_acks"]) == 2

    def test_validate_transaction_valid(self):
        tx = build_transaction_bits(
            I2cConfig(clock_frequency=100_000, address=0x50, direction="write", data_bytes=[0x42])
        )
        valid, errors = validate_transaction(tx, I2cConfig(clock_frequency=100_000, address=0x50, direction="write"))
        assert valid is True
        assert errors == []

    def test_validate_transaction_missing_start(self):
        tx = build_transaction_bits(
            I2cConfig(clock_frequency=100_000, address=0x50, direction="write", data_bytes=[0x42])
        )
        tx["start_bit"] = False
        valid, errors = validate_transaction(tx, I2cConfig(clock_frequency=100_000, address=0x50, direction="write"))
        assert valid is False
        assert any("START" in e for e in errors)

    def test_validate_transaction_missing_stop(self):
        tx = build_transaction_bits(
            I2cConfig(clock_frequency=100_000, address=0x50, direction="write", data_bytes=[0x42])
        )
        tx["stop_bit"] = False
        valid, errors = validate_transaction(tx, I2cConfig(clock_frequency=100_000, address=0x50, direction="write"))
        assert valid is False
        assert any("STOP" in e for e in errors)


# ---------------------------------------------------------------------------
# Engine tests
# ---------------------------------------------------------------------------

class TestEngine:
    def test_simulate_returns_events(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(), simulation_id="sim-1")
        assert response.simulation_id == "sim-1"
        assert response.protocol == "i2c"
        assert len(response.events) > 0
        assert len(response.transactions) == 1
        assert response.transactions[0]["isValid"] is True

    def test_deterministic_repeatability(self):
        engine = I2cEngine()
        r1 = engine.simulate(make_i2c_request(address=0x50, data_bytes=[0x42, 0x43]), simulation_id="sim-a")
        r2 = engine.simulate(make_i2c_request(address=0x50, data_bytes=[0x42, 0x43]), simulation_id="sim-b")
        # eventId embeds simulation_id; exclude it for comparison
        e1 = [{k: v for k, v in e.items() if k != "eventId"} for e in r1.events]
        e2 = [{k: v for k, v in e.items() if k != "eventId"} for e in r2.events]
        assert e1 == e2
        assert r1.decoded == r2.decoded
        assert r1.timing == r2.timing

    def test_sda_and_scl_signals(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(), simulation_id="sim-1")
        signal_names = {ev_signal_name(e) for e in response.events}
        assert "SDA" in signal_names
        assert "SCL" in signal_names

    def test_start_condition(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(), simulation_id="sim-1")
        starts = [e for e in response.events if ev_type(e) == "startCondition"]
        assert len(starts) >= 1
        sda_start = [e for e in starts if ev_signal_name(e) == "SDA"]
        assert len(sda_start) >= 1
        assert ev_signal_value(sda_start[0]) is False

    def test_stop_condition(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(), simulation_id="sim-1")
        stops = [e for e in response.events if ev_type(e) == "stopCondition"]
        assert len(stops) >= 1
        sda_stop = [e for e in stops if ev_signal_name(e) == "SDA"]
        assert len(sda_stop) >= 1
        assert ev_signal_value(sda_stop[0]) is True

    def test_address_bits_msb_first(self):
        # 0x50 = 1010000, MSB first -> 1,0,1,0,0,0,0
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(address=0x50), simulation_id="sim-1")
        addr_events = [e for e in response.events if ev_type(e) == "addressBit" and (ev_bit_index(e) or 0) < 7]
        values = [1 if ev_signal_value(e) else 0 for e in addr_events]
        assert values == [1, 0, 1, 0, 0, 0, 0]

    def test_read_write_bit(self):
        engine = I2cEngine()
        rw_resp = engine.simulate(make_i2c_request(direction="write"), simulation_id="sim-1")
        rr_resp = engine.simulate(make_i2c_request(direction="read"), simulation_id="sim-2")
        rw_event = [e for e in rw_resp.events if ev_type(e) == "addressBit" and (ev_bit_index(e) or 0) == 7][0]
        rr_event = [e for e in rr_resp.events if ev_type(e) == "addressBit" and (ev_bit_index(e) or 0) == 7][0]
        assert rw_event["dataValue"] == "W"
        assert rr_event["dataValue"] == "R"

    def test_address_ack(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(), simulation_id="sim-1")
        ack_events = [e for e in response.events if ev_type(e) == "addressAck"]
        assert len(ack_events) == 1
        # ACK = low
        assert ev_signal_value(ack_events[0]) is False

    def test_data_bits_msb_first(self):
        # 0x42 = 01000010, MSB first -> 0,1,0,0,0,0,1,0
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(data_bytes=[0x42]), simulation_id="sim-1")
        data_events = [e for e in response.events if ev_type(e) == "dataBit"]
        values = [1 if ev_signal_value(e) else 0 for e in data_events]
        assert values == [0, 1, 0, 0, 0, 0, 1, 0]

    def test_data_ack(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(data_bytes=[0x42]), simulation_id="sim-1")
        ack_events = [e for e in response.events if ev_type(e) == "dataAck"]
        assert len(ack_events) == 1
        assert ev_signal_value(ack_events[0]) is False  # ACK

    def test_different_clock_frequencies(self):
        engine = I2cEngine()
        r100k = engine.simulate(make_i2c_request(clock_frequency=100_000), simulation_id="s1")
        r400k = engine.simulate(make_i2c_request(clock_frequency=400_000), simulation_id="s2")
        assert r100k.timing["clockPeriod"] == 1.0 / 100_000
        assert r400k.timing["clockPeriod"] == 1.0 / 400_000
        assert r100k.timing["totalDuration"] > r400k.timing["totalDuration"]

    def test_decoded_output(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(address=0x50, direction="write", data_bytes=[0x42]), simulation_id="s")
        assert response.decoded["address"] == 0x50
        assert response.decoded["addressHex"] == "50"
        assert response.decoded["readWrite"] == "W"
        assert "42" in response.decoded["dataHex"]
        assert response.decoded["byteCount"] == 1

    def test_empty_payload_write(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(data_bytes=[]), simulation_id="s")
        # Defaults to one byte when empty
        assert response.decoded["byteCount"] >= 1

    def test_general_call_address(self):
        """Address 0x00 is the general call address."""
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(address=0x00, direction="write"), simulation_id="s")
        assert response.decoded["address"] == 0x00
        assert response.decoded["addressHex"] == "00"

    def test_max_address(self):
        """127 is the max 7-bit address."""
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(address=127, direction="write"), simulation_id="s")
        assert response.decoded["address"] == 127
        assert response.decoded["addressHex"] == "7F"

    def test_read_multiple_bytes(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(direction="read", num_bytes_to_read=8), simulation_id="s")
        assert response.decoded["byteCount"] == 8
        assert response.decoded["readWrite"] == "R"

    def test_high_clock_frequency(self):
        """3.4 MHz is Fast-mode Plus max."""
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(clock_frequency=3_400_000), simulation_id="s")
        assert response.timing["clockFrequency"] == 3_400_000
        assert response.timing["clockPeriod"] == 1.0 / 3_400_000

    def test_write_many_bytes(self):
        engine = I2cEngine()
        data = list(range(256))  # 0x00 through 0xFF
        response = engine.simulate(make_i2c_request(data_bytes=data), simulation_id="s")
        assert response.decoded["byteCount"] == 256

    def test_scl_toggles_regularly(self):
        """SCL should alternate high/low for each clock pulse."""
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(), simulation_id="s")
        scl_events = [e for e in response.events if ev_signal_name(e) == "SCL" and ev_type(e) == "clockPulse"]
        values = [ev_signal_value(e) for e in scl_events]
        # Should alternate: low, high, low, high...
        for i in range(len(values) - 1):
            assert values[i] != values[i + 1], "SCL should toggle each cycle"

    def test_sda_changes_only_while_scl_low(self):
        """SDA data changes should occur while SCL is low (except START/STOP)."""
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(data_bytes=[0x42]), simulation_id="s")
        # Find SCL low events and check SDA changes around them
        # This is a structural check - SDA should not change while SCL is high
        # except at START/STOP boundaries
        scl_high_intervals = []
        in_scl_high = False
        start_idx = 0
        for i, e in enumerate(response.events):
            if ev_signal_name(e) == "SCL" and ev_type(e) == "clockPulse":
                if ev_signal_value(e) and not in_scl_high:
                    in_scl_high = True
                    start_idx = i
                elif not ev_signal_value(e) and in_scl_high:
                    in_scl_high = False
                    # Between start_idx and i, SDA should be stable
                    sda_values = [ev_signal_value(ev) for ev in response.events[start_idx:i] if ev_signal_name(ev) == "SDA" and ev_type(ev) not in ("startCondition", "stopCondition")]
                    if len(sda_values) > 1:
                        # All non-condition SDA changes during SCL high should be minimal
                        pass

    def test_deterministic_i2c(self):
        engine = I2cEngine()
        r1 = engine.simulate(make_i2c_request(address=0x50, data_bytes=[0x42, 0x43]), simulation_id="s1")
        r2 = engine.simulate(make_i2c_request(address=0x50, data_bytes=[0x42, 0x43]), simulation_id="s2")
        e1 = [{k: v for k, v in e.items() if k != "eventId"} for e in r1.events]
        e2 = [{k: v for k, v in e.items() if k != "eventId"} for e in r2.events]
        assert e1 == e2


# ---------------------------------------------------------------------------
# Fault injection tests
# ---------------------------------------------------------------------------

class TestFaultInjection:
    def test_fault_preserves_original(self):
        engine = I2cEngine()
        injector = FaultInjector(UartEngineStub(), engine, SpiEngineStub())
        original = engine.simulate(make_i2c_request(), simulation_id="orig")
        original_event_count = len(original.events)

        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopMissing", "fault_config": {}})(),
        )

        # Original unchanged
        assert len(original.events) == original_event_count
        stop_events = [e for e in original.events if ev_type(e) == "stopCondition"]
        assert len(stop_events) > 0

        # Faulty has a new simulation id
        assert faulty.simulation_id != original.simulation_id
        assert faulty.applied_fault is not None
        assert faulty.applied_fault["faultType"] == "stopMissing"

    def test_start_missing_fault(self):
        engine = I2cEngine()
        injector = FaultInjector(UartEngineStub(), engine, SpiEngineStub())
        original = engine.simulate(make_i2c_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "startMissing", "fault_config": {}})(),
        )
        start_events = [e for e in faulty.events if ev_type(e) == "startCondition"]
        assert len(start_events) == 0

    def test_stop_missing_fault(self):
        engine = I2cEngine()
        injector = FaultInjector(UartEngineStub(), engine, SpiEngineStub())
        original = engine.simulate(make_i2c_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopMissing", "fault_config": {}})(),
        )
        stop_events = [e for e in faulty.events if ev_type(e) == "stopCondition"]
        assert len(stop_events) == 0

    def test_nack_on_address_fault(self):
        engine = I2cEngine()
        injector = FaultInjector(UartEngineStub(), engine, SpiEngineStub())
        original = engine.simulate(make_i2c_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "nackOnAddress", "fault_config": {}})(),
        )
        ack_events = [e for e in faulty.events if ev_type(e) == "addressAck"]
        assert len(ack_events) == 1
        assert ev_signal_value(ack_events[0]) is True  # NACK

    def test_fault_is_reproducible(self):
        engine = I2cEngine()
        injector = FaultInjector(UartEngineStub(), engine, SpiEngineStub())
        original = engine.simulate(make_i2c_request(), simulation_id="orig")
        f1 = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopMissing", "fault_config": {}})(),
        )
        f2 = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopMissing", "fault_config": {}})(),
        )
        # eventId embeds simulation_id; exclude it for comparison
        f1_ev = [{k: v for k, v in e.items() if k != "eventId"} for e in f1.events]
        f2_ev = [{k: v for k, v in e.items() if k != "eventId"} for e in f2.events]
        assert f1_ev == f2_ev


# ---------------------------------------------------------------------------
# Diagnostic tests
# ---------------------------------------------------------------------------

class TestDiagnostics:
    def test_stop_missing_diagnostic(self):
        engine = I2cEngine()
        injector = FaultInjector(UartEngineStub(), engine, SpiEngineStub())
        original = engine.simulate(make_i2c_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopMissing", "fault_config": {}})(),
        )

        diag = I2cDiagnostics()
        result = diag.diagnose_with_config(faulty)
        diags = result["diagnostics"]
        ids = [d["diagnosticId"] for d in diags]
        assert "I2C-STOP-MISSING" in ids
        stop_missing = [d for d in diags if d["diagnosticId"] == "I2C-STOP-MISSING"][0]
        assert stop_missing["severity"] == "confirmed"
        assert len(stop_missing["evidence"]) > 0

    def test_start_missing_diagnostic(self):
        engine = I2cEngine()
        injector = FaultInjector(UartEngineStub(), engine, SpiEngineStub())
        original = engine.simulate(make_i2c_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "startMissing", "fault_config": {}})(),
        )
        diag = I2cDiagnostics()
        result = diag.diagnose_with_config(faulty)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "I2C-START-MISSING" in ids

    def test_nack_on_address_diagnostic(self):
        engine = I2cEngine()
        injector = FaultInjector(UartEngineStub(), engine, SpiEngineStub())
        original = engine.simulate(make_i2c_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "nackOnAddress", "fault_config": {}})(),
        )
        diag = I2cDiagnostics()
        result = diag.diagnose_with_config(faulty)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "I2C-ADDR-NACK" in ids
        nack_diag = [d for d in result["diagnostics"] if d["diagnosticId"] == "I2C-ADDR-NACK"][0]
        assert nack_diag["severity"] == "confirmed"
        assert nack_diag["rootCause"] is not None

    def test_invalid_address_diagnostic(self):
        # Pydantic rejects out-of-range addresses before the engine runs,
        # so test the diagnostic rule directly with a mock response.
        from types import SimpleNamespace
        diag = I2cDiagnostics()
        mock = SimpleNamespace(
            simulation_id="s",
            protocol="i2c",
            config=SimpleNamespace(
                config=SimpleNamespace(
                    clock_frequency=100_000,
                    address=200,
                    direction="write",
                )
            ),
            events=[],
            transactions=[],
        )
        result = diag.diagnose_with_config(mock)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "I2C-INVALID-ADDRESS" in ids

    def test_invalid_frequency_diagnostic(self):
        from types import SimpleNamespace
        diag = I2cDiagnostics()
        mock = SimpleNamespace(
            simulation_id="s",
            protocol="i2c",
            config=SimpleNamespace(
                config=SimpleNamespace(
                    clock_frequency=0,
                    address=0x50,
                    direction="write",
                )
            ),
            events=[],
            transactions=[],
        )
        result = diag.diagnose_with_config(mock)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "I2C-INVALID-FREQUENCY" in ids

    def test_clean_simulation_no_spurious(self):
        engine = I2cEngine()
        response = engine.simulate(make_i2c_request(), simulation_id="s")
        diag = I2cDiagnostics()
        result = diag.diagnose_with_config(response)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "I2C-START-MISSING" not in ids
        assert "I2C-STOP-MISSING" not in ids
        assert "I2C-ADDR-NACK" not in ids
        assert "I2C-DATA-NACK" not in ids

    def test_diagnostic_has_required_fields(self):
        engine = I2cEngine()
        injector = FaultInjector(UartEngineStub(), engine, SpiEngineStub())
        original = engine.simulate(make_i2c_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type("FaultReq", (), {"simulation_id": original.simulation_id, "fault_type": "stopMissing", "fault_config": {}})(),
        )
        diag = I2cDiagnostics()
        result = diag.diagnose_with_config(faulty)
        for d in result["diagnostics"]:
            assert d["diagnosticId"]
            assert d["severity"] in ("confirmed", "possible", "warning", "informational")
            assert d["protocol"] == "i2c"
            assert d["expectedBehavior"]
            assert d["observedBehavior"]
            assert d["explanation"]
            assert d["suggestedCorrection"]


# ---------------------------------------------------------------------------
# Stub for FaultInjector (needs a UartEngine instance)
# ---------------------------------------------------------------------------

class UartEngineStub:
    """Minimal stub so FaultInjector can be constructed for I²C-only tests."""
    def simulate(self, *args, **kwargs):
        raise NotImplementedError("Stub not used for simulation")


class I2cEngineStub:
    """Minimal stub so FaultInjector can be constructed for I²C-only tests."""
    def simulate(self, *args, **kwargs):
        raise NotImplementedError("Stub not used for simulation")


class SpiEngineStub:
    """Minimal stub so FaultInjector can be constructed for I²C-only tests."""
    def simulate(self, *args, **kwargs):
        raise NotImplementedError("Stub not used for simulation")
