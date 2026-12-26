# ProtocolLab — Test Strategy

## Testing Pyramid

1. Unit tests (simulation engine, diagnostics, fault injection, decoding)
2. API integration tests (endpoints, schemas, error responses)
3. Frontend component tests (waveform, config panel, diagnostics)
4. End-to-end simulation flow tests (configure → simulate → decode → diagnose → fault → reset)

## Backend Testing (pytest)

UART engine tests:
- Valid frames for all data-bit configs (5, 6, 7, 8)
- All parity configs (none, even, odd, mark, space)
- All stop-bit configs (1, 1.5, 2)
- Multiple baud rates (9600, 19200, 115200)
- Binary encoding correctness
- Hexadecimal decoding correctness
- ASCII handling (printable and non-printable)
- Sender/receiver baud mismatch detection
- Sender/receiver parity mismatch detection
- Invalid frame configuration rejection
- Invalid stop-bit behavior (stop bit low)
- Malformed transmission detection
- Fault injection reproducibility
- Diagnostic correctness (each rule fires on the right input)
- Deterministic repeatability (same input → same output, run N times)
- Edge cases: empty payload, single character, max payload
- Invalid inputs: negative baud, zero data bits, unknown parity

API tests:
- /health returns 200
- /api/v1/uart/simulate returns valid schema
- /api/v1/uart/fault returns applied fault
- /api/v1/uart/diagnose returns diagnostics
- 400 on invalid input
- 404 on unknown simulationId
- Events accurately represent generated frames

## Frontend Testing (Vitest)

- Waveform renders events correctly
- Bit selection shows correct info (index, value, signal state, frame field, time)
- Zoom and navigation work
- Decoding panel shows hex/ASCII/binary
- Diagnostics panel shows severity and explanation
- Fault injection applies and resets
- API client matches TypeScript interfaces

## Test Evidence Requirement

A feature is complete only when tests exist AND pass. No feature is marked
complete because a page renders.

## Diagnostics Reference Evidence

Every diagnostic test must assert that the diagnostic references actual
simulation event IDs and values, not hardcoded strings.
