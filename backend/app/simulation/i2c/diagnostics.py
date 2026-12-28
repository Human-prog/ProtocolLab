"""Rule-based I²C diagnostic engine.

Every diagnostic references actual simulation evidence (events, transactions,
config). No LLM-generated diagnoses.
"""

from typing import Optional

from app.schemas.events import (
    I2cSimulateResponse,
    DiagnosticResult,
    DiagnosticSeverity,
    SimulationEvent,
    I2cConfig,
)


class I2cDiagnostics:
    """Deterministic, evidence-backed diagnostic rules for I²C."""

    def diagnose_with_config(
        self,
        response,
    ) -> dict:
        """Run diagnostics with full config context.

        Returns a dict with 'simulationId' and 'diagnostics' (camelCase keys).
        """
        diagnostics: list[dict] = []
        config = response.config.config
        events = response.events
        transactions = response.transactions

        # events may be dicts (camelCase) from the API or SimulationEvent objects
        def ev_type(e):
            return e.get("eventType") if isinstance(e, dict) else e.event_type

        def ev_name(e):
            return e.get("signalName") if isinstance(e, dict) else e.signal_name

        def ev_value(e):
            return e.get("signalValue") if isinstance(e, dict) else e.signal_value

        def ev_id(e):
            return e.get("eventId") if isinstance(e, dict) else e.event_id

        def ev_ts(e):
            return e.get("timestamp") if isinstance(e, dict) else e.timestamp

        def ev_bit(e):
            return e.get("bitIndex") if isinstance(e, dict) else e.bit_index

        # Index events by type
        starts = [e for e in events if ev_type(e) == "startCondition"]
        stops = [e for e in events if ev_type(e) == "stopCondition"]
        address_nacks = [
            e for e in events
            if ev_type(e) == "addressAck" and ev_value(e) is True
        ]
        data_nacks = [
            e for e in events
            if ev_type(e) == "dataAck" and ev_value(e) is True
        ]

        # Rule: I2C-START-MISSING (confirmed)
        if len(starts) == 0:
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="I2C-START-MISSING",
                    severity="confirmed",
                    affected_event_id=None,
                    expected_behavior="A START condition must precede every transaction",
                    observed_behavior="No START condition detected on SDA while SCL high",
                    evidence=["No startCondition events in simulation"],
                    root_cause="Master failed to generate START condition",
                    explanation="I²C transactions must begin with a START condition (SDA falls while SCL is high). None was detected.",
                    suggested_correction="Ensure the master drives SDA low while SCL is high to initiate the transaction.",
                )
            )

        # Rule: I2C-STOP-MISSING (confirmed)
        if len(stops) == 0:
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="I2C-STOP-MISSING",
                    severity="confirmed",
                    affected_event_id=None,
                    expected_behavior="A STOP condition must terminate every transaction",
                    observed_behavior="No STOP condition detected on SDA while SCL high",
                    evidence=["No stopCondition events in simulation"],
                    root_cause="Master failed to generate STOP condition",
                    explanation="I²C transactions must end with a STOP condition (SDA rises while SCL is high). None was detected, leaving the bus potentially locked.",
                    suggested_correction="Ensure the master drives SDA high while SCL is high to release the bus.",
                )
            )

        # Rule: I2C-ADDR-NACK (confirmed)
        for nack in address_nacks:
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="I2C-ADDR-NACK",
                    severity="confirmed",
                    affected_event_id=ev_id(nack),
                    expected_behavior="Slave acknowledges the address (SDA low during 9th clock)",
                    observed_behavior="Slave did not acknowledge the address (SDA high = NACK)",
                    evidence=[
                        f"Event {ev_id(nack)}: addressAck signalValue=high (NACK) at t={ev_ts(nack)}",
                        f"Address=0x{config.address:02X}, direction={config.direction}",
                    ],
                    root_cause="No slave at the addressed address, or slave not ready",
                    explanation="The address phase ended with NACK, meaning no slave responded to the 7-bit address.",
                    suggested_correction="Verify the slave address and that the slave device is powered and connected.",
                )
            )

        # Rule: I2C-DATA-NACK (confirmed)
        for nack in data_nacks:
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="I2C-DATA-NACK",
                    severity="confirmed",
                    affected_event_id=ev_id(nack),
                    expected_behavior="Receiver acknowledges each data byte (SDA low)",
                    observed_behavior="Receiver did not acknowledge a data byte (SDA high = NACK)",
                    evidence=[
                        f"Event {ev_id(nack)}: dataAck signalValue=high (NACK) at t={ev_ts(nack)}",
                        f"Bit index={ev_bit(nack)}",
                    ],
                    root_cause="Receiver unable to accept more data or end of read",
                    explanation="A data byte was followed by NACK, indicating the receiver cannot accept more data.",
                    suggested_correction="Reduce the number of bytes transmitted or verify receiver readiness.",
                )
            )

        # Rule: I2C-INVALID-ADDRESS (confirmed)
        if config.address < 0 or config.address > 127:
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="I2C-INVALID-ADDRESS",
                    severity="confirmed",
                    affected_event_id=None,
                    expected_behavior="7-bit slave address must be in range 0x00–0x7F",
                    observed_behavior=f"Address={config.address} out of range",
                    evidence=[f"Config address={config.address}"],
                    root_cause="Misconfigured slave address",
                    explanation="The configured address is outside the valid 7-bit I²C address range.",
                    suggested_correction="Use an address between 0 and 127.",
                )
            )

        # Rule: I2C-INVALID-FREQUENCY (confirmed)
        if config.clock_frequency <= 0:
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="I2C-INVALID-FREQUENCY",
                    severity="confirmed",
                    affected_event_id=None,
                    expected_behavior="Clock frequency must be a positive value",
                    observed_behavior=f"Clock frequency={config.clock_frequency} Hz",
                    evidence=[f"Config clockFrequency={config.clock_frequency}"],
                    root_cause="Misconfigured clock frequency",
                    explanation="The I²C clock frequency must be greater than zero.",
                    suggested_correction="Set clockFrequency to a supported value (e.g. 100000 for Standard mode).",
                )
            )

        # Rule: I2C-TRANSACTION-INVALID (confirmed)
        for tx in transactions:
            tx_valid = tx.get("isValid", True) if isinstance(tx, dict) else tx.is_valid
            tx_errors = tx.get("validationErrors", []) if isinstance(tx, dict) else tx.validation_errors
            if not tx_valid:
                diagnostics.append(
                    self._make_diag(
                        diagnostic_id="I2C-TRANSACTION-INVALID",
                        severity="confirmed",
                        affected_event_id=None,
                        expected_behavior="I²C transaction must be well-formed",
                        observed_behavior="; ".join(tx_errors),
                        evidence=tx_errors,
                        root_cause="Malformed I²C transaction structure",
                        explanation="The transaction failed validation against I²C protocol rules.",
                        suggested_correction="Verify START, address, ACK/NACK, data, and STOP are all present and correctly ordered.",
                    )
                )

        # Rule: I2C-SDA-STUCK-LOW (possible) - SDA never goes high outside START
        sda_high_events = [e for e in events if ev_name(e) == "SDA" and ev_value(e) is True]
        if len(sda_high_events) <= 2:  # only idle events
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="I2C-SDA-STUCK-LOW",
                    severity="possible",
                    affected_event_id=None,
                    expected_behavior="SDA should be high when idle and during ACK/NACK high phases",
                    observed_behavior="SDA remains low for most of the transaction",
                    evidence=[f"Only {len(sda_high_events)} SDA-high events detected"],
                    root_cause="SDA line stuck low or slave holding bus",
                    explanation="SDA never returns to a high state, suggesting a stuck-low line or a slave holding the bus.",
                    suggested_correction="Check for a slave holding SDA low; verify pull-up resistors.",
                )
            )

        clocks = [e for e in events if ev_name(e) == "SCL"]
        if clocks and not any(ev_value(e) for e in clocks):
            diagnostics.append(self._make_diag(
                diagnostic_id="I2C-SCL-STUCK-LOW", severity="confirmed", affected_event_id=None,
                expected_behavior="SCL toggles high and low", observed_behavior="SCL remains low throughout the capture",
                evidence=[f"{len(clocks)} SCL events, all low"], root_cause="Clock line held low",
                explanation="No rising clock edge is available to sample data.",
                suggested_correction="Release SCL and check the clock generator and pull-up resistor."))

        return {
            "simulationId": response.simulation_id,
            "diagnostics": diagnostics,
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_diag(
        diagnostic_id: str,
        severity: DiagnosticSeverity,
        affected_event_id: Optional[str],
        expected_behavior: str,
        observed_behavior: str,
        evidence: list[str],
        root_cause: Optional[str],
        explanation: str,
        suggested_correction: str,
    ) -> dict:
        return {
            "diagnosticId": diagnostic_id,
            "severity": severity,
            "protocol": "i2c",
            "affectedEventId": affected_event_id,
            "expectedBehavior": expected_behavior,
            "observedBehavior": observed_behavior,
            "evidence": evidence,
            "rootCause": root_cause,
            "explanation": explanation,
            "suggestedCorrection": suggested_correction,
        }
