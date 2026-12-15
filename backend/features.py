import re
import math
from urllib.parse import urlparse
from collections import Counter

SUSPICIOUS_TLDS = {'.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', '.work', '.click'}

SHORTERNER_DOMAINS = {
    'bit.ly',  'tinyurl.com', 't.co', 'goo.gl', 'ow.ly', 'is.gd', 'buff.ly', 'rebrand.ly', 'cutt.ly'
}

SUSPICIOUS_DOMAIN_KEYWORDS = {
     'secure', 'verify', 'account', 'login', 'update', 'confirm', 'banking', 'signin', 'authenticate', 'validate'
}

URGENCY_WORDS = {
    'urget', 'immediately', 'now', 'expire', 'suspend', 'limmited', 'act now', 'verify now', 'click now', 'restricted', 'locked', 'deactivat'
}


def calculate_entropy(text):
    """
    Calculate Shannon entropy of a string.
    
    Measures randomness. Higher value = more random-looking.
    Real words have LOW entropy (predictable letter patterns).
    Auto-generated strings have HIGH entropy (unpredictable).
    
    Formula: -sum(p(x) * log2(p(x))) for each unique character x where p(x) = probability of character x appearing
    """
    if not text:
        return 0
    
    char_counts = Counter(text)
    text_length = len(text)
    
    entropy = 0
    for count in char_counts.values():
        probabillity = count / text_length
        entropy -= probabillity *  math.log2(probabillity)
        
    return round(entropy, 3)

def extract_url_features(url):
    """
    Extract all numeric/boolean features from a single URL.
    
    Input: "https://secure-paypal-login.xyz/verify?id=123"
    Output: dictionary of feature_name : value pairs
    
    These features get combined with TF-IDF text vector before being fed into the Random Forest model.
    """
    
    if not url or not isinstance(url, str):
        url = ""
    features = {}
    
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        path = parsed.path.lower()
        full_url = url.lower()
    except Exception:
        domain = ""
        path = ""
        full_url = url.lower() if url else ""
        
    features['num_dots'] = url.count('.')
    
    
    ip_pattern = re.compile(r'(\d{1,3}\.){3}\d{1,3}')
    features['has_ip_address'] = 1 if ip_pattern.search(domain) else 0
    
    speacial_chars = ['@', '-', '_', '%', '=', '&']
    features['num_special_chars'] = sum(url.count(c) for c in speacial_chars)
    
    features['has_at_symbol'] = 1 if '@' in url else 0
    
    domain_parts = domain.split('.')
    features['num_subdomains'] = max(0, len(domain_parts) - 2)
    
    features['has_suspicious_tld'] = 1 if any(
        domain.endswith(tld) for tld in SUSPICIOUS_TLDS
    ) else 0
    
    features['url_entropy'] = calculate_entropy(domain)
    
    features['has_shortener'] = 1 if any (
        short in domain for short in SHORTERNER_DOMAINS
    ) else 0
    
    features['suspicious_keywords_in_domain'] = sum(
        1 for word in SUSPICIOUS_DOMAIN_KEYWORDS if word in domain
    )
    
    
    features['num_hyphens_domain'] = domain.count('-')
    
    
    digit_count = sum(c.isdigit() for c in domain)
    features['digit_ratio_domain'] = round(
        digit_count / len(domain), 3
    ) if len(domain) > 0 else 0
    
    features['path_length'] = len(path)
    
    return features

def extract_email_features(raw_text, sender=None, reply_to=None):
    """
    Extract numeric features from raw (unprocessed) email text.
    
    IMPORTANT: This works on RAW text, not the cleaned text from preprocessor.py - we NEED capitalization, punctuation, and HTML tags here since they ARE the signal.
    """
    
    if not raw_text or not isinstance(raw_text, str):
        raw_text = ""
        
    features = {}
    
    features['text_length'] = len(raw_text)
    
    url_pattern = re.compile(r'https?://\S+|www\.\S+')
    links = url_pattern.findall(raw_text)
    features['nums_links'] = len(links)
    
    
    html_tags = re.findall(r'<[^>]+>', raw_text)
    features['html_tag_count'] = len(html_tags)
    features['html_ratio'] = round(
        len(''.join(html_tags)) / len(raw_text), 3
    ) if len(raw_text) > 0 else 0
    
    
    letters = [c for c in raw_text if c.isalpha()]
    capitals = [c for c in letters if c.isupper()]
    features['caital_ratio'] = round(
        len(capitals) / len(letters), 3
    ) if len(letters) > 0 else 0
    
    
    words = raw_text.split()
    capital_words = [
        w for w in words
        if w.isupper() and len(w) > 2 and w.isalpha()
    ]
    features['num_capital_words'] = len(capital_words)
    
    features['exclamation_count'] = raw_text.count('!')
    
    text_lower = raw_text.lower()
    features['urgency_word_count'] = sum(
        text_lower.count(word) for word in URGENCY_WORDS
    )
    
    generic_greetings = [
        'dear customer', 'dear user', 'dear member', 'dear account holder', 'valued custommer'
    ]
    features['hass_generic_greeting'] = 1 if any(
        greeting in text_lower for greeting in generic_greetings
    ) else 0
    
    if sender and reply_to:
        sender_domain = sender.split('@')[-1].lower() if '@' in sender else ''
        reply_domain = reply_to.split('@')[-1].lower() if '@' in reply_to else ''
        features['sender_reply_mismatch'] = 1 if(
            sender_domain != reply_domain and sender_domain and reply_domain
        ) else 0
    else:
        features['sender_reply_mismatch'] = 0
        
    
    features['money_symbol_count'] = raw_text.count('$') + text_lower.count('rs.') + text_lower.count('₹')
    
    return features

def extract_all_features(raw_text, url=None, sender=None, reply_to=None):
    """
    Master function: combine email + URL features into one dict.

    This dict gets converted to a numeric array and concatenated with the TF-IDF vector before feeding into Random Forest.
    """

    email_features =  extract_email_features(raw_text, sender, reply_to)

    if url:
        url_features = extract_url_features(url)
    else:
        url_features = extract_url_features("")
        
    all_features = {**email_features, **url_features}


    return all_features