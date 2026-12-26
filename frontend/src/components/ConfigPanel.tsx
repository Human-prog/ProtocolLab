import { useSimulationStore } from "@/store/simulationStore";

export function ConfigPanel() {
  const {
    payload,
    payloadFormat,
    baudRate,
    dataBits,
    parity,
    stopBits,
    configureReceiverSeparately,
    receiverBaudRate,
    receiverDataBits,
    receiverParity,
    receiverStopBits,
    loading,
    error,
    simulate,
    setPayload,
    setPayloadFormat,
    setBaudRate,
    setDataBits,
    setParity,
    setStopBits,
    setConfigureReceiverSeparately,
    setReceiverBaudRate,
    setReceiverDataBits,
    setReceiverParity,
    setReceiverStopBits,
  } = useSimulationStore();

  const STOP_BITS_OPTIONS = [1, 2] as const;

  return (
    <form onSubmit={(e) => { e.preventDefault(); simulate(); }} className="panel grid gap-3">
      <h2 className="text-sm font-semibold text-neutral-200 mb-1">UART Configuration</h2>
      <div className="grid gap-3">
        <div>
          <label className="label">Payload format</label>
          <select className="select" value={payloadFormat} onChange={(e) => setPayloadFormat(e.target.value as any)}>
            <option value="text">Text</option>
            <option value="ascii">ASCII</option>
            <option value="binary">Binary</option>
            <option value="hex">Hexadecimal</option>
          </select>
        </div>
        <div>
          <label className="label">Baud rate</label>
          <input
            type="number"
            className="input"
            value={baudRate}
            onChange={(e) => setBaudRate(Number(e.target.value))}
          />
        </div>
        <div>
          <label className="label">Data bits</label>
          <select
            className="select"
            value={dataBits}
            onChange={(e) => setDataBits(Number(e.target.value) as 8 | 7 | 6 | 5)}
          >
            <option value={8}>8</option>
            <option value={7}>7</option>
            <option value={6}>6</option>
            <option value={5}>5</option>
          </select>
        </div>
        <div>
          <label className="label">Parity</label>
          <select className="select" value={parity} onChange={(e) => setParity(e.target.value as any)}>
            <option value="none">None</option>
            <option value="even">Even</option>
            <option value="odd">Odd</option>
            <option value="mark">Mark</option>
            <option value="space">Space</option>
          </select>
        </div>
        <div>
          <label className="label">Stop bits</label>
          <select
            className="select"
            value={stopBits}
            onChange={(e) => {
              const next = STOP_BITS_OPTIONS.find((v) => v === Number(e.target.value));
              if (next !== undefined) setStopBits(next);
            }}
          >
            {STOP_BITS_OPTIONS.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={configureReceiverSeparately}
            onChange={(e) => setConfigureReceiverSeparately(e.target.checked)}
            className="rounded bg-neutral-700 border-neutral-600 text-accent-500 focus:ring-accent-500"
          />
          <label className="text-xs text-neutral-300 cursor-pointer">Configure receiver separately</label>
        </div>
        {configureReceiverSeparately && (
          <div className="grid grid-cols-2 gap-3 border-t border-neutral-700 pt-3">
            <div>
              <label className="label">Receiver baud rate</label>
              <input
                type="number"
                className="input"
                value={receiverBaudRate}
                onChange={(e) => setReceiverBaudRate(Number(e.target.value))}
              />
            </div>
            <div>
              <label className="label">Receiver data bits</label>
              <select
                className="select"
                value={receiverDataBits}
                onChange={(e) => setReceiverDataBits(Number(e.target.value) as 8 | 7 | 6 | 5)}
              >
                <option value={8}>8</option>
                <option value={7}>7</option>
                <option value={6}>6</option>
                <option value={5}>5</option>
              </select>
            </div>
            <div>
              <label className="label">Receiver parity</label>
              <select className="select" value={receiverParity} onChange={(e) => setReceiverParity(e.target.value as any)}>
                <option value="none">None</option>
                <option value="even">Even</option>
                <option value="odd">Odd</option>
                <option value="mark">Mark</option>
                <option value="space">Space</option>
              </select>
            </div>
            <div>
              <label className="label">Receiver stop bits</label>
              <select
                className="select"
                value={receiverStopBits}
                onChange={(e) => {
                  const next = STOP_BITS_OPTIONS.find((v) => v === Number(e.target.value));
                  if (next !== undefined) setReceiverStopBits(next);
                }}
              >
                {STOP_BITS_OPTIONS.map((v) => (
                  <option key={v} value={v}>
                    {v}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}
        <div>
          <label className="label">Payload (text)</label>
          <textarea
            className="input h-24 font-mono text-sm"
            value={payload}
            onChange={(e) => setPayload(e.target.value)}
          />
        </div>
      </div>
      <button type="submit" className="btn-primary w-full" disabled={loading}>
        {loading ? "Simulating…" : "Simulate"}
      </button>
      {error && (
        <div className="panel border-red-500/30 bg-red-500/10 p-3 rounded-lg text-sm text-red-400">
          {error}
        </div>
      )}
    </form>
  );
}
