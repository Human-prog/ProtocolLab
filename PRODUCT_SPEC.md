# ProtocolLab — Product Specification

## Overview

ProtocolLab is a browser-based digital communication simulation and debugging
platform. Users configure communication protocols, simulate digital
transmissions, and debug communication failures with deterministic,
evidence-backed results.

## User Goals

1. Configure a communication protocol (UART first; I²C and SPI later).
2. Simulate a digital transmission and observe bit-level signals.
3. Inspect decoded data (binary, hex, ASCII) and frame configuration.
4. Examine timing and signal transitions on an interactive waveform.
5. Introduce controlled, reproducible faults and observe the effect.
6. Detect communication failures and understand root cause via diagnostics.
7. Correct configuration and re-simulate to compare results.

## Core Features (P0 — UART)

### Protocol Configuration
- Baud rate (configurable)
- Data bits (5–8)
- Parity (none, even, odd, mark, space)
- Stop bits (1 or 2; 1.5 is rejected at the API boundary and is not supported)
- Payload input (text / ASCII / binary / hex)

### Simulation
- Deterministic frame generation from payload + configuration
- Bit-level output (idle, start bit, data bits, optional parity, stop bits)
- Timing information per bit
- Sender and receiver configuration
- Frame validation

### Decoding
- Original payload
- Encoded bits
- Hexadecimal values
- ASCII values (where valid; non-printable handled gracefully)
- Decoded receiver output
- Frame configuration

### Waveform Viewer
- Digital high/low states
- Correct signal transitions
- Time axis with bit boundaries
- Protocol annotations
- Start/stop markers
- Bit labels
- Zooming and navigation
- Selected-bit inspection (index, binary value, signal state, frame field, simulated time)
- Current playback position
- Step-by-step playback

### Diagnostics (rule-based, evidence-backed)
- Sender/receiver baud mismatch
- Parity mismatch
- Invalid frame configuration
- Invalid stop-bit behavior
- Malformed simulated transmission
- For each: diagnostic ID, severity, protocol, affected event, expected vs observed behavior, evidence, root cause (when established), explanation, suggested correction
- Severity levels: confirmed issue, possible issue, warning, informational

### Fault Injection
- Explicit, selectable fault scenarios
- Reproducible results
- Original experiment preserved (no silent mutation)
- Applied fault recorded
- Observable differences in simulation output
- Connection to diagnostic engine
- Reset to original configuration

## Core Features (P1 — I²C, after UART accepted)

- START condition
- Address transmission
- Read/write bit
- ACK/NACK
- Data bytes
- STOP condition
- SDA and SCL signals
- Transaction timeline
- Address validation
- Timing validation
- Fault injection
- Diagnostic explanations

## Core Features (P2 — SPI, optional)

- CPOL, CPHA
- MOSI, MISO
- Chip select
- Clock frequency
- Bit order
- Mode validation
- Fault scenarios

## Non-Goals

- Generic AI chatbot
- Generic dashboard with protocol names attached
- Electrical/physical sensor simulation
- Virtual peripherals (may be added later)
- Docker, Rust, C++, microservices (without documented reason and approval)

## Success Criteria

- UART simulation is deterministic: same input + config → same output.
- Waveform data derives from simulation events (no decorative waveforms).
- Diagnostics are rule-based and testable; no LLM-invented diagnoses.
- Fault injection is explicit and reproducible; original config never silently mutated.
- All features have tests; tests pass before a feature is marked complete.
- Application is independently understandable, runnable, and demonstrable.
