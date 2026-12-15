import { ShieldAlert, ShieldCheck, Globe } from "lucide-react";
import ThreatGauge from "./ThreatGauge";

function ResultCard({ result }) {
  const level = result.risk_level.toLowerCase();
  const confidencePct = Math.round(result.confidence * 100);
  const Icon = result.is_phishing ? ShieldAlert : ShieldCheck;

  return (
    <div className={`card result result-${level} fade-in`}>
      <div className="result-header">
        <div className="verdict">
          <Icon size={30} />
          <h2>{result.is_phishing ? "Phishing detected" : "Looks safe"}</h2>
        </div>
        <span className={`pill pill-${level}`}>{result.risk_level}</span>
      </div>

      <ThreatGauge score={result.risk_score} level={level} />

      <div className="meter">
        <div className="meter-label">
          <span>Model confidence in “{result.prediction}”</span>
          <strong>{confidencePct}%</strong>
        </div>
        <div className="bar">
          <div
            className={`bar-fill ${result.is_phishing ? "fill-critical" : "fill-safe"}`}
            style={{ width: `${confidencePct}%` }}
          />
        </div>
      </div>

      {result.flags.length > 0 ? (
        <>
          <h3>Why it was flagged ({result.flags_count})</h3>
          <ul className="flags">
            {result.flags.map((flag, i) => (
              <li key={i} style={{ animationDelay: `${i * 60}ms` }}>
                {flag}
              </li>
            ))}
          </ul>
        </>
      ) : (
        <p className="hint">No specific warning signs were found.</p>
      )}

      {result.domain_info && result.domain_info.domain && (
        <>
          <h3>
            <Globe size={16} /> Domain details
          </h3>
          {result.domain_info.available ? (
            <ul className="plain">
              <li>Domain: {result.domain_info.domain}</li>
              <li>Age: {result.domain_info.domain_age_days} days</li>
              {result.domain_info.registrar && (
                <li>Registrar: {result.domain_info.registrar}</li>
              )}
            </ul>
          ) : (
            <p className="hint">WHOIS data unavailable for {result.domain_info.domain}.</p>
          )}
        </>
      )}

      <p className="hint">
        Analyzed in {result.processing_time_ms} ms · {result.features_extracted} engineered features
      </p>
    </div>
  );
}

export default ResultCard;