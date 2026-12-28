# ProtocolLab — Protocol Specifications

## UART (P0)

### Frame Structure

```
Idle:   HIGH
Start:  LOW  (1 bit)
Data:   D0 D1 ... Dn-1  (n = dataBits, LSB first)
Parity: P    (1 bit, optional, per parity config)
Stop:   HIGH (1, 1.5, or 2 bits)
Idle:   HIGH
```

### Configuration Options

- Baud rate: any positive integer (common: 9600, 19200, 38400, 57600, 115200)
- Data bits: 5, 6, 7, 8
- Parity: none, even, odd, mark, space
- Stop bits: 1, 1.5, 2

### Bit Order

LSB first (bit 0 transmitted first).

### Timing

- Bit duration = 1 / baudRate seconds.
- Frame duration = (1 + dataBits + parityBits + stopBits) × bitDuration.

### Supported Faults

- Baud mismatch (sender ≠ receiver)
- Parity mismatch (sender ≠ receiver)
- Parity bit corruption
- Data bit corruption
- Stop bit corruption (stop bit driven low)
- Missing stop bit
- Extra start bit

### Receiver Baud Tolerance (Fault Injection Default)

When a `baudMismatch` fault is injected without an explicit `receiverBaudRate`, the default receiver baud is a documented receiver-tolerance rule:

- `sender.baudRate × 2` when `sender.baudRate ≤ 2,000,000` — stays within the supported 1–4,000,000 baud range.
- `sender.baudRate ÷ 2` (integer division) when `sender.baudRate > 2,000,000` — halving keeps high baud rates in range instead of doubling past 4,000,000.

Boundary behavior: exactly 2,000,000 doubles to 4,000,000; 2,000,001 halves to 1,000,000.

The response records the effective baud in `appliedFault.effectiveBaudRate` (also echoed in `config.receiver.baudRate`), with `appliedFault.baudPolicy` set to `default-double`, `default-halve`, or `explicit`; `appliedFault.description` spells it out — `Receiver baud rate changed to {new_baud} (sender: {sender_baud}; policy: {baud_policy})` — so a rerun can reproduce why a rate above 2M (e.g. 2,500,000 → 1,250,000) behaved differently from one at or below 2M.

### Diagnostic Rules

| Rule | Condition | Severity |
|------|-----------|----------|
| UART-BAUD-MISMATCH | sender.baudRate ≠ receiver.baudRate | confirmed |
| UART-PARITY-MISMATCH | sender.parity ≠ receiver.parity | confirmed |
| UART-INVALID-CONFIG | dataBits not in [5,6,7,8] or invalid parity/stopBits | confirmed |
| UART-STOP-LOW | stop bit is low | confirmed |
| UART-MALFORMED | frame does not match expected structure | confirmed |
| UART-PARITY-ERROR | received parity ≠ computed parity | possible |

## I²C (P1 — not yet implemented)

### Conditions

- START: SDA falls while SCL is high.
- STOP: SDA rises while SCL is high.
- ACK: SDA low during 9th clock pulse.
- NACK: SDA high during 9th clock pulse.

### Frame

START → Address (7 bits) → R/W bit → ACK/NACK → Data (N bytes) → ACK/NACK per byte → STOP

## SPI (P2 — optional, not yet implemented)

- CPOL: clock polarity (idle high/low)
- CPHA: clock phase (sample on leading/trailing edge)
- MOSI: master out slave in
- MISO: master in slave out
- CS: chip select (active low)
