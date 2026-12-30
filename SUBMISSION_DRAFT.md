# ProtocolLab — Devpost Submission Draft

Prepared with OpenAI Codex assistance. Review personal statements and unresolved
fields before copying this into Devpost. Nothing in this file has been submitted.

## Project name

ProtocolLab

## Elevator pitch

See how UART, I²C, and SPI work, inspect every signal, and learn to debug communication faults through reproducible simulations and evidence-backed explanations.

## Inspiration

Learning a communication protocol means connecting several ideas: configuration,
bits on a wire, timing, decoded data, and what changes when something goes wrong.
ProtocolLab brings those views together so students can explore them without
needing a physical board or logic analyzer.

## What it does

ProtocolLab is a browser-based digital communication simulation and debugging
workbench for students learning embedded systems.

Users configure UART, I²C, or SPI, enter a payload, and run a simulation. The
workbench plots the backend's timed signal events and displays decoded hexadecimal,
binary, and ASCII data. Selecting a waveform interval reveals its signal, bit
index, state, field, and simulated timestamp.

Fault injection lets users change a known capture deliberately. Examples include
UART stop-bit errors and baud mismatch, I²C missing START/STOP conditions and stuck
clock lines, and SPI clock polarity/phase changes and stuck data lines. Diagnostics
show the observed behavior, evidence, explanation, and suggested correction.
Restoring the original capture makes the experiment repeatable.

## How we built it

A Python backend uses FastAPI and Pydantic to validate requests and expose protocol
simulation, fault, and diagnostic endpoints. Protocol-specific modules generate
digital signal events and simulated timing. Diagnostics use explicit rules rather
than generated AI explanations at runtime.

The demonstration workbench uses HTML, CSS, JavaScript, and SVG. It renders the
backend's events, supports waveform zoom and keyboard inspection, and uses the Web
Animations API for brief interaction feedback with reduced-motion support. A
separate React/TypeScript frontend also exists in the repository.

Testing uses pytest, Vitest, Node's test runner, and jsdom. Browser click-throughs
were used to check the complete simulation, fault, reset, and validation workflows.

## Challenges we ran into

Keeping the waveform, decoded bytes, and diagnostics consistent required testing
the same experiment across multiple representations. Browser testing exposed
parity diagnostics that flagged clean frames, incorrect LSB-first decoding, and
SPI modes that were incorrectly treated as faults. These were corrected and
covered by regression tests.

A boundary test also found that the UART baud-mismatch fault could exceed the
supported receiver baud range. The fault now chooses a supported rate, including
at the maximum sender rate.

## Accomplishments

- Three protocols share a single interactive workbench.
- Waveforms use timed simulation events and support interval inspection.
- Fault experiments preserve the original capture for restoration.
- Diagnostics provide traceable evidence and suggested corrections.
- The latest recorded backend run passed 181 tests; rerun before submitting.

## What we learned

A passing test suite needs realistic interaction checks as well as unit tests.
Testing complete user experiments helped reveal inconsistencies between protocol
configuration, signal events, decoding, and diagnostic wording.

Project-owner review: personalize this section with your own learning and avoid
claiming experiences that do not reflect your participation.

## What's next

Possible extensions include guided exercises, saved experiments, configurable
simulated slave responses, and richer comparison between clean and faulty captures.
These are future ideas, not implemented features.

## Built with

Python, FastAPI, Pydantic, Uvicorn, HTML, CSS, JavaScript, SVG, Web Animations API,
React, TypeScript, Vite, Tailwind CSS, pytest, Vitest, Node.js, jsdom.

## Attribution / AI disclosure

OpenAI Codex / ChatGPT assisted with implementation, debugging, tests, interface
refinement, browser testing, and documentation. The Impeccable skill supplied
design and animation guidance. Third-party dependencies include FastAPI, Pydantic,
Uvicorn, React, Vite, Tailwind CSS, pytest, Vitest, jsdom, httpx, and python-dotenv.
See AI_DISCLOSURE.md and the dependency manifests for details. Add any earlier
tools, templates, or borrowed assets before submission.

## How judges can try it

1. Open the public demonstration link below.
2. Select UART, keep the default configuration, and transmit `Hi`.
3. Check hexadecimal `48 69`; select an interval in the waveform.
4. Apply **Stop bit held low** and read its diagnostic evidence.
5. Choose **Restore original**, then explore I²C and SPI.

No private API key is required by the simulator.

## Limitations

ProtocolLab models digital protocol behavior, not analog electrical effects or
physical hardware. I²C read data and SPI MISO are simulated zero-byte responses.
Captures are held in memory and reset with the backend. Reproducibility refers to
signal behavior and timing; run identifiers vary.

## Links and owner-confirmed fields

- Public live link: **PENDING DEPLOYMENT**. Localhost is not a public submission link.
- Source code: https://github.com/Human-prog/ProtocolLab — anonymous access unverified.
- Demo video: **PENDING RECORDING / UPLOAD** (optional, recommended; maximum 3 minutes).
- Team members and Devpost profiles: **OWNER INPUT REQUIRED**.
- Student eligibility and original-work dates: **OWNER CONFIRMATION REQUIRED**.
- Additional tool/asset attribution: **OWNER REVIEW REQUIRED**.
- Prize-track selections: **PENDING REVIEW OF APPLICABLE TRACK REQUIREMENTS**.

## Official references

- Requirements: https://syntax-hacks-2026.devpost.com/
- Rules: https://syntax-hacks-2026.devpost.com/rules
- Deadline: January 17, 2027 at 5:00 PM Eastern.
