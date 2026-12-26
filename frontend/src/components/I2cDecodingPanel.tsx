export function I2cDecodingPanel({ simulation }: { simulation: any }) {
  const { decoded, timing, transactions } = simulation;

  return (
    <div className="grid gap-3 text-xs">
      <div className="bg-neutral-900/50 border border-neutral-700 rounded p-3">
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Direction</span>
          <span className="font-mono text-neutral-200">{decoded.readWrite}</span>
        </div>
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Slave address</span>
          <span className="font-mono text-accent-400">
            0x{decoded.addressHex} ({decoded.addressBinary})
          </span>
        </div>
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Data (hex)</span>
          <span className="font-mono text-accent-400">{decoded.dataHex}</span>
        </div>
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Data (ASCII)</span>
          <span className="font-mono text-neutral-200">{decoded.dataAscii}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-neutral-500">Data (binary)</span>
          <span className="font-mono text-neutral-400">{decoded.dataBinary}</span>
        </div>
        <div className="flex justify-between mt-2">
          <span className="text-neutral-500 text-[10px]">Byte count</span>
          <span className="font-mono text-neutral-300 text-[10px]">{decoded.byteCount}</span>
        </div>
      </div>
      <div className="bg-neutral-900/50 border border-neutral-700 rounded p-3">
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Clock frequency</span>
          <span className="font-mono text-neutral-200">{timing.clockFrequency} Hz</span>
        </div>
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Clock period</span>
          <span className="font-mono text-neutral-200">{timing.clockPeriod.toFixed(6)} s</span>
        </div>
        <div className="flex justify-between">
          <span className="text-neutral-500">Total duration</span>
          <span className="font-mono text-neutral-200">{timing.totalDuration.toFixed(6)} s</span>
        </div>
      </div>
      <div className="bg-neutral-900/50 border border-neutral-700 rounded p-3">
        <div className="text-neutral-500 text-[10px] mb-1">Transaction ({transactions.length})</div>
        {transactions.map((t: any, i: number) => (
          <div key={i} className="text-[10px] text-neutral-300 mb-1">
            <div className="flex gap-2 mb-0.5">
              <span className="w-4 text-center">{i}</span>
              <span className="font-mono flex-1">START:{t.startBit ? "yes" : "no"}</span>
              <span className="font-mono">Addr:0x{t.addressBits.map((b: boolean) => (b ? 1 : 0)).join("")}</span>
              <span className="font-mono">R/W:{t.readWriteBit ? "R" : "W"}</span>
              <span className="font-mono">Ack:{t.addressAck ? "NACK" : "ACK"}</span>
            </div>
            <div className="flex gap-2 font-mono">
              <span className="text-neutral-500">Data:</span>
              {t.dataBytes.map((byte: boolean[], bi: number) => (
                <span key={bi} className="mr-1">
                  {byte.map((b) => (b ? 1 : 0)).join("")}
                  {t.dataAcks[bi] ? " [NACK]" : " [ACK]"}
                </span>
              ))}
            </div>
            <div className={`w-8 text-center rounded mt-0.5 ${t.isValid ? "bg-accent-500/20 text-accent-400" : "bg-red-500/20 text-red-400"}`}>
              {t.isValid ? "✓ valid" : "✗ invalid"}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
