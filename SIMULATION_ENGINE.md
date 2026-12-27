# ProtocolLab — Simulation Engine (UART)

## Model

The UART engine models a serial frame as a sequence of signal states over
simulated time:

```
idle (high) → start bit (low) → data bits [LSB first] → [parity bit] → stop bit(s) (high)
```

Each bit occupies one bit duration = 1 / baudRate seconds.

## States

- `idle`: line high between frames
- `start`: start bit, always low
- `data`: data bits, LSB first
- `parity`: optional parity bit (none/even/odd/mark/space)
- `stop`: stop bit(s), always high

## Configuration

| Field | Type | Values | Default |
|-------|------|--------|---------|
| baudRate | number | > 0 | 9600 |
| dataBits | integer | 5, 6, 7, 8 | 8 |
| parity | string | "none", "even", "odd", "mark", "space" | "none" |
| stopBits | number | 1, 2 (1.5 rejected at the API boundary) | 1 |

## Payload Conversion

- Text → ASCII bytes → bits (LSB first per byte)
- Bits → hexadecimal
- Hexadecimal → ASCII (where valid)
- Non-printable ASCII (below 0x20 or 0x7F) represented but not discarded.

## Output

For each simulation run, the engine produces:

1. **Frames**: one UARTFrame per character/byte in the payload.
2. **Events**: a flat list of SimulationEvent objects, one per bit plus frame boundary events.
3. **Decoded**: original payload, hex, ASCII, binary.
4. **Timing**: bit duration, total duration.

## Determinism

Same input + configuration → same output. No wall-clock timestamps, no
randomness. Simulated time is derived purely from baud rate and bit count.

## Frame Validation

- Start bit must be low.
- Stop bit(s) must be high.
- Parity bit (if present) must match configured parity.
- Data bits must match the configured data-bit count.

## Diagnostics Interface

The engine exposes enough structure for the diagnostic engine to evaluate:
- baud mismatch (sender vs receiver configured baud)
- parity mismatch (sender vs receiver configured parity)
- invalid frame configuration
- invalid stop-bit behavior
- malformed transmission

## I²C / SPI

Not implemented yet. See TASKS.md for ordering constraints.
