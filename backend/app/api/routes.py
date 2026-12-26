"""HTTP route handlers (thin layer over the simulation engine)."""

import uuid
from typing import Union
from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.events import (
    HealthResponse,
    UartSimulateRequest,
    UartSimulateResponse,
    UartFaultRequest,
    UartDiagnoseRequest,
    UartDiagnoseResponse,
    I2cSimulateRequest,
    I2cSimulateResponse,
    I2cFaultRequest,
    SpiSimulateRequest,
    SpiSimulateResponse,
    SpiFaultRequest,
    DiagnosticResult,
)
from app.simulation.uart.engine import UartEngine
from app.simulation.i2c.engine import I2cEngine
from app.simulation.spi.engine import SpiEngine
from app.faults.injector import FaultInjector
from app.simulation.uart.diagnostics import UartDiagnostics
from app.simulation.i2c.diagnostics import I2cDiagnostics
from app.simulation.spi.diagnostics import SpiDiagnostics

router = APIRouter()

# In-memory simulation store (stateless per run; no persistent storage required yet)
# Keyed by simulation id; values are UartSimulateResponse, I2cSimulateResponse,
# or SpiSimulateResponse.
_simulations: dict[
    str, Union[UartSimulateResponse, I2cSimulateResponse, SpiSimulateResponse]
] = {}

uart_engine = UartEngine()
i2c_engine = I2cEngine()
spi_engine = SpiEngine()
fault_injector = FaultInjector(uart_engine, i2c_engine, spi_engine)
uart_diagnostics = UartDiagnostics()
i2c_diagnostics = I2cDiagnostics()
spi_diagnostics = SpiDiagnostics()


@router.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    """Health endpoint."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
    )


# ---------------------------------------------------------------------------
# UART
# ---------------------------------------------------------------------------

@router.post("/uart/simulate", response_model=UartSimulateResponse, tags=["uart"])
def simulate_uart(request: UartSimulateRequest) -> UartSimulateResponse:
    """Simulate a UART transmission and return structured events."""
    simulation_id = str(uuid.uuid4())
    response = uart_engine.simulate(request, simulation_id=simulation_id)
    _simulations[simulation_id] = response
    return response


@router.post("/uart/fault", response_model=UartSimulateResponse, tags=["uart"])
def inject_fault_uart(request: UartFaultRequest) -> UartSimulateResponse:
    """Inject a fault into a previously simulated UART transmission."""
    if request.simulation_id not in _simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    original = _simulations[request.simulation_id]
    if original.protocol != "uart":
        raise HTTPException(status_code=400, detail="Simulation is not a UART simulation")
    faulty = fault_injector.apply(original, request)
    new_id = str(uuid.uuid4())
    faulty.simulation_id = new_id
    _simulations[new_id] = faulty
    return faulty


@router.post("/uart/diagnose", response_model=UartDiagnoseResponse, tags=["uart"])
def diagnose_uart(request: UartDiagnoseRequest) -> UartDiagnoseResponse:
    """Run rule-based diagnostics on a UART simulation's events."""
    stored = _simulations.get(request.simulation_id)
    if stored is not None and stored.protocol == "uart":
        return uart_diagnostics.diagnose_with_config(stored)  # type: ignore[arg-type]
    return uart_diagnostics.diagnose(request)


# ---------------------------------------------------------------------------
# I²C
# ---------------------------------------------------------------------------

@router.post("/i2c/simulate", response_model=I2cSimulateResponse, tags=["i2c"])
def simulate_i2c(request: I2cSimulateRequest) -> I2cSimulateResponse:
    """Simulate an I²C transaction and return structured events."""
    simulation_id = str(uuid.uuid4())
    response = i2c_engine.simulate(request, simulation_id=simulation_id)
    _simulations[simulation_id] = response
    return response


@router.post("/i2c/fault", response_model=I2cSimulateResponse, tags=["i2c"])
def inject_fault_i2c(request: I2cFaultRequest) -> I2cSimulateResponse:
    """Inject a fault into a previously simulated I²C transaction."""
    if request.simulation_id not in _simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    original = _simulations[request.simulation_id]
    if original.protocol != "i2c":
        raise HTTPException(status_code=400, detail="Simulation is not an I²C simulation")
    faulty = fault_injector.apply(original, request)
    new_id = str(uuid.uuid4())
    faulty.simulation_id = new_id
    _simulations[new_id] = faulty
    return faulty


@router.post("/i2c/diagnose", response_model=dict, tags=["i2c"])
def diagnose_i2c(request: UartDiagnoseRequest) -> dict:
    """Run rule-based diagnostics on an I²C simulation's events."""
    stored = _simulations.get(request.simulation_id)
    if stored is not None and stored.protocol == "i2c":
        return i2c_diagnostics.diagnose_with_config(stored)  # type: ignore[arg-type]
    return i2c_diagnostics.diagnose_with_config(  # type: ignore[arg-type]
        _empty_i2c_response(request.simulation_id, request.events)
    )


# ---------------------------------------------------------------------------
# SPI
# ---------------------------------------------------------------------------

@router.post("/spi/simulate", response_model=SpiSimulateResponse, tags=["spi"])
def simulate_spi(request: SpiSimulateRequest) -> SpiSimulateResponse:
    """Simulate an SPI transaction and return structured events."""
    simulation_id = str(uuid.uuid4())
    response = spi_engine.simulate(request, simulation_id=simulation_id)
    _simulations[simulation_id] = response
    return response


@router.post("/spi/fault", response_model=SpiSimulateResponse, tags=["spi"])
def inject_fault_spi(request: SpiFaultRequest) -> SpiSimulateResponse:
    """Inject a fault into a previously simulated SPI transaction."""
    if request.simulation_id not in _simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    original = _simulations[request.simulation_id]
    if original.protocol != "spi":
        raise HTTPException(status_code=400, detail="Simulation is not an SPI simulation")
    faulty = fault_injector.apply(original, request)
    new_id = str(uuid.uuid4())
    faulty.simulation_id = new_id
    _simulations[new_id] = faulty
    return faulty


@router.post("/spi/diagnose", response_model=dict, tags=["spi"])
def diagnose_spi(request: UartDiagnoseRequest) -> dict:
    """Run rule-based diagnostics on an SPI simulation's events."""
    stored = _simulations.get(request.simulation_id)
    if stored is not None and stored.protocol == "spi":
        return spi_diagnostics.diagnose_with_config(stored)  # type: ignore[arg-type]
    return spi_diagnostics.diagnose_with_config(  # type: ignore[arg-type]
        _empty_spi_response(request.simulation_id, request.events)
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _empty_i2c_response(simulation_id: str, events):
    """Construct a minimal response for event-level I²C diagnosis."""
    return type(
        "TmpResponse",
        (),
        {
            "simulation_id": simulation_id,
            "protocol": "i2c",
            "config": type(
                "TmpConfig",
                (),
                {
                    "config": type(
                        "TmpI2cConfig",
                        (),
                        {
                            "clock_frequency": 100000,
                            "address": 0,
                            "direction": "write",
                        },
                    )()
                },
            )(),
            "events": events,
            "transactions": [],
        },
    )()


def _empty_spi_response(simulation_id: str, events):
    """Construct a minimal response for event-level SPI diagnosis."""
    return type(
        "TmpResponse",
        (),
        {
            "simulation_id": simulation_id,
            "protocol": "spi",
            "config": type(
                "TmpConfig",
                (),
                {
                    "config": type(
                        "TmpSpiConfig",
                        (),
                        {
                            "clock_frequency": 1000000,
                            "cpol": False,
                            "cpha": False,
                            "bit_order": "msb",
                            "chip_select": True,
                            "data_bytes": [0x00],
                            "num_bytes_to_read": 1,
                        },
                    )()
                },
            )(),
            "events": events,
            "transactions": [],
        },
    )()
