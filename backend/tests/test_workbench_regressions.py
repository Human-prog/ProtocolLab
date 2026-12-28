import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def simulate(protocol, config):
    response = client.post(f'/api/v1/{protocol}/simulate', json=config)
    assert response.status_code == 200, response.text
    return response.json()

def diagnose(protocol, run):
    response = client.post(f'/api/v1/{protocol}/diagnose', json={'simulationId': run['simulationId']})
    assert response.status_code == 200
    return [item['diagnosticId'] for item in response.json()['diagnostics']]

def fault(protocol, run, kind):
    response = client.post(f'/api/v1/{protocol}/fault', json={'simulationId': run['simulationId'], 'faultType': kind})
    assert response.status_code == 200, response.text
    return response.json()

@pytest.mark.parametrize('parity', ['even', 'odd', 'mark', 'space'])
@pytest.mark.parametrize('bits', [5, 6, 7, 8])
def test_uart_parity_clean_and_corrupt(parity, bits):
    side = dict(label='TX', baudRate=9600, dataBits=bits, stopBits=1, parity=parity)
    run = simulate('uart', dict(payload='Hi', sender=side, receiver={**side, 'label': 'RX'}))
    assert diagnose('uart', run) == []
    assert 'UART-PARITY-ERROR' in diagnose('uart', fault('uart', run, 'parityError'))
    assert 'UART-STOP-MISSING' in diagnose('uart', fault('uart', run, 'missingStopBit'))
    corrupt = fault('uart', run, 'dataBitCorrupt')
    assert corrupt['decoded']['hex'] != run['decoded']['hex']

@pytest.mark.parametrize('mode', range(4))
@pytest.mark.parametrize('order', ['msb', 'lsb'])
def test_spi_valid_modes_and_observed_decoding(mode, order):
    run = simulate('spi', {'config': dict(cpol=mode >= 2, cpha=bool(mode % 2), bitOrder=order, dataBytes=[72, 105])})
    assert diagnose('spi', run) == []
    assert run['decoded']['mosiHex'] == '48 69'
    assert run['timing']['totalDuration'] == max(e['timestamp'] for e in run['events'])
    assert fault('spi', run, 'mosiStuckLow')['decoded']['mosiHex'] == '00 00'
    for kind, rule in [('cpolMismatch', 'SPI-CPOL-MISMATCH'), ('cphaMismatch', 'SPI-CPHA-MISMATCH')]:
        assert rule in diagnose('spi', fault('spi', run, kind))

def test_i2c_stuck_clock_and_data():
    run = simulate('i2c', {'config': dict(address=72, dataBytes=[72, 105])})
    assert 'I2C-SCL-STUCK-LOW' in diagnose('i2c', fault('i2c', run, 'sclStuckLow'))
    assert fault('i2c', run, 'sdaStuckLow')['decoded']['dataHex'] == '00 00'
