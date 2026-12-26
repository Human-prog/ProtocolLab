import { useSimulationStore } from "@/store/simulationStore";

export function I2cConfigPanel() {
  const {
    protocol,
    i2cClockFrequency,
    i2cAddress,
    i2cDirection,
    i2cDataBytes,
    i2cNumBytesToRead,
    setI2cClockFrequency,
    setI2cAddress,
    setI2cDirection,
    setI2cDataBytes,
    setI2cNumBytesToRead,
    loading,
    error,
    simulateI2c,
  } = useSimulationStore();

  if (protocol !== "i2c") return null;

  const dataBytesStr = i2cDataBytes.join(", ");

  return (
    <form onSubmit={(e) => { e.preventDefault(); simulateI2c(); }} className="panel grid gap-3">
      <h2 className="text-sm font-semibold text-neutral-200 mb-1">I²C Configuration</h2>
      <div className="grid gap-3">
        <div>
          <label className="label">Clock frequency (Hz)</label>
          <input
            type="number"
            className="input"
            value={i2cClockFrequency}
            onChange={(e) => setI2cClockFrequency(Number(e.target.value))}
          />
        </div>
        <div>
          <label className="label">Slave address (7-bit)</label>
          <input
            type="number"
            className="input"
            value={i2cAddress}
            onChange={(e) => setI2cAddress(Number(e.target.value))}
          />
        </div>
        <div>
          <label className="label">Direction</label>
          <select
            className="select"
            value={i2cDirection}
            onChange={(e) => setI2cDirection(e.target.value as "read" | "write")}
          >
            <option value="write">Write (master → slave)</option>
            <option value="read">Read (master ← slave)</option>
          </select>
        </div>
        <div>
          <label className="label">Data bytes (comma-separated, e.g. 0x42, 0x43)</label>
          <input
            className="input font-mono text-sm"
            value={dataBytesStr}
            onChange={(e) => {
              const raw = e.target.value;
              try {
                const bytes = raw
                  .split(",")
                  .map((s) => s.trim())
                  .filter(Boolean)
                  .map((s) => parseInt(s, 0));
                if (bytes.every((b) => !isNaN(b) && b >= 0 && b <= 255)) {
                  setI2cDataBytes(bytes);
                }
              } catch {
                // ignore invalid input until user fixes it
              }
            }}
          />
        </div>
        {i2cDirection === "read" && (
          <div>
            <label className="label">Bytes to read</label>
            <input
              type="number"
              className="input"
              value={i2cNumBytesToRead}
              onChange={(e) => setI2cNumBytesToRead(Number(e.target.value))}
            />
          </div>
        )}
      </div>
      <button type="submit" className="btn-primary w-full" disabled={loading}>
        {loading ? "Simulating…" : "Simulate I²C"}
      </button>
      {error && (
        <div className="panel border-red-500/30 bg-red-500/10 p-3 rounded-lg text-sm text-red-400">
          {error}
        </div>
      )}
    </form>
  );
}
