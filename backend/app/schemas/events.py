"""Shared Pydantic models for simulation events, UART frames, faults, and diagnostics.

These models mirror the TypeScript interfaces in frontend/src/types/events.ts.
They define the API contract between backend and frontend.
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field, ConfigDict, AliasGenerator
from pydantic.alias_generators import to_camel


# ---------------------------------------------------------------------------
# Simulation event
# ---------------------------------------------------------------------------

def _base_config() -> ConfigDict:
    """Shared Pydantic config: camelCase aliases for the API contract.

    Python code uses snake_case attributes; JSON serialization uses camelCase
    keys so the frontend contract matches API_CONTRACT.md.
    """
    return ConfigDict(
        str_strip_whitespace=True,
        alias_generator=to_camel,
        populate_by_name=True,
    )


class SimulationEvent(BaseModel):
    """A single meaningful event produced during a protocol simulation.

    Not every field applies to every event; absent fields are null.
    """

    model_config = _base_config()

    event_id: str = Field(..., description="Unique event identifier")
    protocol: str = Field(..., description="Protocol name, e.g. 'uart'")
    event_type: str = Field(..., description="Event type, e.g. 'bit', 'frameStart'")
    timestamp: float = Field(..., description="Simulated time in seconds")
    signal_name: str = Field(..., description="Signal name, e.g. 'TX'")
    signal_value: bool = Field(..., description="Digital high/low state")
    bit_index: Optional[int] = Field(
        None, description="Bit index within the frame, where applicable"
    )
    data_value: Optional[str] = Field(
        None, description="Decoded data value where applicable"
    )
    expected_state: Optional[str] = Field(
        None, description="Expected state for diagnostics"
    )
    actual_state: Optional[str] = Field(
        None, description="Actual observed state for diagnostics"
    )
    error_reference: Optional[str] = Field(
        None, description="Reference to a diagnostic, where applicable"
    )


# ---------------------------------------------------------------------------
# UART configuration
# ---------------------------------------------------------------------------

ParityType = Literal["none", "even", "odd", "mark", "space"]
StopBitsType = Literal[1, 1.5, 2]
DataBitsType = Literal[5, 6, 7, 8]


class UartConfig(BaseModel):
    """UART frame configuration."""

    model_config = _base_config()

    baud_rate: int = Field(
        9600, gt=0, le=4_000_000, description="Baud rate (bits per second)"
    )
    data_bits: DataBitsType = Field(8, description="Number of data bits per frame")
    parity: ParityType = Field("none", description="Parity mode")
    stop_bits: StopBitsType = Field(1, description="Number of stop bits")


class UartSideConfig(BaseModel):
    """Sender or receiver side configuration."""

    model_config = _base_config()

    label: str = Field(..., description="Human-readable label, e.g. 'TX'")
    baud_rate: int = Field(
        9600, gt=0, le=4_000_000, description="Baud rate for this side"
    )
    data_bits: DataBitsType = Field(8, description="Number of data bits")
    parity: ParityType = Field("none", description="Parity mode")
    stop_bits: StopBitsType = Field(1, description="Number of stop bits")


class UartSimulateRequest(BaseModel):
    """Request to simulate a UART transmission."""

    model_config = _base_config()

    protocol: str = Field("uart", description="Protocol name")
    payload: str = Field(..., description="Payload to transmit")
    payload_format: str = Field(
        "text", description="Payload format: text, binary, hex, ascii"
    )
    sender: UartSideConfig
    receiver: UartSideConfig


# ---------------------------------------------------------------------------
# UART frame
# ---------------------------------------------------------------------------

class UartFrame(BaseModel):
    """A decoded UART frame with validation result."""

    model_config = _base_config()

    frame_index: int = Field(..., description="Index of the frame in the stream")
    start_bit: bool = Field(..., description="Start bit value (should be low)")
    data_bits: list[bool] = Field(..., description="Data bits, LSB first")
    parity_bit: Optional[bool] = Field(
        None, description="Parity bit value, if present"
    )
    stop_bits: list[bool] = Field(..., description="Stop bit values (should be high)")
    is_valid: bool = Field(..., description="Whether the frame passed validation")
    validation_errors: list[str] = Field(
        default_factory=list, description="Validation failure messages"
    )


# ---------------------------------------------------------------------------
# Simulation response
# ---------------------------------------------------------------------------

class UartSimulateResponse(BaseModel):
    """Response from the UART simulate endpoint."""

    model_config = _base_config()

    simulation_id: str = Field(..., description="Unique simulation run identifier")
    protocol: str = Field("uart", description="Protocol name")
    config: UartSimulateRequest = Field(..., description="Echo of the request config")
    events: list[SimulationEvent] = Field(
        ..., description="Structured simulation events"
    )
    frames: list[UartFrame] = Field(..., description="Decoded frames")
    decoded: dict = Field(..., description="Decoded payload representations")
    timing: dict = Field(..., description="Timing information")
    applied_fault: Optional[dict] = Field(
        None, description="Fault that was applied, if any"
    )


# ---------------------------------------------------------------------------
# Fault injection
# ---------------------------------------------------------------------------

FaultType = Literal[
    "baudMismatch",
    "parityMismatch",
    "parityError",
    "stopBitLow",
    "dataBitCorrupt",
    "missingStopBit",
    "malformedFrame",
]


class UartFaultRequest(BaseModel):
    """Request to inject a fault into a simulation."""

    model_config = _base_config()

    simulation_id: str = Field(..., description="Source simulation to mutate")
    fault_type: FaultType = Field(..., description="Type of fault to inject")
    fault_config: dict = Field(
        default_factory=dict, description="Fault-specific configuration"
    )


# ---------------------------------------------------------------------------
# Diagnostics
# ---------------------------------------------------------------------------

DiagnosticSeverity = Literal[
    "confirmed", "possible", "warning", "informational"
]


class DiagnosticResult(BaseModel):
    """A rule-based diagnostic result with evidence."""

    model_config = _base_config()

    diagnostic_id: str = Field(..., description="Unique diagnostic rule identifier")
    severity: DiagnosticSeverity = Field(..., description="Severity level")
    protocol: str = Field(..., description="Protocol name")
    affected_event_id: Optional[str] = Field(
        None, description="Reference to the affected simulation event"
    )
    expected_behavior: str = Field(..., description="What should happen")
    observed_behavior: str = Field(..., description="What actually happened")
    evidence: list[str] = Field(
        default_factory=list, description="Event IDs and values supporting this"
    )
    root_cause: Optional[str] = Field(
        None, description="Established root cause, if any"
    )
    explanation: str = Field(..., description="Human-readable explanation")
    suggested_correction: str = Field(..., description="Actionable fix")


class UartDiagnoseRequest(BaseModel):
    """Request to run diagnostics on a simulation."""

    model_config = _base_config()

    simulation_id: str = Field(..., description="Simulation to diagnose")
    events: list[SimulationEvent] = Field(
        ..., description="Simulation events to analyze"
    )


class UartDiagnoseResponse(BaseModel):
    """Response from the UART diagnose endpoint."""

    model_config = _base_config()

    simulation_id: str = Field(..., description="Simulation that was diagnosed")
    diagnostics: list[DiagnosticResult] = Field(
        ..., description="List of diagnostic results"
    )


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    model_config = _base_config()

    status: str = Field("ok", description="Service health status")
    service: str = Field("protocollab", description="Service name")
    version: str = Field("0.1.0", description="Service version")
