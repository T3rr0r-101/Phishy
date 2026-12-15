import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell,
} from "recharts";
import { History as HistoryIcon, Trash2 } from "lucide-react";

const tooltipStyle = {
  background: "#111a2e",
  border: "1px solid #24314d",
  borderRadius: 8,
  color: "#e5e7eb",
};

// Props: history (array, newest first), onSelect(entry), onClear()
function HistoryPanel({ history, onSelect, onClear }) {
  const total = history.length;
  const phishing = history.filter((h) => h.result.is_phishing).length;
  const avgRisk = total
    ? Math.round(history.reduce((sum, h) => sum + h.result.risk_score, 0) / total)
    : 0;

  // Charts read oldest → newest
  const lineData = [...history]
    .reverse()
    .map((h, i) => ({ scan: i + 1, risk: h.result.risk_score }));
  const pieData = [
    { name: "Phishing", value: phishing },
    { name: "Safe", value: total - phishing },
  ];

  return (
    <aside className="card history">
      <div className="history-head">
        <h3>
          <HistoryIcon size={18} /> Scan history
        </h3>
        {total > 0 && (
          <button className="icon-btn" onClick={onClear} title="Clear history">
            <Trash2 size={16} />
          </button>
        )}
      </div>

      {total === 0 ? (
        <p className="hint">No scans yet. Run a check and it will appear here.</p>
      ) : (
        <>
          <div className="stats">
            <div className="stat"><strong>{total}</strong><span>scans</span></div>
            <div className="stat"><strong>{phishing}</strong><span>phishing</span></div>
            <div className="stat"><strong>{avgRisk}</strong><span>avg risk</span></div>
          </div>

          <p className="chart-title">Risk score over time</p>
          <div className="chart">
            <ResponsiveContainer width="100%" height={150}>
              <LineChart data={lineData}>
                <XAxis dataKey="scan" stroke="#94a3b8" fontSize={11} />
                <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={11} width={28} />
                <Tooltip contentStyle={tooltipStyle} />
                <Line type="monotone" dataKey="risk" stroke="#38bdf8" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <p className="chart-title">Phishing vs safe</p>
          <div className="chart">
            <ResponsiveContainer width="100%" height={150}>
              <PieChart>
                <Pie data={pieData} dataKey="value" innerRadius={35} outerRadius={60} paddingAngle={3}>
                  <Cell fill="#ef4444" />
                  <Cell fill="#22c55e" />
                </Pie>
                <Tooltip contentStyle={tooltipStyle} />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <ul className="history-list">
            {history.map((h) => (
              <li key={h.id}>
                <button onClick={() => onSelect(h)}>
                  <span className={`dot dot-${h.result.risk_level.toLowerCase()}`} />
                  <span className="history-text">
                    <strong>{h.result.risk_level}</strong> · {h.result.risk_score}
                    <small>{h.preview}</small>
                  </span>
                  <time>
                    {new Date(h.time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                  </time>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </aside>
  );
}

export default HistoryPanel;