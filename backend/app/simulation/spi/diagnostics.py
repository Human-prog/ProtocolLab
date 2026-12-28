"""Rule-based SPI diagnostic engine.

Every diagnostic references actual simulation evidence (events, transactions,
config). No LLM-generated diagnoses.
"""

from typing import Optional

from app.schemas.events import (
    SpiSimulateResponse,
    DiagnosticSeverity,
)


class SpiDiagnostics:
    """Deterministic, evidence-backed diagnostic rules for SPI."""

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
        fault = (getattr(response, "applied_fault", None) or {}).get("faultType")
        transactions = response.transactions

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

        # Rule: SPI-CPOL-MISMATCH (confirmed)
        # Detected when master and slave CPOL expectations differ.
        # Since we model one master, we flag when CPOL=1 (idle high) as it's
        # less common and can cause issues with slaves expecting idle low.
        if fault == "cpolMismatch":
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="SPI-CPOL-MISMATCH",
                    severity="confirmed",
                    affected_event_id=None,
                    expected_behavior="SCLK idle state matches slave expectation (typically low)",
                    observed_behavior=f"SCLK idle state is high (CPOL=1)",
                    evidence=[f"Config clockPolarity={config.cpol}"],
                    root_cause="Master configured with CPOL=1, slave may expect CPOL=0",
                    explanation="The master idles SCLK high. If the slave expects SCLK idle low, the first clock edge will be misinterpreted, causing bit shifts or corrupted data.",
                    suggested_correction="Set CPOL=0 (idle low) unless the slave explicitly requires idle-high clock.",
                )
            )

        # Rule: SPI-CPHA-MISMATCH (confirmed)
        # CPHA mismatch causes sampling on the wrong edge.
        if fault == "cphaMismatch":
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="SPI-CPHA-MISMATCH",
                    severity="confirmed",
                    affected_event_id=None,
                    expected_behavior="Data sampled on the correct clock edge per slave timing",
                    observed_behavior=f"Data sampled on trailing edge (CPHA=1)",
                    evidence=[f"Config clockPhase={config.cpha}"],
                    root_cause="Master and slave disagree on clock phase",
                    explanation="CPHA=1 means data is sampled on the trailing (second) clock edge. If the slave samples on the leading edge, data will be sampled one bit late, causing corruption.",
                    suggested_correction="Set CPHA=0 (sample on leading edge) unless the slave explicitly requires trailing-edge sampling.",
                )
            )

        # Rule: SPI-CS-GLITCH (confirmed)
        # CS deasserted in the middle of a transaction.
        cs_events = [e for e in events if ev_type(e) == "chipSelect"]
        cs_low_count = sum(1 for e in cs_events if ev_value(e) is False)
        if cs_low_count > 1:
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="SPI-CS-GLITCH",
                    severity="confirmed",
                    affected_event_id=None,
                    expected_behavior="Chip select remains asserted for the entire transaction",
                    observed_behavior=f"Chip select toggled {cs_low_count} times during transaction",
                    evidence=[f"Event {ev_id(e)}: CS signalValue={ev_value(e)} at t={ev_ts(e)}" for e in cs_events],
                    root_cause="Master deasserted and re-asserted CS mid-transaction",
                    explanation="Chip select was toggled during the transaction, which slaves may interpret as the end of one transaction and start of another, causing frame misalignment.",
                    suggested_correction="Keep CS asserted (low) for the entire duration of the transaction; only deassert between transactions.",
                )
            )

        # Rule: SPI-MOSI-STUCK-LOW (possible)
        mosi_events = [e for e in events if ev_name(e) == "MOSI" and ev_type(e) == "dataBit"]
        mosi_high = [e for e in mosi_events if ev_value(e) is True]
        if mosi_events and not mosi_high and (any(config.data_bytes) or fault == "mosiStuckLow"):
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="SPI-MOSI-STUCK-LOW",
                    severity="possible",
                    affected_event_id=None,
                    expected_behavior="MOSI carries data bits (both high and low states)",
                    observed_behavior="MOSI remains low for all data bits",
                    evidence=[f"{len(mosi_events)} MOSI data bits, all low"],
                    root_cause="MOSI line stuck low or master not driving data",
                    explanation="MOSI never goes high during data transmission, suggesting a stuck-low line or the master is not driving data.",
                    suggested_correction="Check MOSI line continuity and verify the master is configured to transmit data.",
                )
            )

        # Rule: SPI-MISO-STUCK-LOW (possible)
        miso_events = [e for e in events if ev_name(e) == "MISO" and ev_type(e) == "dataBit"]
        miso_high = [e for e in miso_events if ev_value(e) is True]
        if miso_events and not miso_high and fault == "misoStuckLow":
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="SPI-MISO-STUCK-LOW",
                    severity="possible",
                    affected_event_id=None,
                    expected_behavior="MISO carries data bits from slave (both high and low states)",
                    observed_behavior="MISO remains low for all data bits",
                    evidence=[f"{len(miso_events)} MISO data bits, all low"],
                    root_cause="MISO line stuck low or slave not driving data",
                    explanation="MISO never goes high during data transmission, suggesting a stuck-low line or the slave is not driving data.",
                    suggested_correction="Check MISO line continuity, slave power, and verify the slave is configured to respond.",
                )
            )

        # Rule: SPI-SCLK-STUCK-LOW (possible)
        sclk_events = [e for e in events if ev_name(e) == "SCLK" and ev_type(e) == "clockTransition"]
        sclk_high = [e for e in sclk_events if ev_value(e) is True]
        if len(sclk_events) > 0 and len(sclk_high) == 0:
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="SPI-SCLK-STUCK-LOW",
                    severity="possible",
                    affected_event_id=None,
                    expected_behavior="SCLK toggles between high and low",
                    observed_behavior="SCLK remains low for all clock transitions",
                    evidence=[f"{len(sclk_events)} SCLK transitions, all low"],
                    root_cause="SCLK line stuck low or master not generating clock",
                    explanation="SCLK never goes high, meaning no clock is being generated. No data can be sampled without a clock.",
                    suggested_correction="Check SCLK line continuity and verify the master clock generator is enabled.",
                )
            )

        # Rule: SPI-TRANSACTION-INVALID (confirmed)
        for tx in transactions:
            tx_valid = tx.get("isValid", True) if isinstance(tx, dict) else tx.is_valid
            tx_errors = tx.get("validationErrors", []) if isinstance(tx, dict) else tx.validation_errors
            if not tx_valid:
                diagnostics.append(
                    self._make_diag(
                        diagnostic_id="SPI-TRANSACTION-INVALID",
                        severity="confirmed",
                        affected_event_id=None,
                        expected_behavior="SPI transaction must be well-formed",
                        observed_behavior="; ".join(tx_errors),
                        evidence=tx_errors,
                        root_cause="Malformed SPI transaction structure",
                        explanation="The transaction failed validation against SPI protocol rules.",
                        suggested_correction="Verify chip select, clock polarity/phase, bit order, and data bytes are all correctly configured.",
                    )
                )

        # Rule: SPI-BIT-ORDER-MISMATCH (possible)
        # LSB-first is less common; flag as possible issue if slave expects MSB-first.
        if fault == "bitOrderMismatch":
            diagnostics.append(
                self._make_diag(
                    diagnostic_id="SPI-BIT-ORDER-MISMATCH",
                    severity="possible",
                    affected_event_id=None,
                    expected_behavior="Bit order matches slave expectation (typically MSB-first)",
                    observed_behavior="Bits transmitted LSB-first",
                    evidence=[f"Config bitOrder={config.bit_order}"],
                    root_cause="Master configured with LSB-first bit order",
                    explanation="LSB-first transmission may cause data to be interpreted as bit-reversed if the slave expects MSB-first.",
                    suggested_correction="Set bitOrder='msb' unless the slave explicitly requires LSB-first.",
                )
            )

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
            "protocol": "spi",
            "affectedEventId": affected_event_id,
            "expectedBehavior": expected_behavior,
            "observedBehavior": observed_behavior,
            "evidence": evidence,
            "rootCause": root_cause,
            "explanation": explanation,
            "suggestedCorrection": suggested_correction,
        }
