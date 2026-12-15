function Spinner() {
  return (
    <div className="spinner-wrap" role="status" aria-live="polite">
      <div className="spinner" />
      <p>Analyzing…</p>
    </div>
  );
}

export default Spinner;