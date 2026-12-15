import os
import time
import re
import asyncio
from typing import Optional
from contextlib import asynccontextmanager
from model import load_model, predict, get_model_info, is_model_loaded, apply_whois_signals
from whois_lookup import lookup_domain

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator

from model import load_model, predict, get_model_info, is_model_loaded

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Code inside the 'async with' block runs at STARTUP.
    Code after yeild runs at SHUTDOWN (cleanup).
    
    We use this to load the ML model ONCE when server starts.
    This avoids loading the model on every request (too slow).
    """
    
    print("\n Starting Phishy API server...")
    print("Loading ML model and vectorizers...")
    
    try:
        load_model()
        print("Server ready to accept request!\n")
    except FileNotFoundError as e:
        print(f"STARTUP FAILED: {e}")
        print("Run train.py first to generate model files")
        
    yield
    
    print("\n Shutting down Phishy API server")
    
app = FastAPI(
    title="Phishy - AI Phishing Detection API",
    description="""
    ## AI-powered phishing detection system
    
    Analyzes emails and URLs using:
    - **Random Forest Classifer** (200 trees)
    - **TF-IDF Vectorization** (5000 features)
    - **14 URL features** (entropy, subdomains, TLD analysis)
    - **10 email features** (urgency, capitalization, sender mismatch)
    - **WHOIS domain age** analysis
    
    Built with FastAPI + scikit-learn by Vikram Arun
    """,
    version="1.0.0",
    lifespan=lifespan
)

_origins_env = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173")
ALLOWED_ORIGINS = [o.strip() for o in _origins_env.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,   # we use no cookies, so keep this off (safer)
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)

class PredictRequest(BaseModel):
    """
    Request model for the main /predict enpoint.
    Handles both email text and URL together.
    """
    text: str = Field(
        ...,
        min_length=10,
        max_lenngth=50000,
        description="Raw email text to analyze",
        example="Dear Customer, your account has been suspended. Click here to verify: http://fake-bank.xyz"
    )
    url: Optional[str] = Field(
        None,
        max_length=2000,
        description="URl found in the email (optional)",
        example="http://fake-bank.xyz/verify"
    )
    sender: Optional[str] = Field(
        None,
        max_length=500,
        description="Sender email address (optional)",
        example="support@realbank.com"
    )
    reply_to: Optional[str] = Field(
        None,
        max_length=500,
        description="Reply_To email address (optional)",
        example="hacker@random.xyz"
    )
    
    @validator('text')
    def text_not_whitespace(cls, v):
        """
        Custom validator - text must not be only whitespace.
        @validator decorator runs this check automatically.
        """
        if not v.strip():
            raiseValueError("Text cannot be empty or whitespace only")
        return v.strip()
   
class EmailRequest(BaseModel):   
    """
    Simplified  request for email-only analysis.
    No URL required.
    """
    text: str = Field(
    ...,
    min_length=10,
    max_length=50000,
    description="Raw email text to analyze"
    )
    sender: Optional[str] = Field(None, max_length=500)
    reply_to: Optional[str] = Field(None, max_length=500)
        
class URLRequest(BaseModel):
    """
    Request model for URl-only analysis.
    """
    url: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="URL to analyze for phishing indicators",
        example="http://paypal-secure-login.xyz/verify"
    )
    
    @validator('url')
    def url_must_have_scheme(cls, v):
        """
        Ensure URL starts with http:// or https://
        or www. (we'll add https:// prefix for www.)
        """
        
        v = v.strip()
        if not (v.startswith('http://') or
                v.startswith('https://') or
                v.startswith('www.')):
            raise ValueError(
                "URL must start with http://, https://, or www."
            )
        if v.startswith('www.'):
            v = 'http://' + v
        return v
    
class PredictionResponse(BaseModel):
    """Shape of prediction results returned to frontend."""
    prediction:        str            # "Phishing" or "Safe"
    is_phishing:       bool           # True or False
    confidence:        float          # 0.0 to 1.0
    phishing_prob:     float          # raw phishing probability
    safe_prob:         float          # raw safe probability
    risk_score:        int            # 0 to 100
    risk_level:        str            # SAFE/LOW/MEDIUM/HIGH/CRITICAL
    flags:             list           # list of warning strings
    flags_count:       int            # number of warnings
    clean_text_preview: str           # preview of preprocessed text
    features_extracted: int           # total features used
    processing_time_ms: float         # how long prediction took    
    domain_info: Optional[dict] = None

class HealthResponse(BaseModel):
    """Shape of health check response."""
    status:       str    # "healthy" or "degraded"
    model_loaded: bool
    version:      str
    uptime_hint:  str

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """
    Middleware runs on EVERY request before and after the endpoint.

    This one:
    1. Records the start time
    2. Lets the endpoint run (call_next)
    3. Adds X-Process-Time header to the response

    Useful for monitoring API performance.
    """
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000   # convert to ms
    response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
    return response

async def enrich_with_whois(result: dict, url: Optional[str]) -> dict:
    """Runs the (blocking) WHOIS lookup in a thread so the server stays responsive."""
    if not url:
        return result
    info = await asyncio.to_thread(lookup_domain, url)
    return apply_whois_signals(result, info)

@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Health check — is the API alive?"
)
async def health_check():
    """
    Returns server status and whether the ML model is loaded.

    Use this to:
    - Verify the server started correctly
    - Check if model loaded successfully
    - Ping before sending prediction requests
    """
    model_ready = is_model_loaded()

    return {
        "status":       "healthy" if model_ready else "degraded",
        "model_loaded":  model_ready,
        "version":      "1.0.0",
        "uptime_hint":  "Model loads at startup — if model_loaded=false, "
                        "check that train.py has been run"
    }


@app.get(
    "/info",
    tags=["System"],
    summary="Model performance information"
)
async def model_info():
    """
    Returns training metrics and model configuration.

    Shows accuracy, recall, F1 score, training date etc.
    Read from training_results.json saved by train.py.
    """
    return get_model_info()


@app.post(
    "/predict",
    response_model=PredictionResponse,
    tags=["Prediction"],
    summary="Analyze email text and URL together"
)
async def predict_endpoint(request: PredictRequest):
    """
    Main prediction endpoint — analyzes both email text and URL.

    Send the full email body as `text`.
    Optionally include a `url` found in the email for deeper analysis.
    Optionally include `sender` and `reply_to` for header analysis.

    Returns:
    - prediction: "Phishing" or "Safe"
    - confidence: 0.0-1.0 (how sure the model is)
    - risk_score: 0-100 (overall threat level)
    - flags: list of specific suspicious signals found
    """

    # Check model is ready
    if not is_model_loaded():
        raise HTTPException(
            status_code=503,   # 503 = Service Unavailable
            detail="Model not loaded. Server is starting up or train.py needs to be run."
        )

    # Record timing
    start_time = time.time()

    try:
        # Call our prediction function from model.py
        result = predict(
            raw_text=request.text,
            url=request.url,
            sender=request.sender,
            reply_to=request.reply_to
        )
    except ValueError as e:
        # Input validation errors (too short, wrong format)
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        traceback.print_exc()
        # Unexpected errors — don't expose internal details
        print(f"❌ Prediction error: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal prediction error. Check server logs."
        )

    # Add timing to result
    result['processing_time_ms'] = round(
        (time.time() - start_time) * 1000, 2
    )

    return result


@app.post(
    "/email",
    response_model=PredictionResponse,
    tags=["Prediction"],
    summary="Analyze email text only (no URL required)"
)
async def email_endpoint(request: EmailRequest):
    """
    Simplified endpoint for email-text-only analysis.

    Use this when you only have the email body text
    and no specific URL to analyze.
    """
    if not is_model_loaded():
        raise HTTPException(status_code=503, detail="Model not ready")

    start_time = time.time()

    try:
        result = predict(
            raw_text=request.text,
            url=None,             # No URL — only text analysis
            sender=request.sender,
            reply_to=request.reply_to
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        print(f"❌ Email prediction error: {e}")
        raise HTTPException(status_code=500, detail="Prediction failed")

    result['processing_time_ms'] = round(
        (time.time() - start_time) * 1000, 2
    )
    return result


@app.post(
    "/url",
    response_model=PredictionResponse,
    tags=["Prediction"],
    summary="Analyze a URL for phishing indicators"
)
async def url_endpoint(request: URLRequest):
    """
    URL-only analysis endpoint.

    Analyzes the URL structure for phishing indicators:
    - Domain age (via WHOIS)
    - Suspicious TLD
    - IP address usage
    - Entropy (randomly generated domains)
    - Suspicious keywords in domain
    - URL shorteners

    Note: URL-only analysis is less accurate than
    full email analysis. Provide email text when possible.
    """
    if not is_model_loaded():
        raise HTTPException(status_code=503, detail="Model not ready")

    start_time = time.time()

    # For URL-only, we use the URL as both text and URL
    # The URL itself is the "email text" in this case
    try:
        result = predict(
            raw_text=request.url,   # URL as the text input
            url=request.url,        # Also analyzed as URL features
            sender=None,
            reply_to=None
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        print(f"❌ URL prediction error: {e}")
        raise HTTPException(status_code=500, detail="Prediction failed")

    result['processing_time_ms'] = round(
        (time.time() - start_time) * 1000, 2
    )
    return result


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Catches any exception not handled by individual endpoints.
    Returns clean JSON error instead of Python traceback.

    Never expose internal error details to clients in production.
    """
    print(f"❌ Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred. Check server logs.",
            "path": str(request.url)
        }
    )
    
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )