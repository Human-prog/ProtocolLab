#!/usr/bin/env python3
"""Rerunnable UART smoke for T-402 (ProtocolLab).

Checks the verified fixture and the decision-10 guardrails against a live API:

  1. Valid pair (TX/RX 9600, 8N1, stop 1) -> 2 frames, 27 events, no diagnostics.
  2. baudMismatch fault (receiver -> 19200) -> 200, new simulation id.
  3. Diagnose the faulted id without echoing events -> exactly
     UART-BAUD-MISMATCH / confirmed.
  4. Same id with a deliberately mismatched echo (valid 9600/9600 events) ->
     identical diagnostics, proving the echo is ignored, not trusted.
  5. Unknown simulation id -> 404 (never a clean bill of health).

The mismatched echo in step 4 is constructed from the valid-pair response.
After 3776bc1 the client no longer sends `events`, so this case is
smoke-only and must not be assumed covered by end-to-end testing.

Usage:
    python smoke_uart.py [--base-url http://127.0.0.1:8000/api/v1]

Exit code 0 only if every assertion passes; exit 2 if the target is a
pre-fix build (it answers 200 [] for an unknown id), so a stale listener
cannot be certified as a passing deploy.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
import uuid

EXPECTED_DIAGNOSTIC_ID = "UART-BAUD-MISMATCH"
EXPECTED_SEVERITY = "confirmed"
EXPECTED_EVENTS = 27
EXPECTED_FRAMES = 2


def post(base_url: str, path: str, body: dict):
    """POST JSON and return (status, parsed). Raises on non-2xx with detail."""
    req = urllib.request.Request(
        base_url + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode(errors="replace")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"detail": raw}
        return exc.code, payload


def simulate(base_url, sender_baud, receiver_baud, payload="Hi"):
    status, data = post(
        base_url,
        "/uart/simulate",
        {
            "protocol": "uart",
            "payload": payload,
            "payload_format": "ascii",
            "sender": {
                "label": "TX",
                "baud_rate": sender_baud,
                "data_bits": 8,
                "parity": "none",
                "stop_bits": 1,
            },
            "receiver": {
                "label": "RX",
                "baud_rate": receiver_baud,
                "data_bits": 8,
                "parity": "none",
                "stop_bits": 1,
            },
        },
    )
    if status != 200:
        raise AssertionError(f"simulate {sender_baud}/{receiver_baud} -> {status}: {data}")
    return data


def diagnose(base_url, simulation_id, events=None):
    body = {"simulationId": simulation_id}
    if events is not None:
        body["events"] = events
    return post(base_url, "/uart/diagnose", body)


def find_baud_diagnostic(data):
    return [
        d
        for d in data.get("diagnostics", [])
        if d.get("diagnosticId") == EXPECTED_DIAGNOSTIC_ID
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/api/v1")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    failures = []

    # 0. Refuse to certify a pre-fix build: it answers 200 [] for unknown ids.
    probe = diagnose(base, str(uuid.uuid4()), [])
    if probe[0] == 200 and probe[1].get("diagnostics") == []:
        print("FAIL  instance: pre-fix build (unknown id returned 200 [] instead of 404)")
        print("       Restart from 6476525 or point at a fixed instance (8001/8002).")
        return 2
    if probe[0] != 404:
        print(f"FAIL  instance: unknown id returned {probe[0]} instead of 404")
        print(f"       body: {str(probe[1])[:160]}")
        failures.append("instance: unknown id rejected")

    def check(name, condition, detail=""):
        if condition:
            print(f"PASS  {name}")
        else:
            print(f"FAIL  {name}  {detail}")
            failures.append(name)

    # 1. Valid pair: clean baseline.
    valid = simulate(base, 9600, 9600)
    check("valid pair: 2 frames", len(valid.get("frames", [])) == EXPECTED_FRAMES,
          f"got {len(valid.get('frames', []))}")
    check("valid pair: 27 events", len(valid.get("events", [])) == EXPECTED_EVENTS,
          f"got {len(valid.get('events', []))}")
    valid_diag = diagnose(base, valid["simulationId"])
    check("valid pair: no diagnostics",
          valid_diag[0] == 200 and valid_diag[1].get("diagnostics") == [],
          f"status {valid_diag[0]}, body {valid_diag[1]}")

    # 2. Inject the known fault; the fault response owns the new id.
    fault_status, fault = post(
        base,
        "/uart/fault",
        {
            "simulationId": valid["simulationId"],
            "faultType": "baudMismatch",
            "faultConfig": {"receiverBaudRate": 19200},
        },
    )
    check("fault: 200", fault_status == 200, f"status {fault_status}")
    check("fault: receiverBaudRate applied",
          (fault.get("appliedFault") or {}).get("faultConfig", {}).get("receiverBaudRate") == 19200,
          json.dumps(fault.get("appliedFault"))[:200])
    faulted_id = fault.get("simulationId")
    check("fault: returns new simulation id",
          isinstance(faulted_id, str) and faulted_id != valid["simulationId"],
          "fault did not return a new id")
    check("fault: 27 events", len(fault.get("events", [])) == EXPECTED_EVENTS,
          f"got {len(fault.get('events', []))}")

    # 3. Diagnose from the server record alone (no echo).
    no_echo = diagnose(base, faulted_id)
    check("diagnose without echo: 200", no_echo[0] == 200, f"status {no_echo[0]}")
    matches = find_baud_diagnostic(no_echo[1])
    check("diagnose without echo: UART-BAUD-MISMATCH / confirmed",
          len(matches) == 1 and matches[0].get("severity") == EXPECTED_SEVERITY,
          json.dumps(matches)[:300])

    # 4. Mismatched echo: the valid-pair events from step 1, replayed against the
    # faulted id. Constructed here from the API response, not from UI state —
    # after 3776bc1 the app no longer sends `events`, so this is smoke-only
    # and a future reader must not assume e2e covers it.
    # If the server trusted client evidence, this would differ from step 3.
    echoed = diagnose(base, faulted_id, valid.get("events"))
    check("mismatched echo ignored: identical diagnostics",
          echoed[0] == 200
          and json.dumps(echoed[1].get("diagnostics"), sort_keys=True)
          == json.dumps(no_echo[1].get("diagnostics"), sort_keys=True),
          "echo changed the result")

    # 5. Unknown id must not return a clean bill of health.
    unknown = diagnose(base, str(uuid.uuid4()), [])
    check("unknown id: 404", unknown[0] == 404,
          f"status {unknown[0]}, body {str(unknown[1])[:200]}")

    print()
    if failures:
        print(f"FAILED: {len(failures)} check(s): {', '.join(failures)}")
        return 1
    print("All smoke checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())