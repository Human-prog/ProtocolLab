# ProtocolLab — Demo Recording Script

Drafted with OpenAI Codex assistance. Target: 2 minutes 30 seconds, leaving room
under the event's three-minute recommendation limit. Record the deployed version
after verifying it from a signed-out browser.

| Time | Screen action | Narration |
| --- | --- | --- |
| 0:00–0:20 | Open the workbench | “ProtocolLab helps students understand and debug UART, I²C, and SPI without a physical board or logic analyzer. It connects configuration, signals, decoded bytes, and diagnostic evidence.” |
| 0:20–0:45 | UART defaults; transmit `Hi` | “At 9600 baud with eight data bits and one stop bit, this payload becomes these timed signal events. The decoder shows 48 69 in hexadecimal and Hi in ASCII.” |
| 0:45–1:00 | Select a data interval; change zoom | “Each interval exposes its state, frame field, bit index, and simulated time. Zoom makes individual transitions easier to inspect.” |
| 1:00–1:30 | Apply Stop bit held low; expand evidence | “Now we deliberately drive the stop bits low. A backend rule identifies the violation, points to the captured events, and suggests a correction. These explanations come from rules, not an AI model at runtime.” |
| 1:30–1:45 | Restore original | “The original capture stays preserved, so the experiment can be reset without silently changing its inputs.” |
| 1:45–2:00 | I²C defaults; simulate | “I²C adds separate data and clock traces, addressing, acknowledgments, and START and STOP conditions.” |
| 2:00–2:15 | SPI defaults; simulate | “SPI exposes clock, MOSI, MISO, chip select, mode, and bit-order settings.” |
| 2:15–2:30 | Return to a clear clean capture | “The simulation engines run in Python behind FastAPI. The interface renders their events directly. ProtocolLab is a digital teaching simulator; read responses are simulated, and it does not model analog electronics.” |

Before recording:

- Use the public `/workbench.html` entry point and verify backend availability.
- Reset zoom to Fit and use the default `Hi` payload.
- Keep diagnostic evidence readable at the recording resolution.
- Avoid showing credentials, local environment files, or unrelated windows.
- Include the actual public link and repository link in the video description.
- Watch the uploaded recording end to end and confirm its duration and permissions.
