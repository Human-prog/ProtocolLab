"""HTTP route handlers (thin layer over the simulation engine)."""

import uuid
from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.events import (
    HealthResponse,
    UartSimulateRequest,
    UartSimulateResponse,
    UartFaultRequest,
    UartDiagnoseRequest,
    UartDiagnoseResponse,
)
from app.simulation.uart.engine import UartEngine
from app.faults.injector import FaultInjector
from app.simulation.uart.diagnostics import UartDiagnostics

router = APIRouter()

# In-memory simulation store (stateless per run; no persistent storage required yet)
_simulations: dict[str, UartSimulateResponse] = {}

uart_engine = UartEngine()
fault_injector = FaultInjector(uart_engine)
diagnostics = UartDiagnostics()


@router.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    """Health endpoint."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
    )


@router.post("/uart/simulate", response_model=UartSimulateResponse, tags=["uart"])
def simulate_uart(request: UartSimulateRequest) -> UartSimulateResponse:
    """Simulate a UART transmission and return structured events."""
    simulation_id = str(uuid.uuid4())
    response = uart_engine.simulate(request, simulation_id=simulation_id)
    _simulations[simulation_id] = response
    return response


@router.post("/uart/fault", response_model=UartSimulateResponse, tags=["uart"])
def inject_fault(request: UartFaultRequest) -> UartSimulateResponse:
    """Inject a fault into a previously simulated transmission."""
    if request.simulation_id not in _simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    original = _simulations[request.simulation_id]
    faulty = fault_injector.apply(original, request)
    # Store under a new id so the original experiment is preserved
    new_id = str(uuid.uuid4())
    faulty.simulation_id = new_id
    _simulations[new_id] = faulty
    return faulty


@router.post("/uart/diagnose", response_model=UartDiagnoseResponse, tags=["uart"])
def diagnose_uart(request: UartDiagnoseRequest) -> UartDiagnoseResponse:
    """Run rule-based diagnostics on a simulation's events."""
    return diagnostics.diagnose(request)
