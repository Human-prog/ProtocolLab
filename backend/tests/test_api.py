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


def test_diagnose_detects_baud_mismatch_via_api():
    """Config-level diagnostics (baud mismatch) must fire via the API."""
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
            "baudRate": 115200,  # mismatch
            "dataBits": 8,
            "parity": "none",
            "stopBits": 1,
        },
    }
    sim_resp = client.post("/api/v1/uart/simulate", json=sim_payload)
    assert sim_resp.status_code == 200, sim_resp.text
    sim_id = sim_resp.json()["simulationId"]

    diag_payload = {
        "simulationId": sim_id,
        "events": sim_resp.json()["events"],
    }
    response = client.post("/api/v1/uart/diagnose", json=diag_payload)
    assert response.status_code == 200, response.text
    data = response.json()
    ids = [d["diagnosticId"] for d in data["diagnostics"]]
    assert "UART-BAUD-MISMATCH" in ids, f"Expected UART-BAUD-MISMATCH in {ids}"
    mismatch = [d for d in data["diagnostics"] if d["diagnosticId"] == "UART-BAUD-MISMATCH"][0]
    assert mismatch["severity"] == "confirmed"
    assert mismatch["rootCause"] is not None


def test_diagnose_unknown_id_returns_404():
    """Diagnosing a simulation that was never stored must return 404, not a clean bill of health."""
    response = client.post(
        "/api/v1/uart/diagnose",
        json={"simulationId": "00000000-0000-0000-0000-000000000000", "events": []},
    )
    assert response.status_code == 404


def test_diagnose_without_events_uses_stored_record():
    """A valid simulation id with no events supplied must still diagnose from the server's stored record."""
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
    assert sim_resp.status_code == 200
    sim_id = sim_resp.json()["simulationId"]

    # No events key at all — server must use its own stored record
    response = client.post("/api/v1/uart/diagnose", json={"simulationId": sim_id})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["simulationId"] == sim_id
    assert "diagnostics" in data


def test_diagnose_ignores_mismatched_client_events():
    """Wrong events for a valid id must not change the diagnosis (server-only evidence)."""
    fault_payload = {
        "protocol": "uart",
        "payload": "A",
        "payloadFormat": "text",
        "sender": {"label": "TX", "baudRate": 9600, "dataBits": 8, "parity": "none", "stopBits": 1},
        "receiver": {"label": "RX", "baudRate": 115200, "dataBits": 8, "parity": "none", "stopBits": 1},
    }
    fault_resp = client.post("/api/v1/uart/simulate", json=fault_payload)
    assert fault_resp.status_code == 200, fault_resp.text
    sim_id = fault_resp.json()["simulationId"]

    clean_payload = {
        "protocol": "uart",
        "payload": "A",
        "payloadFormat": "text",
        "sender": {"label": "TX", "baudRate": 9600, "dataBits": 8, "parity": "none", "stopBits": 1},
        "receiver": {"label": "RX", "baudRate": 9600, "dataBits": 8, "parity": "none", "stopBits": 1},
    }
    clean_resp = client.post("/api/v1/uart/simulate", json=clean_payload)
    assert clean_resp.status_code == 200, clean_resp.text
    clean_events = clean_resp.json()["events"]

    baseline = client.post("/api/v1/uart/diagnose", json={"simulationId": sim_id})
    assert baseline.status_code == 200, baseline.text
    baseline_diag = baseline.json()["diagnostics"]
    assert any(d["diagnosticId"] == "UART-BAUD-MISMATCH" for d in baseline_diag)

    poisoned = client.post(
        "/api/v1/uart/diagnose",
        json={"simulationId": sim_id, "events": clean_events},
    )
    assert poisoned.status_code == 200, poisoned.text
    poisoned_diag = poisoned.json()["diagnostics"]
    assert poisoned_diag == baseline_diag, (
        "client-supplied events changed the diagnosis: "
        f"{poisoned_diag} != {baseline_diag}"
    )


# ---------------------------------------------------------------------------
# I²C API tests
# ---------------------------------------------------------------------------

def test_simulate_i2c_valid():
    payload = {
        "protocol": "i2c",
        "config": {
            "clockFrequency": 100000,
            "address": 0x50,
            "direction": "write",
            "dataBytes": [0x42, 0x43],
        },
    }
    response = client.post("/api/v1/i2c/simulate", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["protocol"] == "i2c"
    assert "simulationId" in data
    assert len(data["events"]) > 0
    assert len(data["transactions"]) == 1
    assert data["transactions"][0]["isValid"] is True
    assert data["decoded"]["address"] == 0x50
    assert data["decoded"]["readWrite"] == "W"
    assert "clockPeriod" in data["timing"]


def test_simulate_i2c_read():
    payload = {
        "protocol": "i2c",
        "config": {
            "clockFrequency": 100000,
            "address": 0x50,
            "direction": "read",
            "numBytesToRead": 2,
        },
    }
    response = client.post("/api/v1/i2c/simulate", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["decoded"]["readWrite"] == "R"
    assert data["decoded"]["byteCount"] == 2


def test_simulate_i2c_invalid_address():
    payload = {
        "protocol": "i2c",
        "config": {
            "clockFrequency": 100000,
            "address": 200,  # out of range
            "direction": "write",
            "dataBytes": [0x42],
        },
    }
    response = client.post("/api/v1/i2c/simulate", json=payload)
    assert response.status_code == 400


def test_simulate_i2c_invalid_frequency():
    payload = {
        "protocol": "i2c",
        "config": {
            "clockFrequency": 0,  # invalid
            "address": 0x50,
            "direction": "write",
            "dataBytes": [0x42],
        },
    }
    response = client.post("/api/v1/i2c/simulate", json=payload)
    assert response.status_code == 400


def test_i2c_fault_endpoint_preserves_original():
    sim_payload = {
        "protocol": "i2c",
        "config": {
            "clockFrequency": 100000,
            "address": 0x50,
            "direction": "write",
            "dataBytes": [0x42],
        },
    }
    sim_resp = client.post("/api/v1/i2c/simulate", json=sim_payload)
    sim_id = sim_resp.json()["simulationId"]
    original_stop_count = sum(
        1 for e in sim_resp.json()["events"] if e["eventType"] == "stopCondition"
    )

    fault_payload = {
        "simulationId": sim_id,
        "faultType": "stopMissing",
        "faultConfig": {},
    }
    response = client.post("/api/v1/i2c/fault", json=fault_payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["appliedFault"] is not None
    assert data["appliedFault"]["faultType"] == "stopMissing"
    # New simulation id (original preserved)
    assert data["simulationId"] != sim_id
    # Original preserved: still has stop condition
    assert original_stop_count > 0
    # Faulty: no stop condition
    faulty_stop_count = sum(
        1 for e in data["events"] if e["eventType"] == "stopCondition"
    )
    assert faulty_stop_count == 0


def test_i2c_diagnose_endpoint():
    sim_payload = {
        "protocol": "i2c",
        "config": {
            "clockFrequency": 100000,
            "address": 0x50,
            "direction": "write",
            "dataBytes": [0x42],
        },
    }
    sim_resp = client.post("/api/v1/i2c/simulate", json=sim_payload)
    sim_id = sim_resp.json()["simulationId"]

    diag_payload = {
        "simulationId": sim_id,
        "events": sim_resp.json()["events"],
    }
    response = client.post("/api/v1/i2c/diagnose", json=diag_payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["simulationId"] == sim_id
    assert "diagnostics" in data


def test_i2c_diagnose_detects_stop_missing_via_api():
    """Config-level I²C diagnostics (stop missing) must fire via the API."""
    sim_payload = {
        "protocol": "i2c",
        "config": {
            "clockFrequency": 100000,
            "address": 0x50,
            "direction": "write",
            "dataBytes": [0x42],
        },
    }
    sim_resp = client.post("/api/v1/i2c/simulate", json=sim_payload)
    sim_id = sim_resp.json()["simulationId"]

    # Inject stopMissing fault
    fault_payload = {
        "simulationId": sim_id,
        "faultType": "stopMissing",
        "faultConfig": {},
    }
    fault_resp = client.post("/api/v1/i2c/fault", json=fault_payload)
    faulty_id = fault_resp.json()["simulationId"]

    diag_payload = {
        "simulationId": faulty_id,
        "events": fault_resp.json()["events"],
    }
    response = client.post("/api/v1/i2c/diagnose", json=diag_payload)
    assert response.status_code == 200, response.text
    data = response.json()
    ids = [d["diagnosticId"] for d in data["diagnostics"]]
    assert "I2C-STOP-MISSING" in ids, f"Expected I2C-STOP-MISSING in {ids}"


# ---------------------------------------------------------------------------
# SPI API tests
# ---------------------------------------------------------------------------

def test_simulate_spi_valid():
    payload = {
        "protocol": "spi",
        "config": {
            "clockFrequency": 1000000,
            "cpol": False,
            "cpha": False,
            "bitOrder": "msb",
            "chipSelect": True,
            "dataBytes": [0x42, 0x43],
        },
    }
    response = client.post("/api/v1/spi/simulate", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["protocol"] == "spi"
    assert "simulationId" in data
    assert len(data["events"]) > 0
    assert len(data["transactions"]) == 1
    assert data["transactions"][0]["isValid"] is True
    assert data["decoded"]["mosiHex"] == "42 43"
    assert data["decoded"]["byteCount"] == 2
    assert "clockPeriod" in data["timing"]


def test_simulate_spi_mode3():
    payload = {
        "protocol": "spi",
        "config": {
            "clockFrequency": 1000000,
            "cpol": True,
            "cpha": True,
            "bitOrder": "msb",
            "chipSelect": True,
            "dataBytes": [0x42],
        },
    }
    response = client.post("/api/v1/spi/simulate", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["decoded"]["cpol"] is True
    assert data["decoded"]["cpha"] is True
    assert data["decoded"]["mode"] == 3


def test_simulate_spi_lsb_first():
    payload = {
        "protocol": "spi",
        "config": {
            "clockFrequency": 1000000,
            "cpol": False,
            "cpha": False,
            "bitOrder": "lsb",
            "chipSelect": True,
            "dataBytes": [0x01],
        },
    }
    response = client.post("/api/v1/spi/simulate", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["decoded"]["bitOrder"] == "lsb"


def test_simulate_spi_invalid_frequency():
    payload = {
        "protocol": "spi",
        "config": {
            "clockFrequency": 0,  # invalid
            "cpol": False,
            "cpha": False,
            "bitOrder": "msb",
            "chipSelect": True,
            "dataBytes": [0x42],
        },
    }
    response = client.post("/api/v1/spi/simulate", json=payload)
    assert response.status_code == 400


def test_spi_fault_endpoint_preserves_original():
    sim_payload = {
        "protocol": "spi",
        "config": {
            "clockFrequency": 1000000,
            "cpol": False,
            "cpha": False,
            "bitOrder": "msb",
            "chipSelect": True,
            "dataBytes": [0x42],
        },
    }
    sim_resp = client.post("/api/v1/spi/simulate", json=sim_payload)
    sim_id = sim_resp.json()["simulationId"]
    original_mosi_high = sum(
        1 for e in sim_resp.json()["events"]
        if e["signalName"] == "MOSI" and e["eventType"] == "dataBit" and e["signalValue"]
    )

    fault_payload = {
        "simulationId": sim_id,
        "faultType": "mosiStuckLow",
        "faultConfig": {},
    }
    response = client.post("/api/v1/spi/fault", json=fault_payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["appliedFault"] is not None
    assert data["appliedFault"]["faultType"] == "mosiStuckLow"
    # New simulation id (original preserved)
    assert data["simulationId"] != sim_id
    # Original preserved: still has MOSI high bits
    assert original_mosi_high > 0
    # Faulty: no MOSI high bits
    faulty_mosi_high = sum(
        1 for e in data["events"]
        if e["signalName"] == "MOSI" and e["eventType"] == "dataBit" and e["signalValue"]
    )
    assert faulty_mosi_high == 0


def test_spi_diagnose_endpoint():
    sim_payload = {
        "protocol": "spi",
        "config": {
            "clockFrequency": 1000000,
            "cpol": False,
            "cpha": False,
            "bitOrder": "msb",
            "chipSelect": True,
            "dataBytes": [0x42],
        },
    }
    sim_resp = client.post("/api/v1/spi/simulate", json=sim_payload)
    sim_id = sim_resp.json()["simulationId"]

    diag_payload = {
        "simulationId": sim_id,
        "events": sim_resp.json()["events"],
    }
    response = client.post("/api/v1/spi/diagnose", json=diag_payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["simulationId"] == sim_id
    assert "diagnostics" in data


def test_spi_diagnose_detects_cpol_mismatch_via_api():
    """Config-level SPI diagnostics (CPOL mismatch) must fire via the API."""
    sim_payload = {
        "protocol": "spi",
        "config": {
            "clockFrequency": 1000000,
            "cpol": True,  # idle high - potential mismatch
            "cpha": False,
            "bitOrder": "msb",
            "chipSelect": True,
            "dataBytes": [0x42],
        },
    }
    sim_resp = client.post("/api/v1/spi/simulate", json=sim_payload)
    sim_id = sim_resp.json()["simulationId"]

    diag_payload = {
        "simulationId": sim_id,
        "events": sim_resp.json()["events"],
    }
    response = client.post("/api/v1/spi/diagnose", json=diag_payload)
    assert response.status_code == 200, response.text
    data = response.json()
    ids = [d["diagnosticId"] for d in data["diagnostics"]]
    assert "SPI-CPOL-MISMATCH" not in ids, f"Valid idle-high mode must not be diagnosed as a mismatch: {ids}"
