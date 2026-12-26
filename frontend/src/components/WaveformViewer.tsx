import { useEffect, useRef, useCallback } from "react";
import type { SimulationEvent } from "@/types/events";
import { useSimulationStore } from "@/store/simulationStore";

interface WaveformProps {
  events: SimulationEvent[];
  width?: number;
  height?: number;
  bitDuration?: number;
}

/**
 * Interactive SVG waveform viewer driven by real simulation events.
 *
 * Features:
 * - Digital high/low states with correct transitions
 * - Time axis with bit boundaries
 * - Start/stop markers and bit labels
 * - Zooming and horizontal navigation
 * - Selected-bit inspection (index, value, signal state, frame field, time)
 * - Current playback position + step-by-step playback
 */
export function WaveformViewer({
  events,
  width = 700,
  height = 220,
  bitDuration: propBitDuration,
}: WaveformProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const {
    zoom,
    scrollX,
    selectedEventId,
    setZoom,
    setScrollX,
    selectEvent,
    playbackPosition,
    isPlaying,
    setPlaybackPosition,
    setIsPlaying,
    setStepIndex,
    stepIndex,
  } = useSimulationStore();

  // Compute the time extent from events
  const maxTime =
    events.length > 0 ? Math.max(...events.map((e) => e.timestamp)) : 0;
  // Use the provided bit duration from simulation timing; fall back to
  // deriving it from consecutive data-bit events if not provided.
  const derivedBitDuration =
    events.length > 1
      ? events[events.length - 1].timestamp /
        Math.max(1, events.length - 1)
      : 0.0001;
  const bitDuration = propBitDuration ?? derivedBitDuration;

  // Unique signals (vertical lanes)
  const signals = Array.from(new Set(events.map((e) => e.signalName)));

  // Pixel conversion: simulated time -> x pixel
  const timeToX = (t: number) => t * zoom * 1000 - scrollX;

  // Zoom / pan handlers
  const onWheel = useCallback(
    (e: React.WheelEvent<HTMLDivElement>) => {
      e.preventDefault();
      const svg = svgRef.current;
      if (!svg) return;
      const rect = svg.getBoundingClientRect();
      const mouseX = e.clientX - rect.left;
      const oldZoom = zoom;
      const delta = -e.deltaY * 0.001;
      let newZoom = Math.min(Math.max(zoom * (1 + delta), 50), 2000);
      // Zoom toward mouse pointer: adjust scrollX so the point under the mouse stays fixed
      const timeUnderMouse = (mouseX + scrollX) / (oldZoom * 1000);
      const newScrollX = timeUnderMouse * newZoom * 1000 - mouseX;
      setZoom(newZoom);
      setScrollX(Math.max(0, newScrollX));
    },
    [zoom, scrollX, setZoom, setScrollX]
  );

  // Playback tick
  useEffect(() => {
    if (!isPlaying || events.length === 0) return;
    const interval = setInterval(() => {
      setStepIndex((stepIndex + 1) % events.length);
      setPlaybackPosition(
        events[(stepIndex + 1) % events.length]?.timestamp ?? null
      );
    }, 300);
    return () => clearInterval(interval);
  }, [isPlaying, events, stepIndex, setPlaybackPosition, setStepIndex]);

  const canvasWidth = Math.max(width, maxTime * zoom * 1000 + 200);

  // Build a timestamp → bit label map from events (D0, D1, P, S)
  const bitLabels = new Map<number, string>();
  events.forEach((e) => {
    let label: string | null = null;
    if (e.eventType === "startBit") label = "S";
    else if (e.eventType === "dataBit" && e.bitIndex != null)
      label = `D${e.bitIndex - 1}`;
    else if (e.eventType === "parityBit") label = "P";
    else if (e.eventType === "stopBit") label = "S";
    if (label) bitLabels.set(e.timestamp, label);
  });

  return (
    <div
      className="flex flex-col h-full min-h-0 relative bg-neutral-900/50 rounded border border-neutral-700 overflow-hidden"
      onWheel={onWheel}
    >
      {/* Controls */}
      <div className="flex items-center gap-3 px-3 py-2 bg-neutral-800/50 border-b border-neutral-700 text-xs">
        <span className="text-neutral-400">Zoom</span>
        <input
          type="range"
          min="50"
          max="2000"
          step="50"
          value={zoom}
          onChange={(e) => setZoom(Number(e.target.value))}
          className="w-24 accent-accent-500"
        />
        <span className="text-neutral-400">{Math.round(zoom)} px/s</span>
        <button
          onClick={() => setScrollX(Math.max(0, scrollX - 50))}
          className="p-1 hover:bg-neutral-700 rounded text-neutral-400"
        >
          〈
        </button>
        <button
          onClick={() => setScrollX(scrollX + 50)}
          className="p-1 hover:bg-neutral-700 rounded text-neutral-400"
        >
          〉
        </button>
        <button
          onClick={() => setIsPlaying(!isPlaying)}
          className="px-2 py-1 border border-neutral-600 rounded text-neutral-300 hover:bg-neutral-700"
        >
          {isPlaying ? "Pause" : "Play"}
        </button>
        <button
          onClick={() => {
            setStepIndex(0);
            setPlaybackPosition(events[0]?.timestamp ?? null);
            setIsPlaying(false);
          }}
          className="px-2 py-1 border border-neutral-600 rounded text-neutral-300 hover:bg-neutral-700"
        >
          Step
        </button>
        <span className="ml-auto text-neutral-500">{events.length} events</span>
      </div>

      {/* Waveform canvas */}
      <div
        className="flex-1 min-h-0 overflow-auto relative"
        onScroll={(e) => setScrollX(e.currentTarget.scrollLeft)}
      >
        <svg
          ref={svgRef}
          className="w-full h-full block"
          width={canvasWidth}
          height={height + 30}
          viewBox={`0 0 ${canvasWidth} ${height + 30}`}
        >
          <defs>
            <marker
              id="arrow"
              markerWidth="8"
              markerHeight="8"
              refX="6"
              refY="3"
              orient="auto"
              stroke="#14b8a6"
            >
              <path
                d="M0,0 L0,6 L8,3 z"
                fill="none"
                stroke="#14b8a6"
                strokeWidth="1.5"
              />
            </marker>
          </defs>

          {/* Time axis */}
          <line
            x1={40}
            y1={height - 24}
            x2={canvasWidth}
            y2={height - 24}
            stroke="#475569"
            strokeWidth="1"
          />
          {Array.from(
            { length: Math.ceil(maxTime / bitDuration) + 1 },
            (_, i: number) => {
              const t = i * bitDuration;
              const x = timeToX(t);
              const isBitBoundary = i % 1 === 0;
              const bitLabel = bitLabels.get(t);
              return (
                <g key={i}>
                  <line
                    x1={x}
                    y1={height - 30}
                    x2={x}
                    y2={height - 24}
                    stroke="#475569"
                    strokeWidth={isBitBoundary ? 1.5 : 1}
                  />
                  {isBitBoundary && (
                    <g textAnchor="middle">
                      <text
                        x={x}
                        y={height - 8}
                        fontSize="9"
                        fill="#64748b"
                        dominantBaseline="alphabetic"
                      >
                        {t.toFixed(4)}
                      </text>
                      {bitLabel && (
                        <text
                          x={x}
                          y={height + 10}
                          fontSize="9"
                          fill="#14b8a6"
                          dominantBaseline="alphabetic"
                          fontWeight="600"
                        >
                          {bitLabel}
                        </text>
                      )}
                    </g>
                  )}
                </g>
              );
            }
          )}

          {/* Signals */}
          {signals.map((signal: string, laneIdx: number) => {
            const laneY = 30 + laneIdx * 40;
            const signalEvents = events.filter(
              (e) => e.signalName === signal
            );

            // Draw step line for this signal
            const points: number[] = [];
            let lastX = 40;
            let lastValue = false;
            signalEvents.forEach((e) => {
              const x = timeToX(e.timestamp);
              if (points.length === 0) {
                points.push(40, laneY + (lastValue ? 0 : 20));
                points.push(x, laneY + (lastValue ? 0 : 20));
              } else {
                points.push(x, laneY + (lastValue ? 0 : 20));
              }
              points.push(x, laneY + (e.signalValue ? 0 : 20));
              lastX = x;
              lastValue = e.signalValue;
            });
            points.push(lastX + 20, laneY + (lastValue ? 0 : 20));

            return (
              <g key={signal}>
                {/* Signal label */}
                <text
                  x={10}
                  y={laneY + 10}
                  fontSize="10"
                  fill="#94a3b8"
                  dominantBaseline="middle"
                >
                  {signal}
                </text>
                <polyline
                  points={points.join(" ")}
                  fill="none"
                  stroke="#14b8a6"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                {/* Event dots + labels */}
                {signalEvents.map((e) => {
                  const x = timeToX(e.timestamp);
                  const isSelected = selectedEventId === e.eventId;
                  const isPlayback =
                    playbackPosition !== null &&
                    Math.abs(e.timestamp - playbackPosition) <
                      bitDuration * 0.3;
                  return (
                    <g
                      key={e.eventId}
                      onClick={() => selectEvent(e.eventId)}
                      style={{ cursor: "pointer" }}
                    >
                      <circle
                        cx={x}
                        cy={laneY + (e.signalValue ? 0 : 20)}
                        r={isSelected || isPlayback ? 5 : 3}
                        fill={
                          isSelected
                            ? "#fbbf24"
                            : isPlayback
                            ? "#ef4444"
                            : "#14b8a6"
                        }
                        stroke={isSelected ? "#ffffff" : "none"}
                        strokeWidth={2}
                      />
                      {isSelected && (
                        <text
                          x={x + 8}
                          y={laneY + 5}
                          fontSize="9"
                          fill="#fbbf24"
                          dominantBaseline="middle"
                        >
                          bit {e.bitIndex ?? "—"} ·
                          {e.signalValue ? "HIGH" : "LOW"} ·
                          t={e.timestamp.toFixed(4)}s
                        </text>
                      )}
                    </g>
                  );
                })}
              </g>
            );
          })}

          {/* Playback position line */}
          {playbackPosition !== null && (
            <line
              x1={timeToX(playbackPosition)}
              y1={10}
              x2={timeToX(playbackPosition)}
              y2={height - 30}
              stroke="#fbbf24"
              strokeWidth="2"
              strokeDasharray="4 4"
              markerEnd="url(#arrow)"
            />
          )}
        </svg>
      </div>

      {/* Selected-bit detail panel */}
      {selectedEventId && events.length > 0 && (
        <div className="absolute bottom-0 left-0 right-0 bg-neutral-800 border-t border-neutral-700 p-3 z-10 max-h-40 overflow-y-auto">
          <div className="flex items-center gap-2 mb-1">
            <span className="font-mono text-xs text-accent-400">
              Selected event
            </span>
            <button
              onClick={() => selectEvent(null)}
              className="ml-auto text-xs text-neutral-500 hover:text-neutral-300 underline"
            >
              Deselect
            </button>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div>
              <span className="text-neutral-500 block">Event ID</span>
              <span className="font-mono text-neutral-200">
                {events.find((e) => e.eventId === selectedEventId)?.eventId}
              </span>
            </div>
            <div>
              <span className="text-neutral-500 block">Type</span>
              <span className="font-mono text-neutral-200">
                {events.find((e) => e.eventId === selectedEventId)?.eventType}
              </span>
            </div>
            <div>
              <span className="text-neutral-500 block">Signal</span>
              <span className="font-mono text-neutral-200">
                {events.find((e) => e.eventId === selectedEventId)?.signalName}
              </span>
            </div>
            <div>
              <span className="text-neutral-500 block">State</span>
              <span className={`font-mono ${
                events.find((e) => e.eventId === selectedEventId)?.signalValue
                  ? "text-accent-400"
                  : "text-red-400"
              }`}>
                {events.find((e) => e.eventId === selectedEventId)?.signalValue
                  ? "HIGH"
                  : "LOW"}
              </span>
            </div>
            <div>
              <span className="text-neutral-500 block">Bit index</span>
              <span className="font-mono text-neutral-200">
                {events.find((e) => e.eventId === selectedEventId)?.bitIndex ??
                  "—"}
              </span>
            </div>
            <div>
              <span className="text-neutral-500 block">Simulated time</span>
              <span className="font-mono text-neutral-200">
                {events.find((e) => e.eventId === selectedEventId)?.timestamp.toFixed(6)}
                s
              </span>
            </div>
            <div className="col-span-2">
              <span className="text-neutral-500 block">Data value</span>
              <span className="font-mono text-neutral-200">
                {events.find((e) => e.eventId === selectedEventId)?.dataValue ??
                  "—"}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
