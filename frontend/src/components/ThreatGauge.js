import useCountUp from "../hooks/useCountUp";

const RADIUS = 80;
const ARC_LENGTH = Math.PI * RADIUS; // length of the semicircle ≈ 251

const COLORS = {
  safe: "#22c55e",
  low: "#84cc16",
  medium: "#f59e0b",
  high: "#f97316",
  critical: "#ef4444",
};

// Props: score (0-100), level ("safe" | "low" | "medium" | "high" | "critical")
function ThreatGauge({ score, level }) {
  const shown = useCountUp(score);
  const offset = ARC_LENGTH * (1 - shown / 100);
  const color = COLORS[level] || COLORS.medium;

  return (
    <div className="gauge" role="img" aria-label={`Threat score ${score} out of 100`}>
      <svg viewBox="0 0 200 115" width="100%">
        {/* grey track behind */}
        <path
          d="M 20 100 A 80 80 0 0 1 180 100"
          fill="none"
          stroke="var(--border)"
          strokeWidth="14"
          strokeLinecap="round"
        />
        {/* colored arc, revealed by dashoffset */}
        <path
          d="M 20 100 A 80 80 0 0 1 180 100"
          fill="none"
          stroke={color}
          strokeWidth="14"
          strokeLinecap="round"
          strokeDasharray={ARC_LENGTH}
          strokeDashoffset={offset}
          style={{ filter: `drop-shadow(0 0 6px ${color})` }}
        />
        <text x="100" y="92" textAnchor="middle" className="gauge-number" fill={color}>
          {shown}
        </text>
        <text x="100" y="110" textAnchor="middle" className="gauge-caption">
          THREAT SCORE
        </text>
      </svg>
    </div>
  );
}

export default ThreatGauge;