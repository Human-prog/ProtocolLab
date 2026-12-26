# ProtocolLab — Diagnostics Design

## Philosophy

Deterministic, rule-based diagnostics. No LLM-generated diagnoses. Every
diagnostic references actual simulation evidence (events, frames, config).

## Severity Levels

- **confirmed**: issue is verified by direct evidence.
- **possible**: issue is suspected but not uniquely proven.
- **warning**: condition is outside norm but not necessarily a failure.
- **informational**: observation for context only.

## Diagnostic Result Schema

| Field | Type | Notes |
|-------|------|-------|
| diagnosticId | string | unique rule ID |
| severity | string | confirmed / possible / warning / informational |
| protocol | string | "uart" |
| affectedEventId | string | references a simulation event |
| expectedBehavior | string | what should happen |
| observedBehavior | string | what actually happened |
| evidence | string[] | event IDs and values supporting the diagnosis |
| rootCause | string | established root cause, or null |
| explanation | string | human-readable explanation |
| suggestedCorrection | string | actionable fix |

## UART Diagnostic Rules

### UART-BAUD-MISMATCH (confirmed)
- Condition: sender.baudRate ≠ receiver.baudRate
- Evidence: sender config baud, receiver config baud, bit timing mismatch in events
- Expected: sender and receiver agree on bit duration
- Observed: bit durations differ or receiver samples at wrong instants
- Root cause: differing baud rate configuration
- Correction: set both sides to the same baud rate

### UART-PARITY-MISMATCH (confirmed)
- Condition: sender.parity ≠ receiver.parity
- Evidence: sender parity config, receiver parity config, parity bit value vs computed
- Expected: parity bit matches receiver's expected parity
- Observed: parity bit does not match receiver's computation
- Root cause: differing parity configuration
- Correction: set both sides to the same parity

### UART-INVALID-CONFIG (confirmed)
- Condition: dataBits ∉ [5,6,7,8], or invalid parity, or invalid stopBits
- Evidence: configuration values
- Expected: valid UART configuration
- Observed: invalid configuration value
- Root cause: misconfigured frame parameters
- Correction: use valid dataBits/parity/stopBits

### UART-STOP-LOW (confirmed)
- Condition: a stop bit is low in a transmitted frame
- Evidence: stop-bit events with signalValue = low
- Expected: stop bit is high
- Observed: stop bit is low
- Root cause: line disturbance or faulty transmitter
- Correction: check transmitter and line integrity

### UART-PARITY-ERROR (possible)
- Condition: received parity bit ≠ computed parity for received data
- Evidence: data bits, parity bit event, computed parity
- Expected: parity bit matches computed parity over data bits
- Observed: mismatch
- Root cause: noise or bit corruption during transmission
- Correction: retransmit; check signal integrity

### UART-MALFORMED (confirmed)
- Condition: frame structure does not match expected start/data/parity/stop sequence
- Evidence: event sequence vs expected sequence
- Expected: well-formed frame
- Observed: missing start bit, extra bits, wrong ordering
- Root cause: transmitter or framing error
- Correction: verify transmitter framing logic

## Diagnostic Confidence

Do not pretend every corrupted transmission has one uniquely identifiable cause.
When multiple causes are possible, emit multiple diagnostics with "possible"
severity and explain the ambiguity.
