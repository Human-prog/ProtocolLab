import type { UartSimulateResponse } from "@/api/client";

export function DecodingPanel({ simulation }: { simulation: UartSimulateResponse }) {
  const { decoded, timing, frames } = simulation;

  return (
    <div className="grid gap-3 text-xs">
      <div className="bg-neutral-900/50 border border-neutral-700 rounded p-3">
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Original payload</span>
          <span className="font-mono text-neutral-200">{decoded.original}</span>
        </div>
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Hexadecimal</span>
          <span className="font-mono text-accent-400">{decoded.hex}</span>
        </div>
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">ASCII</span>
          <span className="font-mono text-neutral-200">{decoded.ascii}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-neutral-500">Binary</span>
          <span className="font-mono text-neutral-400">{decoded.binary}</span>
        </div>
        <div className="flex justify-between mt-2">
          <span className="text-neutral-500 text-[10px]">Byte count</span>
          <span className="font-mono text-neutral-300 text-[10px]">{decoded.byteCount}</span>
        </div>
      </div>
      <div className="bg-neutral-900/50 border border-neutral-700 rounded p-3">
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Bit duration</span>
          <span className="font-mono text-neutral-200">{timing.bitDuration.toFixed(6)} s</span>
        </div>
        <div className="flex justify-between mb-1">
          <span className="text-neutral-500">Baud rate</span>
          <span className="font-mono text-neutral-200">{timing.baudRate}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-neutral-500">Total duration</span>
          <span className="font-mono text-neutral-200">{timing.totalDuration.toFixed(6)} s</span>
        </div>
      </div>
      <div className="bg-neutral-900/50 border border-neutral-700 rounded p-3">
        <div className="text-neutral-500 text-[10px] mb-1">Frames ({frames.length})</div>
        {frames.map((f: any, i: number) => (
          <div key={i} className="flex items-center gap-2 text-[10px] mb-1">
            <span className="w-4 text-center">{i}</span>
            <span className="font-mono text-neutral-300 flex-1">Start:{f.startBit ? "low" : "high"}</span>
            <span className="font-mono text-neutral-300">Data:{f.dataBits.map((b: boolean) => (b ? 1 : 0)).join("")}</span>
            <span className={`w-8 text-center rounded ${f.isValid ? "bg-accent-500/20 text-accent-400" : "bg-red-500/20 text-red-400"}`}>
              {f.isValid ? "✓" : "✗"}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
