import { useState } from "react";

function AnalyzerForm({ onSubmit, loading }) {
  const [mode, setMode] = useState("email"); // "email" | "url"
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [sender, setSender] = useState("");
  const [replyTo, setReplyTo] = useState("");
  const [formError, setFormError] = useState("");

  function handleSubmit(e) {
    e.preventDefault(); // stop the browser's default page reload
    setFormError("");

    if (mode === "email") {
      if (text.trim().length < 10) {
        setFormError("Please paste at least 10 characters of email text.");
        return;
      }
      const payload = { mode, text: text.trim() };
      if (url.trim()) payload.url = url.trim();
      if (sender.trim()) payload.sender = sender.trim();
      if (replyTo.trim()) payload.reply_to = replyTo.trim();
      onSubmit(payload);
    } else {
      const value = url.trim();
      if (!/^(https?:\/\/|www\.)/i.test(value)) {
        setFormError("URL must start with http://, https:// or www.");
        return;
      }
      onSubmit({ mode, url: value });
    }
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      <div className="tabs">
        <button
          type="button"
          className={mode === "email" ? "tab active" : "tab"}
          onClick={() => setMode("email")}
        >
          Email
        </button>
        <button
          type="button"
          className={mode === "url" ? "tab active" : "tab"}
          onClick={() => setMode("url")}
        >
          URL
        </button>
      </div>

      {mode === "email" ? (
        <>
          <label htmlFor="text">Email text</label>
          <textarea
            id="text"
            rows={8}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste the full email body here…"
          />

          <label htmlFor="url">Link in the email (optional)</label>
          <input
            id="url"
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="http://example.com/login"
          />

          <div className="row">
            <div>
              <label htmlFor="sender">Sender (optional)</label>
              <input
                id="sender"
                type="text"
                value={sender}
                onChange={(e) => setSender(e.target.value)}
                placeholder="support@bank.com"
              />
            </div>
            <div>
              <label htmlFor="replyTo">Reply-To (optional)</label>
              <input
                id="replyTo"
                type="text"
                value={replyTo}
                onChange={(e) => setReplyTo(e.target.value)}
                placeholder="reply@other.com"
              />
            </div>
          </div>
        </>
      ) : (
        <>
          <label htmlFor="urlOnly">URL to check</label>
          <input
            id="urlOnly"
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="http://paypal-secure-login.xyz/verify"
          />
          <p className="hint">
            URL-only checks are less accurate than full email analysis.
          </p>
        </>
      )}

      {formError && <p className="error">{formError}</p>}

      <button type="submit" className="primary" disabled={loading}>
        {loading ? "Analyzing…" : "Check now"}
      </button>
    </form>
  );
}

export default AnalyzerForm;