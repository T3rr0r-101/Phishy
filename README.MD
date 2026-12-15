# 🛡️ Phishy: AI-Powered Phishing Detection

Phishy analyzes email text and URLs and tells you whether they look like phishing. It combines a **Random Forest classifier** trained on TF-IDF text features and hand-built URL/email features with **live WHOIS domain-age checks**, and explains *why* something was flagged.

**Live demo:** `<add your Vercel URL>`  
**API docs:** `<add your Render URL>/docs`

![Phishy screenshot](docs/screenshot.png)

> ⚠️ Phishy is a learning/portfolio project. It is **not** a replacement for a production email security gateway. Don't rely on it as your only defense.

---

## Features

- **Email analysis**: paste an email body, optionally with a link, sender and Reply-To
- **URL analysis**: check a single link (less accurate than full email analysis)
- **Explainable results**: plain-English flags such as "no HTTPS", "urgent language", "sender/Reply-To mismatch"
- **WHOIS enrichment**: young domains raise the risk score; missing data is never penalized
- **Threat dashboard**: animated threat gauge, confidence bar, scan history, risk-over-time and phishing-vs-safe charts
- **Resilient client**: retry with exponential backoff, request cancellation, clear error messages
- **Privacy-friendly history**: stored only in your browser (`localStorage`)

---

## How it works

```
React UI ──HTTP/JSON──► FastAPI ──► preprocess text ──► TF-IDF (5000 terms, 1-2 grams)
                           │                                   │
                           ├──► engineered features ───────────┤  (URL + email signals)
                           │                                   ▼
                           │                          Random Forest (200 trees)
                           │                                   │
                           └──► WHOIS lookup (cached) ──► risk adjustment ──► response
```

1. **Preprocessing**: strip HTML, lowercase, remove URLs/punctuation/stop words, lemmatize
2. **Features**: TF-IDF vectors plus numeric features (URL length, entropy, suspicious TLD, urgency words, capital ratio, Reply-To mismatch, and more), scaled with `StandardScaler`
3. **Model**: scikit-learn `RandomForestClassifier`
4. **WHOIS layer**: runs *after* the model and only adds risk for young domains. It is not a model feature, because a historical dataset can't be fairly enriched with today's domain age
5. **Response**: prediction, confidence, risk score (0-100), risk level, flags, domain details

---

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| ML / NLP | scikit-learn, pandas, NumPy, SciPy, NLTK, joblib |
| Domain intel | python-whois |
| Frontend | React, Axios, Recharts, lucide-react |
| Deployment | Render (API), Vercel (frontend) |

---

## Model performance

Evaluated on a held-out 20% test set (stratified split).

| Metric | Score |
|---|---|
| Accuracy | `<fill in>` |
| Precision | `<fill in>` |
| Recall | `<fill in>` |
| F1 | `<fill in>` |
| AUC-ROC | `<fill in>` |
| 5-fold CV F1 | `<mean ± std>` |

Fill these from `backend/models/training_results.json`.

**Honest limitations**

- The training data is a merge of several public email corpora. If phishing and legitimate emails come from different sources, a model can partly learn *source style* instead of phishing behavior, so real-world accuracy is likely lower than the test score.
- Old legitimate domains can be compromised, and brand-new domains can be legitimate. WHOIS is a signal, not proof.
- Many WHOIS records are redacted; those get no penalty.
- Attackers adapt, so the model needs periodic retraining.

---

## Project structure

```
phishy/
├── backend/
│   ├── main.py            # FastAPI app, routes, CORS
│   ├── model.py           # model loading, prediction, risk scoring
│   ├── train.py           # training + evaluation pipeline
│   ├── preprocessor.py    # text cleaning
│   ├── features.py        # URL and email feature extraction
│   ├── vectorizer.py      # TF-IDF + scaling + feature assembly
│   ├── whois_lookup.py    # WHOIS with timeout, cache, rate limit
│   ├── models/            # trained artifacts
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.js
        ├── components/    # AnalyzerForm, ResultCard, ThreatGauge, HistoryPanel, ...
        ├── hooks/         # useLocalStorage, useCountUp
        └── services/api.js
```

---

## Getting started (local)

**Prerequisites:** Python 3.12, Node.js 18+, Git

### 1. Clone

```bash
git clone https://github.com/T3rr0r-101/Phishy.git
cd Phishy
```

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
uvicorn main:app --reload
```

API: http://localhost:8000 · Docs: http://localhost:8000/docs

The repository includes the trained model files in `backend/models/`, so you can run the API immediately.

### 3. Frontend

```bash
cd frontend
npm install
```

Create `frontend/.env`:

```
REACT_APP_API_URL=http://localhost:8000
```

```bash
npm start
```

App: http://localhost:3000

---

## Retraining the model (optional)

The training datasets are **not** included in this repository because of their size. To retrain:

1. Download public phishing/legitimate email datasets (for example from Kaggle, SpamAssassin, Enron, Nazario) and place the CSV in `data/raw/emails.csv` with `text` and `label` columns (`0` = safe, `1` = phishing)
2. Run, from `backend/`:

```bash
python clean_data.py
python prepare_dataset.py
python train.py
```

This regenerates everything in `backend/models/`. Keep the same scikit-learn version for training and serving.

---

## API reference

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Server and model status |
| GET | `/info` | Training metrics |
| POST | `/predict` | Email text plus optional url, sender, reply_to |
| POST | `/email` | Email text only |
| POST | `/url` | URL only |

**Example**

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"text": "Dear Customer, your account is suspended. Verify now: http://sbi-secure.xyz/login", "url": "http://sbi-secure.xyz/login"}'
```

```json
{
  "prediction": "Phishing",
  "is_phishing": true,
  "confidence": 0.89,
  "risk_score": 89,
  "risk_level": "CRITICAL",
  "flags": ["Suspicious domain extension (.tk, .ml, .xyz, etc.)"],
  "domain_info": { "domain": "sbi-secure.xyz", "available": true, "domain_age_days": 12 }
}
```

(Output values are illustrative.)

---

## Deployment

- **Backend → Render**: root directory `backend`, start command `uvicorn main:app --host 0.0.0.0 --port $PORT`
- **Frontend → Vercel**: root directory `frontend`, env var `REACT_APP_API_URL` set to the Render URL
- **CORS**: set `ALLOWED_ORIGINS` on the backend to the exact Vercel URL

Free tiers sleep when idle, so the first request after a pause can take up to a minute.

---

## Privacy and security

- Scan history lives only in your browser and can be cleared in the UI
- Submitted text is analyzed in memory and **not stored** by the server
- The public API currently has no authentication or rate limiting (planned)

---

## Roadmap

- [ ] Automated tests (unit, API, frontend)
- [ ] SHAP-based explanations and feature-importance chart
- [ ] Rate limiting and JWT authentication
- [ ] PostgreSQL scan history and Redis caching
- [ ] Docker and CI/CD
- [ ] Browser extension

---

## Author

**Vik** · [@T3rr0r-101](https://github.com/T3rr0r-101) · vikramarunoff@gmail.com

## License

MIT, see `LICENSE`. (Add a `LICENSE` file, or pick another license.)