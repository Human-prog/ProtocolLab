"""API integration tests for the FastAPI routes."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_api_health_prefix():
    # /api/v1/health is mounted via the router prefix; expect 200
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_simulate_uart_valid():
    payload = {
        "protocol": "uart",
        "payload": "Hi",
        "payloadFormat": "text",
        "sender": {
            "label": "TX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
        "receiver": {
            "label": "RX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
    }
    response = client.post("/api/v1/uart/simulate", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["protocol"] == "uart"
    assert "simulationId" in data
    assert len(data["events"]) > 0
    assert len(data["frames"]) == 2
    assert data["decoded"]["byteCount"] == 2
    assert "bitDuration" in data["timing"]


def test_simulate_uart_invalid_baud():
    payload = {
        "protocol": "uart",
        "payload": "Hi",
        "payloadFormat": "text",
        "sender": {
            "label": "TX",
            "baudRate": 0,  # invalid
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
        "receiver": {
            "label": "RX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
    }
    response = client.post("/api/v1/uart/simulate", json=payload)
    assert response.status_code == 400


def test_simulate_uart_invalid_data_bits():
    payload = {
        "protocol": "uart",
        "payload": "Hi",
        "payloadFormat": "text",
        "sender": {
            "label": "TX",
            "baudRate": 9600,
            "dataBits": 9,  # invalid
            "parity": "none",
            "stopBits": 1,
        },
        "receiver": {
            "label": "RX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
    }
    response = client.post("/api/v1/uart/simulate", json=payload)
    assert response.status_code == 400


def test_diagnose_endpoint():
    # First simulate
    sim_payload = {
        "protocol": "uart",
        "payload": "A",
        "payloadFormat": "text",
        "sender": {
            "label": "TX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
        "receiver": {
            "label": "RX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
    }
    sim_resp = client.post("/api/v1/uart/simulate", json=sim_payload)
    sim_data = sim_resp.json()
    sim_id = sim_data["simulationId"]

    diag_payload = {
        "simulationId": sim_id,
        "events": sim_data["events"],
    }
    response = client.post("/api/v1/uart/diagnose", json=diag_payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["simulationId"] == sim_id
    assert "diagnostics" in data


def test_fault_endpoint_preserves_original():
    sim_payload = {
        "protocol": "uart",
        "payload": "A",
        "payloadFormat": "text",
        "sender": {
            "label": "TX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
        "receiver": {
            "label": "RX",
            "baudRate": 9600,
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
    }
    sim_resp = client.post("/api/v1/uart/simulate", json=sim_payload)
    sim_id = sim_resp.json()["simulationId"]

    fault_payload = {
        "simulationId": sim_id,
        "faultType": "stopBitLow",
        "faultConfig": {},
    }
    response = client.post("/api/v1/uart/fault", json=fault_payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["appliedFault"] is not None
    assert data["appliedFault"]["faultType"] == "stopBitLow"
    # New simulation id (original preserved)
    assert data["simulationId"] != sim_id
