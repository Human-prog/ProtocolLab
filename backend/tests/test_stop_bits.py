"""Regression tests for the UART stop-bit contract.

MVP supports 1 and 2 stop bits. 1.5 must be rejected at the API boundary
instead of being silently approximated, because the bit-level engine has no
fractional bit position.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _payload(stop_bits):
    return {
        "protocol": "uart",
        "payload": "A",
        "payloadFormat": "text",
        "sender": {
            "label": "TX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": stop_bits,
        },
        "receiver": {
            "label": "RX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": stop_bits,
        },
    }


@pytest.mark.parametrize("stop_bits", [1, 2])
def test_supported_stop_bits_are_accepted(stop_bits):
    response = client.post("/api/v1/uart/simulate", json=_payload(stop_bits))
    assert response.status_code == 200, response.text
    assert len(response.json()["events"]) > 0


@pytest.mark.parametrize("stop_bits", [1.5, 0, 3])
def test_unsupported_stop_bits_are_rejected(stop_bits):
    response = client.post("/api/v1/uart/simulate", json=_payload(stop_bits))
    # The route validates stop bits explicitly and returns 400 (not 422).
    assert response.status_code == 400, response.text