"""Rule-based UART diagnostic engine.

Every diagnostic references actual simulation evidence (events, frames, config).
No LLM-generated diagnoses.
"""

from typing import Optional

from app.schemas.events import (
    UartDiagnoseRequest,
    UartDiagnoseResponse,
    DiagnosticResult,
    DiagnosticSeverity,
    SimulationEvent,
    UartSimulateResponse,
)


class UartDiagnostics:
    """Deterministic, evidence-backed diagnostic rules for UART."""

    def diagnose(self, request: UartDiagnoseRequest, parity: str = "even", data_count: int = 8) -> UartDiagnoseResponse:
        diagnostics: list[DiagnosticResult] = []
        events = request.events or []

        # Index events by type for easy lookup
        start_bits = [e for e in events if e.event_type == "startBit"]
        stop_bits = [e for e in events if e.event_type == "stopBit"]
        parity_bits = [e for e in events if e.event_type == "parityBit"]
        data_bits = [e for e in events if e.event_type == "dataBit"]

        # Rule: UART-BAUD-MISMATCH (confirmed)
        # Needs sender/receiver baud — not available from events alone,
        # so we check timing consistency as a proxy when baud info is absent.
        # This rule is primarily evaluated by the API layer with config context.
        # Here we handle event-visible rules.

        # Rule: UART-STOP-LOW (confirmed)
        for sb in stop_bits:
            if sb.signal_value is False:
                diagnostics.append(
                    DiagnosticResult(
                        diagnostic_id="UART-STOP-LOW",
                        severity="confirmed",
                        protocol="uart",
                        affected_event_id=sb.event_id,
                        expected_behavior="Stop bit must be high",
                        observed_behavior="Stop bit is low",
                        evidence=[f"Event {sb.event_id}: stopBit signalValue=false at t={sb.timestamp}"],
                        root_cause="Line disturbance or faulty transmitter",
                        explanation="A stop bit was transmitted low, violating the UART idle-high stop-bit convention.",
                        suggested_correction="Check the transmitter and line integrity; re-simulate with a clean configuration.",
                    )
                )

        # Rule: UART-PARITY-ERROR (possible)
        # Compare parity bit against computed parity from preceding data bits.
        # This is a simplified check: we flag parity bits that don't match an
        # even-parity computation over the immediately preceding data bits.
        for pb in parity_bits:
            # Gather the data bits belonging to this frame (simplified: last 8 data bits before this parity)
            preceding = [e for e in data_bits if e.timestamp < pb.timestamp][-data_count:]
            if preceding:
                ones = sum(1 for e in preceding if e.signal_value is True)
                expected_even = {"even": ones % 2 == 1, "odd": ones % 2 == 0, "mark": True, "space": False}.get(parity, False)
                observed = pb.signal_value is True
                if observed != expected_even:
                    diagnostics.append(
                        DiagnosticResult(
                            diagnostic_id="UART-PARITY-ERROR",
                            severity="possible",
                            protocol="uart",
                            affected_event_id=pb.event_id,
                            expected_behavior="Parity bit matches computed parity over data bits",
                            observed_behavior="Parity bit does not match computed parity",
                            evidence=[
                                f"Event {pb.event_id}: parityBit signalValue={observed}",
                                f"Preceding data bits contain {ones} ones (expected parity bit={expected_even})",
                            ],
                            root_cause="Noise or bit corruption during transmission",
                            explanation="The received parity bit disagrees with the parity computed from the preceding data bits, suggesting a bit error.",
                            suggested_correction="Retransmit the frame; check signal integrity and noise margins.",
                        )
                    )

        # Rule: UART-MALFORMED (confirmed) — no start bit before data
        # Detect frames where data bits appear without a preceding start bit
        last_start_index = -1
        event_order = {e.event_id: i for i, e in enumerate(events)}
        for i, e in enumerate(events):
            if e.event_type == "startBit":
                last_start_index = i
            elif e.event_type == "dataBit":
                if last_start_index == -1 or last_start_index > i:
                    diagnostics.append(
                        DiagnosticResult(
                            diagnostic_id="UART-MALFORMED",
                            severity="confirmed",
                            protocol="uart",
                            affected_event_id=e.event_id,
                            expected_behavior="Each data bit must be preceded by a start bit within the same frame",
                            observed_behavior="Data bit appears without a valid preceding start bit",
                            evidence=[f"Event {e.event_id}: dataBit without preceding startBit"],
                            root_cause="Transmitter framing error",
                            explanation="The frame structure is malformed: data bits appear without the expected start bit.",
                            suggested_correction="Verify the transmitter's framing logic; ensure a start bit precedes every data byte.",
                        )
                    )

        return UartDiagnoseResponse(
            simulation_id=request.simulation_id,
            diagnostics=diagnostics,
        )

    def diagnose_with_config(
        self,
        response: UartSimulateResponse,
    ) -> UartDiagnoseResponse:
        """Run diagnostics with full config context (baud mismatch, parity mismatch, invalid config)."""
        diagnostics: list[DiagnosticResult] = []
        sender = response.config.sender
        receiver = response.config.receiver

        # Rule: UART-BAUD-MISMATCH (confirmed)
        if sender.baud_rate != receiver.baud_rate:
            diagnostics.append(
                DiagnosticResult(
                    diagnostic_id="UART-BAUD-MISMATCH",
                    severity="confirmed",
                    protocol="uart",
                    expected_behavior="Sender and receiver use the same baud rate",
                    observed_behavior=(
                        f"Sender baud={sender.baud_rate}, receiver baud={receiver.baud_rate}"
                    ),
                    evidence=[
                        f"Sender config: baudRate={sender.baud_rate}",
                        f"Receiver config: baudRate={receiver.baud_rate}",
                    ],
                    root_cause="Sender and receiver are configured with different baud rates",
                    explanation=(
                        "The sender transmits bits at one baud rate while the receiver samples at another. "
                        "This causes bit sampling at incorrect instants and corrupts received data."
                    ),
                    suggested_correction=(
                        "Set both sender and receiver to the same baud rate (e.g. 9600)."
                    ),
                )
            )

        # Rule: UART-PARITY-MISMATCH (confirmed)
        if sender.parity != receiver.parity:
            diagnostics.append(
                DiagnosticResult(
                    diagnostic_id="UART-PARITY-MISMATCH",
                    severity="confirmed",
                    protocol="uart",
                    expected_behavior="Sender and receiver use the same parity mode",
                    observed_behavior=(
                        f"Sender parity={sender.parity}, receiver parity={receiver.parity}"
                    ),
                    evidence=[
                        f"Sender config: parity={sender.parity}",
                        f"Receiver config: parity={receiver.parity}",
                    ],
                    root_cause="Sender and receiver are configured with different parity modes",
                    explanation=(
                        "The sender generates a parity bit using one mode while the receiver expects another. "
                        "Every frame will fail the receiver's parity check."
                    ),
                    suggested_correction=(
                        "Set both sender and receiver to the same parity mode (e.g. 'none')."
                    ),
                )
            )

        # Rule: UART-INVALID-CONFIG (confirmed)
        config_errors: list[str] = []
        if sender.data_bits not in (5, 6, 7, 8):
            config_errors.append(f"Sender dataBits={sender.data_bits} is invalid")
        if receiver.data_bits not in (5, 6, 7, 8):
            config_errors.append(f"Receiver dataBits={receiver.data_bits} is invalid")
        valid_parity = {"none", "even", "odd", "mark", "space"}
        if sender.parity not in valid_parity:
            config_errors.append(f"Sender parity={sender.parity} is invalid")
        if receiver.parity not in valid_parity:
            config_errors.append(f"Receiver parity={receiver.parity} is invalid")
        valid_stop = {1, 1.5, 2}
        if sender.stop_bits not in valid_stop:
            config_errors.append(f"Sender stopBits={sender.stop_bits} is invalid")
        if receiver.stop_bits not in valid_stop:
            config_errors.append(f"Receiver stopBits={receiver.stop_bits} is invalid")
        if sender.baud_rate <= 0:
            config_errors.append(f"Sender baudRate={sender.baud_rate} is invalid")
        if receiver.baud_rate <= 0:
            config_errors.append(f"Receiver baudRate={receiver.baud_rate} is invalid")

        if config_errors:
            diagnostics.append(
                DiagnosticResult(
                    diagnostic_id="UART-INVALID-CONFIG",
                    severity="confirmed",
                    protocol="uart",
                    expected_behavior="UART configuration must use valid frame parameters",
                    observed_behavior="; ".join(config_errors),
                    evidence=config_errors,
                    root_cause="Misconfigured UART frame parameters",
                    explanation="One or more UART configuration values fall outside the supported range.",
                    suggested_correction=(
                        "Use dataBits in [5,6,7,8], parity in [none,even,odd,mark,space], "
                        "stopBits in [1,1.5,2], and a positive baud rate."
                    ),
                )
            )

        expected_stops = len(response.frames) * int(sender.stop_bits)
        actual_stops = sum(e.event_type == "stopBit" for e in response.events)
        if actual_stops < expected_stops:
            diagnostics.append(DiagnosticResult(
                diagnostic_id="UART-STOP-MISSING", severity="confirmed", protocol="uart",
                expected_behavior=f"{expected_stops} stop bits", observed_behavior=f"Only {actual_stops} stop bits present",
                evidence=[f"Expected {expected_stops}; observed {actual_stops}"],
                root_cause="Missing frame termination", explanation="One or more frames lack the configured stop bits.",
                suggested_correction="Restore the stop bits and retransmit."))

        # Also run event-level diagnostics
        event_req = UartDiagnoseRequest(
            simulation_id=response.simulation_id,
            events=response.events,
        )
        event_diagnostics = self.diagnose(event_req, sender.parity, sender.data_bits)
        diagnostics.extend(event_diagnostics.diagnostics)

        return UartDiagnoseResponse(
            simulation_id=response.simulation_id,
            diagnostics=diagnostics,
        )
