import numpy as np
import joblib
import os
import json
from typing import Dict, Any
from preprocessor import preprocess_text
from features import extract_all_features
from vectorizer import load_vectorizers, vectorize_single
from whois_lookup import whois_risk_from_info

MODELS_DIR = 'models'
MODEL_PATH = os.path.join(MODELS_DIR, 'phishy_model.pkl')
RESULTS_PATH = os.path.join(MODELS_DIR, 'training_results.json')

_model          = None
_tfidf          = None
_scaler         = None
_feature_names  = None
_model_info     = None

def load_model():
    """
    Load all model artifacts from disk into memory.
    
    Called ONCE when FastAPI starts up.
    After this, _model, _tfidf, _scaler are all in RAM.
    
    Uses global variables so every API request shares
    the same loaded objects - no repeated disk reads.
    """
    global _model, _tfidf, _scaler, _feature_names, _model_info
    
    print("\n" + "=" * 50)
    print("Loading Phishy model artifacts")
    print("=" * 50)
    
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(
            f"Model not found at {MODEL_PATH}\n"
            "Please run train.py first to generate the model."
        )
        
    print(f"Loading model from {MODEL_PATH}...")
    _model = joblib.load(MODEL_PATH)
    print(f"Model loaded : {_model.n_estimators} trees, "
          f"{_model.n_features_in_} features")
    
    print("Loading vectorizers...")
    _tfidf, _scaler, _feature_names = load_vectorizers(MODELS_DIR)
    print(f"Vectorized loaded: vocabulary size {len(_tfidf.vocabulary_)}")
        
    if os.path.exists(RESULTS_PATH):
        with open(RESULTS_PATH, 'r') as f:
            _model_info = json.load(f)
        print(f"Model info loaded: "
              f"F1={_model_info['metrics']['f1_score']}, "
              f"Recall={_model_info['metrics']['recall']}")
    else:
        # Not critical — just means we can't serve /info
        _model_info = {"error": "training_results.json not found"}
        print("⚠️  No training results JSON found (non-critical)")

    print("=" * 50)
    print("ALL ARTIFACTS LOADED — API READY")
    print("=" * 50 + "\n")
    
def is_model_loaded() -> bool:
        """
        Check if model is ready to serve predictions.
        Used by the /health endpoint.
        """
        return all([
            _model is not None,
            _tfidf is not None,
            _scaler is not None
        ])
        
def get_model_info() -> Dict[str, Any]:
    """
    Return training material for the /info endpoint.
    """
    if _model_info:
        return _model_info
    return {"status": "Model info not available"}


def calculate_risk_score(phishing_probability: float) -> int:
    """
    Convert model probabilty (0.0-1.0) to risk score (0-100).
    
    Not a simple multiplication - we use a curve that:
    • Makes scores below 0.3 probability map to LOW risk (0-30)
    • Makes scores 0.3-0.7 map to MEDIUM risk (30-70)
    • Makes scores above 0.7 map quickly to HIGH/CRITICAL
    
    This creates a more intiuitive user experience.
    Small difference at high confidence (0.9 vs 0.95)
    both show as CRITICAL rather than 90 vs 95.
    """
    prob = float(phishing_probability)
    
    if prob < 0.3:
        score = int(prob * 100)
    elif prob < 0.7:
        score = int(prob * 100)
    else:
        score = int(70 + (prob - 0.7)*(30/0.3))
        
    return min(100, max(0, score))

def get_risk_level(risk_score: int) -> str:
    """
    Convert numeric risk score to human-readable level.
    """
    if risk_score >= 80:
        return "CRITICAL"
    elif risk_score >= 60:
        return "HIGH"
    elif risk_score >= 40:
        return "MEDIUM"
    elif risk_score >= 20:
        return "LOW"
    else:
        return "SAFE"
    
def get_flagged_features(eng_features: Dict, clean_text: str) -> list:
    """
    Generate human-readable list of suspicious signals found.
    
    Instead of showing raw numbers, we translate feature values
    into plain-English explanations for the frontend to display.
    
    This  is basic Explainable AI (XAI) - telling users WHY
    the model made its decision, not just WHAT it decided.
    """
    flags = []
    
    if eng_features.get('has_https', 1) == 0:
        flags.append("No HTTPS encryption detected")
        
    if eng_features.get('has_ip_address', 0) == 1:
        flags.append("IP address used instead of domain name")
        
    if eng_features.get('has_at_symbol, 0') == 1:
        flags.append("@ symbol in URl (spoofing trick detected)")
       
    if eng_features.get('url_length', 0) > 75:
        flags.append(f"Unusually long URL ({eng_features['url_length']}characters)")
        
    if eng_features.get('num_dots', 0) > 4:
        flags.append(f" Excessive subdomains({eng_features['num_dots']} dots in URL)") 
        
    if eng_features.get('has_suspicious_tld', 0) == 1:
        flags.append("Suspicious domain extension (.tlk, .ml, .xyz, etc.)")
        
    if eng_features.get('has_shortener', 0) == 1:
        flags.append("URL shortener detected (hides real destination)")   
        
    if eng_features.get('suspicious_keywords_in domain', 0) >= 1:
        flags.append(" Trust keywords stuffed into domain name")
        
    if eng_features.get('url_entropy', 0) > 4.0:
        flags.append(" Domain looks randomly generated (high entropy)")
        
#-----Email body flags------------#

    if eng_features.get('urgency_word_count', 0) >=2:
        flags.append(f"Urgency language detected "
                     f"({eng_features['urgency_word_count']} urgency words)")
        
    if eng_features.get('exclamation_count', 0) >= 3:
        flags.append(f"Excessive exclamation marks "
                     f"({eng_features['exclamation_count']} found)")
        
    if eng_features.get('capital_ration', 0) >= 0.3:
        pct = int(eng_features['capital_ration'] * 100)
        flags.append(f"Excessive capitalization ({pct}% of leters are caps)")
        
    if eng_features.get('has_generic_greeting', 0) == 1:
        flags.append(" Generic greeting used (Dear Customer/User)")
        
    if eng_features.get('sender_reply_mismatch', 0) == 1:
        flags.append(" Sender and Reply-To domains don't match")
        
    if eng_features.get('num_links', 0) >= 3:
        flags.append(f" Multiple links in email ({eng_features['num_links']} links)")
        
    if eng_features.get('money_symbol_count', 0) >= 2:
        flags.append("Multiple money symbols detected ($, ₹)")
        
#----Text pattern flags ----------------#
    phishing_phrases = [
        ('click here', ' "Click here" phrase detected'),
        ('verify your account', ' "Verify your account" phrase detected'),
        ('account suspended', ' "Account suspended" phrase detected'),
        ('act now', ' " Act now" urgency phrase detected'),
        ('limited time', ' "Limited time" pressure phrase detected'),
        ('you have won', ' "You have won" prize scam phrase detected'),
        ('confirm your', ' "confirm your" phrase detected'),
    ]
    
    text_lower = clean_text.lower()
    for phrase, message in phishing_phrases:
        if phrase in text_lower:
            flags.append(message)
            
    return flags


# MAIN FUNCTION #

def predict(
    raw_text: str,
    url: str = None,
    sender: str = None,
    reply_to: str = None
) -> Dict[str, Any]:
    """
    Run full prediction pipeline on a single email/URL.

    This function:
    1. Preprocesses the raw text
    2. Extracts engineered features
    3. Vectorizes using saved TF-IDF + scaler
    4. Gets Random Forest prediction + confidence
    5. Builds human-readable response

    Parameters:
    ───────────────────────────────────────────────
    raw_text  : Raw email body text (can include HTML)
    url       : Optional URL found in the email
    sender    : Optional sender email address
    reply_to  : Optional reply-to email address

    Returns:
    ───────────────────────────────────────────────
    Dictionary with prediction, confidence, risk_score,
    flagged features, and explanation.
    
    """
    
#---- ensure model is loaded ----#
    if not is_model_loaded():
        raise RuntimeError(
            "Model is not loaded. Call load_model() first."
        )

#---validate input----#
    if not raw_text or not isinstance(raw_text, str):
        raise ValueError("raw_text must be a non empty string")
    
    raw_text = raw_text.strip()
    if len(raw_text) < 10:
        raise ValueError("Text too short to analyze (min 10 characters)")
    
    clean_text = preprocess_text(raw_text)
    
    eng_features = extract_all_features(
        raw_text,
        url=url,
        sender=sender,
        reply_to=reply_to
    )
    
    X = vectorize_single(_tfidf, _scaler, clean_text, eng_features)
    
    prediction_label = int(_model.predict(X)[0])
    probabilities = _model.predict_proba(X)[0]
    phishing_prob = float(probabilities[1])
    safe_prob = float(probabilities[0])
    
    risk_score = calculate_risk_score(phishing_prob)
    risk_level = get_risk_level(risk_score)
    
    flagged = get_flagged_features(eng_features, clean_text)
    
    result = {
         # Core prediction
        "prediction":        "Phishing" if prediction_label == 1 else "Safe",
        "is_phishing":       bool(prediction_label == 1),

        # Confidence scores (rounded to 2 decimal places)
        "confidence":        round(phishing_prob if prediction_label == 1
                                   else safe_prob, 4),
        "phishing_prob":     round(phishing_prob, 4),
        "safe_prob":         round(safe_prob, 4),

        # Risk assessment
        "risk_score":        risk_score,       # 0-100
        "risk_level":        risk_level,       # SAFE/LOW/MEDIUM/HIGH/CRITICAL

        # Explanation
        "flags":             flagged,
        "flags_count":       len(flagged),

        # Debug info (useful during development)
        "clean_text_preview": clean_text[:100] + "..." if len(clean_text) > 100
                              else clean_text,
        "features_extracted": len(eng_features),
    }
    
    return result

def apply_whois_signals(result, whois_info):
    """
    Adjust the risk score using WHOIS data.
    The Random Forest's prediction label is NOT changed;
    only risk_score, risk_level, flags and domain_info are updated.
    """
    bonus, extra_flags = whois_risk_from_info(whois_info)

    result["risk_score"] = min(100, result["risk_score"] + bonus)
    result["risk_level"] = get_risk_level(result["risk_score"])
    result["flags"].extend(extra_flags)
    result["flags_count"] = len(result["flags"])
    result["domain_info"] = whois_info
    return result