# ProtocolLab — Architecture

## Layer Separation

Strict separation between:

1. Frontend presentation
2. API communication
3. Protocol simulation
4. Event generation
5. Decoding
6. Timing validation
7. Fault injection
8. Diagnostics
9. Test execution

## Dependency Direction

Frontend → API client → Backend API → Simulation engine → Event model

The protocol engine is usable independently of the frontend. The frontend does
not contain duplicated protocol logic.

## Backend Structure (Python / FastAPI)

```
backend/
  app/
    main.py            # FastAPI app, health endpoint, route mounting
    api/
      routes.py        # HTTP route handlers (thin layer)
    schemas/
      events.py        # Pydantic models for simulation events
    core/
      config.py        # Application configuration (env vars)
    simulation/
      uart/
        engine.py      # UART frame generation, timing, bit-level output
        frames.py      # UART frame model and validation
        decoding.py    # Payload <-> bit conversion
        diagnostics.py # Rule-based diagnostic engine
      faults/
        injector.py    # Fault injection logic
    simulation/engine.py  # Base protocol engine interface (shared)
  tests/
    test_uart.py       # UART backend tests
  requirements.txt
```

## Frontend Structure (React / TypeScript / Vite)

```
frontend/
  src/
    main.tsx           # Entry point
    App.tsx            # App shell, routing
    types/
      events.ts        # TypeScript interfaces mirroring Pydantic event models
    api/
      client.ts        # Typed API client (fetch-based)
    components/
      simulator/       # UART configuration panel
      waveform/        # Interactive SVG waveform viewer
      decoding/        # Decoding panels
      diagnostics/     # Diagnostic display
      faults/          # Fault injection controls
    store/             # Simulation state (Zustand or React context)
  tests/
```

## Data Flow

1. User configures protocol + payload in frontend.
2. Frontend sends configuration to backend via typed API client.
3. Backend validates input (Pydantic), runs simulation engine.
4. Engine produces structured simulation events (Pydantic models).
5. Backend returns events to frontend.
6. Frontend renders waveform from events (no decorative data).
7. Frontend runs diagnostics against events (rule-based).
8. User inspects bits, decoding, diagnostics; may inject faults and re-simulate.

## Event Model

Every simulation event contains (fields present when applicable):

- eventId: string
- protocol: string
- eventType: string
- timestamp: number (simulated time)
- signalName: string
- signalValue: boolean | number
- bitIndex: number | null
- dataValue: string | null
- expectedState: string | null
- actualState: string | null
- errorReference: string | null

## Determinism

The simulation engine is deterministic. Same input and configuration produce
the same output. No randomness, no timestamps from wall clock, no LLM.

## Testing

- Backend: pytest
- Frontend: Vitest (or appropriate frontend testing framework)
- API integration tests included
