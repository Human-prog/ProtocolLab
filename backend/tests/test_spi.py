"""Backend tests for the SPI simulation engine."""

from typing import Optional

import pytest

from app.simulation.spi.engine import SpiEngine
from app.simulation.spi.transactions import build_transaction_bits, validate_transaction, half_period
from app.simulation.spi.diagnostics import SpiDiagnostics
from app.faults.injector import FaultInjector
from app.schemas.events import (
    SpiSimulateRequest,
    SpiConfig,
    SpiFaultRequest,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_spi_request(
    clock_frequency: int = 1_000_000,
    cpol: bool = False,
    cpha: bool = False,
    bit_order: str = "msb",
    chip_select: bool = True,
    data_bytes: Optional[list[int]] = None,
    num_bytes_to_read: int = 1,
) -> SpiSimulateRequest:
    return SpiSimulateRequest(
        protocol="spi",
        config=SpiConfig(
            clock_frequency=clock_frequency,
            cpol=cpol,
            cpha=cpha,
            bit_order=bit_order,  # type: ignore[arg-type]
            chip_select=chip_select,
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
        assert half_period(1_000_000) == 1.0 / 2_000_000
        assert half_period(10_000_000) == 1.0 / 20_000_000


# ---------------------------------------------------------------------------
# Transaction tests
# ---------------------------------------------------------------------------

class TestTransactions:
    def test_build_transaction_msb(self):
        tx = build_transaction_bits(
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=False,
                cpha=False,
                bit_order="msb",
                chip_select=True,
                data_bytes=[0x42],
            )
        )
        assert tx["chip_select_active"] is True
        assert tx["clock_polarity"] is False
        assert tx["clock_phase"] is False
        assert tx["bit_order"] == "msb"
        assert len(tx["mosi_bytes"]) == 1
        assert len(tx["mosi_bytes"][0]) == 8
        # 0x42 = 0100 0010, MSB first
        assert tx["mosi_bytes"][0] == [
            False, True, False, False, False, False, True, False,
        ]
        assert len(tx["miso_bytes"]) == 1

    def test_build_transaction_lsb(self):
        tx = build_transaction_bits(
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=False,
                cpha=False,
                bit_order="lsb",
                chip_select=True,
                data_bytes=[0x42],
            )
        )
        # 0x42 = 0100 0010, LSB first -> 0,1,0,0,0,0,1,0
        assert tx["mosi_bytes"][0] == [
            False, True, False, False, False, False, True, False,
        ]

    def test_build_transaction_cpol1(self):
        tx = build_transaction_bits(
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=True,
                cpha=False,
                bit_order="msb",
                chip_select=True,
                data_bytes=[0x42],
            )
        )
        assert tx["clock_polarity"] is True

    def test_build_transaction_cpha1(self):
        tx = build_transaction_bits(
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=False,
                cpha=True,
                bit_order="msb",
                chip_select=True,
                data_bytes=[0x42],
            )
        )
        assert tx["clock_phase"] is True

    def test_validate_transaction_valid(self):
        tx = build_transaction_bits(
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=False,
                cpha=False,
                bit_order="msb",
                chip_select=True,
                data_bytes=[0x42],
            )
        )
        valid, errors = validate_transaction(
            tx,
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=False,
                cpha=False,
                bit_order="msb",
                chip_select=True,
                data_bytes=[0x42],
            ),
        )
        assert valid is True
        assert errors == []

    def test_validate_transaction_cs_not_asserted(self):
        tx = build_transaction_bits(
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=False,
                cpha=False,
                bit_order="msb",
                chip_select=True,
                data_bytes=[0x42],
            )
        )
        tx["chip_select_active"] = False
        valid, errors = validate_transaction(
            tx,
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=False,
                cpha=False,
                bit_order="msb",
                chip_select=True,
                data_bytes=[0x42],
            ),
        )
        assert valid is False
        assert any("Chip select" in e for e in errors)

    def test_validate_transaction_no_mosi(self):
        # Empty data_bytes defaults to one byte (0x00), so validation passes
        tx = build_transaction_bits(
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=False,
                cpha=False,
                bit_order="msb",
                chip_select=True,
                data_bytes=[],
            )
        )
        valid, errors = validate_transaction(
            tx,
            SpiConfig(
                clock_frequency=1_000_000,
                cpol=False,
                cpha=False,
                bit_order="msb",
                chip_select=True,
                data_bytes=[],
            ),
        )
        assert valid is True
        assert errors == []


# ---------------------------------------------------------------------------
# Engine tests
# ---------------------------------------------------------------------------

class TestEngine:
    def test_simulate_returns_events(self):
        engine = SpiEngine()
        response = engine.simulate(make_spi_request(), simulation_id="sim-1")
        assert response.simulation_id == "sim-1"
        assert response.protocol == "spi"
        assert len(response.events) > 0
        assert len(response.transactions) == 1
        assert response.transactions[0]["isValid"] is True

    def test_deterministic_repeatability(self):
        engine = SpiEngine()
        r1 = engine.simulate(
            make_spi_request(data_bytes=[0x42, 0x43]), simulation_id="sim-a"
        )
        r2 = engine.simulate(
            make_spi_request(data_bytes=[0x42, 0x43]), simulation_id="sim-b"
        )
        e1 = [{k: v for k, v in e.items() if k != "eventId"} for e in r1.events]
        e2 = [{k: v for k, v in e.items() if k != "eventId"} for e in r2.events]
        assert e1 == e2
        assert r1.decoded == r2.decoded
        assert r1.timing == r2.timing

    def test_mosi_miso_sclk_cs_signals(self):
        engine = SpiEngine()
        response = engine.simulate(make_spi_request(), simulation_id="sim-1")
        signal_names = {ev_signal_name(e) for e in response.events}
        assert "MOSI" in signal_names
        assert "MISO" in signal_names
        assert "SCLK" in signal_names
        assert "CS" in signal_names

    def test_chip_select_asserted_low(self):
        engine = SpiEngine()
        response = engine.simulate(make_spi_request(), simulation_id="sim-1")
        cs_events = [e for e in response.events if ev_signal_name(e) == "CS" and ev_type(e) == "chipSelect"]
        assert len(cs_events) >= 1
        # CS active = low
        cs_low = [e for e in cs_events if ev_signal_value(e) is False]
        assert len(cs_low) >= 1

    def test_mosi_bits_msb_first(self):
        # 0x42 = 01000010, MSB first -> 0,1,0,0,0,0,1,0
        engine = SpiEngine()
        response = engine.simulate(
            make_spi_request(data_bytes=[0x42]), simulation_id="sim-1"
        )
        mosi_events = [e for e in response.events if ev_signal_name(e) == "MOSI" and ev_type(e) == "dataBit"]
        values = [1 if ev_signal_value(e) else 0 for e in mosi_events]
        assert values == [0, 1, 0, 0, 0, 0, 1, 0]

    def test_mosi_bits_lsb_first(self):
        # 0x42 = 01000010, LSB first -> 0,1,0,0,0,0,1,0 (same for this value coincidentally)
        # Use 0x01: MSB first = 00000001, LSB first = 10000000
        engine = SpiEngine()
        msb_resp = engine.simulate(
            make_spi_request(data_bytes=[0x01], bit_order="msb"), simulation_id="s1"
        )
        lsb_resp = engine.simulate(
            make_spi_request(data_bytes=[0x01], bit_order="lsb"), simulation_id="s2"
        )
        msb_values = [
            1 if ev_signal_value(e) else 0
            for e in msb_resp.events
            if ev_signal_name(e) == "MOSI" and ev_type(e) == "dataBit"
        ]
        lsb_values = [
            1 if ev_signal_value(e) else 0
            for e in lsb_resp.events
            if ev_signal_name(e) == "MOSI" and ev_type(e) == "dataBit"
        ]
        assert msb_values == [0, 0, 0, 0, 0, 0, 0, 1]
        assert lsb_values == [1, 0, 0, 0, 0, 0, 0, 0]

    def test_different_clock_frequencies(self):
        engine = SpiEngine()
        r1m = engine.simulate(
            make_spi_request(clock_frequency=1_000_000), simulation_id="s1"
        )
        r10m = engine.simulate(
            make_spi_request(clock_frequency=10_000_000), simulation_id="s2"
        )
        assert r1m.timing["clockPeriod"] == 1.0 / 1_000_000
        assert r10m.timing["clockPeriod"] == 1.0 / 10_000_000
        assert r1m.timing["totalDuration"] > r10m.timing["totalDuration"]

    def test_all_spi_modes(self):
        engine = SpiEngine()
        for cpol in [False, True]:
            for cpha in [False, True]:
                response = engine.simulate(
                    make_spi_request(cpol=cpol, cpha=cpha), simulation_id="s"
                )
                assert response.transactions[0]["isValid"] is True
                assert response.decoded["cpol"] == cpol
                assert response.decoded["cpha"] == cpha
                expected_mode = (1 if cpol else 0) * 2 + (1 if cpha else 0)
                assert response.decoded["mode"] == expected_mode

    def test_decoded_output(self):
        engine = SpiEngine()
        response = engine.simulate(
            make_spi_request(data_bytes=[0x42]), simulation_id="s"
        )
        assert response.decoded["mosiHex"] == "42"
        assert response.decoded["mosiAscii"] == "B"
        assert response.decoded["byteCount"] == 1
        assert response.decoded["bitOrder"] == "msb"

    def test_read_and_write(self):
        engine = SpiEngine()
        response = engine.simulate(
            make_spi_request(data_bytes=[0x42], num_bytes_to_read=2), simulation_id="s"
        )
        assert response.decoded["byteCount"] == 1
        assert len(response.transactions[0]["misoBytes"]) == 2

    def test_multiple_bytes(self):
        engine = SpiEngine()
        data = [0x00, 0xFF, 0xA5, 0x5A]
        response = engine.simulate(
            make_spi_request(data_bytes=data), simulation_id="s"
        )
        assert response.decoded["byteCount"] == 4
        assert "00 FF A5 5A" == response.decoded["mosiHex"]

    def test_empty_data_bytes(self):
        engine = SpiEngine()
        response = engine.simulate(
            make_spi_request(data_bytes=[]), simulation_id="s"
        )
        # Defaults to one byte when empty
        assert response.decoded["byteCount"] >= 1


# ---------------------------------------------------------------------------
# Fault injection tests
# ---------------------------------------------------------------------------

class TestFaultInjection:
    def test_fault_preserves_original(self):
        engine = SpiEngine()
        injector = FaultInjector(UartEngineStub(), I2cEngineStub(), engine)
        original = engine.simulate(make_spi_request(), simulation_id="orig")
        original_event_count = len(original.events)

        faulty = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {
                    "simulation_id": original.simulation_id,
                    "fault_type": "mosiStuckLow",
                    "fault_config": {},
                },
            )(),
        )

        # Original unchanged
        assert len(original.events) == original_event_count
        mosi_events = [e for e in original.events if ev_signal_name(e) == "MOSI" and ev_type(e) == "dataBit"]
        assert any(ev_signal_value(e) for e in mosi_events)

        # Faulty has a new simulation id
        assert faulty.simulation_id != original.simulation_id
        assert faulty.applied_fault is not None
        assert faulty.applied_fault["faultType"] == "mosiStuckLow"

    def test_cpol_mismatch_fault(self):
        engine = SpiEngine()
        injector = FaultInjector(UartEngineStub(), I2cEngineStub(), engine)
        original = engine.simulate(make_spi_request(cpol=False), simulation_id="orig")
        faulty = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {"simulation_id": original.simulation_id, "fault_type": "cpolMismatch", "fault_config": {}},
            )(),
        )
        assert faulty.decoded["cpol"] is True

    def test_cpha_mismatch_fault(self):
        engine = SpiEngine()
        injector = FaultInjector(UartEngineStub(), I2cEngineStub(), engine)
        original = engine.simulate(make_spi_request(cpha=False), simulation_id="orig")
        faulty = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {"simulation_id": original.simulation_id, "fault_type": "cphaMismatch", "fault_config": {}},
            )(),
        )
        assert faulty.decoded["cpha"] is True

    def test_mosi_stuck_low_fault(self):
        engine = SpiEngine()
        injector = FaultInjector(UartEngineStub(), I2cEngineStub(), engine)
        original = engine.simulate(make_spi_request(data_bytes=[0xFF]), simulation_id="orig")
        faulty = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {"simulation_id": original.simulation_id, "fault_type": "mosiStuckLow", "fault_config": {}},
            )(),
        )
        mosi_events = [
            e for e in faulty.events
            if ev_signal_name(e) == "MOSI" and ev_type(e) == "dataBit"
        ]
        assert all(ev_signal_value(e) is False for e in mosi_events)

    def test_sclk_stuck_low_fault(self):
        engine = SpiEngine()
        injector = FaultInjector(UartEngineStub(), I2cEngineStub(), engine)
        original = engine.simulate(make_spi_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {"simulation_id": original.simulation_id, "fault_type": "sclkStuckLow", "fault_config": {}},
            )(),
        )
        sclk_events = [
            e for e in faulty.events
            if ev_signal_name(e) == "SCLK" and ev_type(e) == "clockTransition"
        ]
        assert all(ev_signal_value(e) is False for e in sclk_events)

    def test_fault_is_reproducible(self):
        engine = SpiEngine()
        injector = FaultInjector(UartEngineStub(), I2cEngineStub(), engine)
        original = engine.simulate(make_spi_request(), simulation_id="orig")
        f1 = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {
                    "simulation_id": original.simulation_id,
                    "fault_type": "mosiStuckLow",
                    "fault_config": {},
                },
            )(),
        )
        f2 = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {
                    "simulation_id": original.simulation_id,
                    "fault_type": "mosiStuckLow",
                    "fault_config": {},
                },
            )(),
        )
        f1_ev = [{k: v for k, v in e.items() if k != "eventId"} for e in f1.events]
        f2_ev = [{k: v for k, v in e.items() if k != "eventId"} for e in f2.events]
        assert f1_ev == f2_ev


# ---------------------------------------------------------------------------
# Diagnostic tests
# ---------------------------------------------------------------------------

class TestDiagnostics:
    def test_cpol_mismatch_diagnostic(self):
        engine = SpiEngine()
        response = engine.simulate(make_spi_request(cpol=True), simulation_id="s")
        diag = SpiDiagnostics()
        result = diag.diagnose_with_config(response)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "SPI-CPOL-MISMATCH" in ids
        d = [d for d in result["diagnostics"] if d["diagnosticId"] == "SPI-CPOL-MISMATCH"][0]
        assert d["severity"] == "confirmed"
        assert d["rootCause"] is not None

    def test_cpha_mismatch_diagnostic(self):
        engine = SpiEngine()
        response = engine.simulate(make_spi_request(cpha=True), simulation_id="s")
        diag = SpiDiagnostics()
        result = diag.diagnose_with_config(response)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "SPI-CPHA-MISMATCH" in ids

    def test_bit_order_mismatch_diagnostic(self):
        engine = SpiEngine()
        response = engine.simulate(
            make_spi_request(bit_order="lsb"), simulation_id="s"
        )
        diag = SpiDiagnostics()
        result = diag.diagnose_with_config(response)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "SPI-BIT-ORDER-MISMATCH" in ids

    def test_mosi_stuck_low_diagnostic(self):
        engine = SpiEngine()
        injector = FaultInjector(UartEngineStub(), I2cEngineStub(), engine)
        original = engine.simulate(make_spi_request(data_bytes=[0x00]), simulation_id="orig")
        faulty = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {
                    "simulation_id": original.simulation_id,
                    "fault_type": "mosiStuckLow",
                    "fault_config": {},
                },
            )(),
        )
        diag = SpiDiagnostics()
        result = diag.diagnose_with_config(faulty)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "SPI-MOSI-STUCK-LOW" in ids

    def test_sclk_stuck_low_diagnostic(self):
        engine = SpiEngine()
        injector = FaultInjector(UartEngineStub(), I2cEngineStub(), engine)
        original = engine.simulate(make_spi_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {
                    "simulation_id": original.simulation_id,
                    "fault_type": "sclkStuckLow",
                    "fault_config": {},
                },
            )(),
        )
        diag = SpiDiagnostics()
        result = diag.diagnose_with_config(faulty)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "SPI-SCLK-STUCK-LOW" in ids

    def test_clean_simulation_no_cpol_spurious(self):
        """CPOL=0 should not produce CPOL-MISMATCH diagnostic."""
        engine = SpiEngine()
        response = engine.simulate(make_spi_request(cpol=False), simulation_id="s")
        diag = SpiDiagnostics()
        result = diag.diagnose_with_config(response)
        ids = [d["diagnosticId"] for d in result["diagnostics"]]
        assert "SPI-CPOL-MISMATCH" not in ids

    def test_diagnostic_has_required_fields(self):
        engine = SpiEngine()
        injector = FaultInjector(UartEngineStub(), I2cEngineStub(), engine)
        original = engine.simulate(make_spi_request(), simulation_id="orig")
        faulty = injector.apply(
            original,
            type(
                "FaultReq",
                (),
                {
                    "simulation_id": original.simulation_id,
                    "fault_type": "mosiStuckLow",
                    "fault_config": {},
                },
            )(),
        )
        diag = SpiDiagnostics()
        result = diag.diagnose_with_config(faulty)
        for d in result["diagnostics"]:
            assert d["diagnosticId"]
            assert d["severity"] in ("confirmed", "possible", "warning", "informational")
            assert d["protocol"] == "spi"
            assert d["expectedBehavior"]
            assert d["observedBehavior"]
            assert d["explanation"]
            assert d["suggestedCorrection"]


# ---------------------------------------------------------------------------
# Stubs for FaultInjector (needs engine instances)
# ---------------------------------------------------------------------------

class UartEngineStub:
    """Minimal stub so FaultInjector can be constructed for SPI-only tests."""
    def simulate(self, *args, **kwargs):
        raise NotImplementedError("Stub not used for simulation")


class I2cEngineStub:
    """Minimal stub so FaultInjector can be constructed for SPI-only tests."""
    def simulate(self, *args, **kwargs):
        raise NotImplementedError("Stub not used for simulation")
