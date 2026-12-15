import re
import time
import threading
from datetime import datetime, timezone
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout

import whois

LOOKUP_TIMEOUT_SECONDS = 8
CACHE_TTL_SUCCESS = 24 * 60 * 60
CACHE_TTL_FAILURE = 5 * 60
MIN_SECONDS_BETWEEN_LOOKUPS = 1.0

MULTI_PART_TLDS = {"co.uk", "org.uk", "ac.uk", "co.in", "org.in", "com.au", "co.jp"}

IP_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
DOMAIN_RE = re.compile(r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9-]{2,63}$")

_cache = {}
_cache_lock = threading.Lock()
_rate_lock = threading.Lock()
_last_lookup_time = 0.0
_executor = ThreadPoolExecutor(max_workers=4)

def extract_registered_domain(url):
    """
    "http://login.sbi-secure.xyz/verify?x=1" -> "sbi-secure.xyz"
    Returns None for empty input, raw IP addresses, or invalid hostnames.
    The regex check also stops weird input from reaching the WHOIS client.
    """
    if not url or not isinstance(url, str):
        return None
    url = url.strip()
    if "://" not in url:
        url = "http://" + url
    try:
        host = urlparse(url).hostname
    except ValueError:
        return None
    if not host:
        return None
    
    host = host.lower().strip(".")
    if IP_RE.match(host) or not DOMAIN_RE.match(host):
        return None
    
    parts = host.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in MULTI_PART_TLDS:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])

def _to_datetime(value):
    """
    WHOIS dates are messy: a datetime, a LIST of datetimes, None, or text.
    Normalize to one timezone-aware datetime (earliest one if a list).
    """
    if isinstance(value, list):
        dates = [d for d in (_to_datetime(v) for v in value) if d]
        return min(dates) if dates else None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return None

def _cache_get(domain):
    with _cache_lock:
        entry = _cache.get(domain)
        if entry and entry[0] > time.time():
            return entry[1]
        _cache.pop(domain, None)
    return None

def _cache_set(domain, result, ttl):
    with _cache_lock:
        _cache[domain] = (time.time() + ttl, result)
        
def _raw_lookup(domain):
    """Runs inside a worker thread. Enforces the minimum gap between lookups."""
    global _last_lookup_time
    with _rate_lock:
        wait = MIN_SECONDS_BETWEEN_LOOKUPS - (time.time() - _last_lookup_time)
        if wait > 0:
            time.sleep(wait)
        _last_lookup_time = time.time()
    return whois.whois(domain)


def lookup_domain(url):
    """
    Main entry point. NEVER raises: always returns a dict.
    On any failure, 'available' is False and 'error' says why.
    """
    domain = extract_registered_domain(url)
    result = {
        "domain": domain,
        "available": False,
        "domain_age_days": None,
        "registration_length_days": None,
        "days_until_expiry": None,
        "registrar": None,
        "from_cache": False,
        "error": None,
    }

    if domain is None:
        result["error"] = "no_valid_domain"
        return result

    cached = _cache_get(domain)
    if cached:
        return {**cached, "from_cache": True}

    try:
        future = _executor.submit(_raw_lookup, domain)
        data = future.result(timeout=LOOKUP_TIMEOUT_SECONDS)
    except FuturesTimeout:
        result["error"] = "timeout"
        _cache_set(domain, result, CACHE_TTL_FAILURE)
        return result
    except Exception as e:
        result["error"] = f"lookup_failed: {type(e).__name__}"
        _cache_set(domain, result, CACHE_TTL_FAILURE)
        return result

    created = _to_datetime(getattr(data, "creation_date", None))
    expires = _to_datetime(getattr(data, "expiration_date", None))
    registrar = getattr(data, "registrar", None)
    if isinstance(registrar, list):
        registrar = registrar[0] if registrar else None

    if created is None:
        
        result["error"] = "no_creation_date"
        _cache_set(domain, result, CACHE_TTL_FAILURE)
        return result

    now = datetime.now(timezone.utc)
    result["available"] = True
    result["registrar"] = str(registrar) if registrar else None
    result["domain_age_days"] = max(0, (now - created).days)
    if expires:
        result["days_until_expiry"] = (expires - now).days
        result["registration_length_days"] = (expires - created).days

    _cache_set(domain, result, CACHE_TTL_SUCCESS)
    return result


def whois_risk_from_info(info):
    """
    Convert WHOIS data into (risk_bonus, flags).
    Only ever ADDS risk. Old domains get no discount because
    hacked legitimate sites are used for phishing too.
    """
    if not info.get("available"):
        return 0, []   # missing data is not penalized

    bonus, flags = 0, []
    age = info["domain_age_days"]

    if age < 30:
        bonus += 20
        flags.append(f" Domain registered only {age} day(s) ago")
    elif age < 90:
        bonus += 10
        flags.append(f" Young domain ({age} days old)")
    elif age < 365:
        bonus += 5
        flags.append(f" Domain is less than a year old ({age} days)")

    length = info.get("registration_length_days")
    expiry = info.get("days_until_expiry")
    if length is not None and expiry is not None and length <= 366 and expiry < 60:
        bonus += 5
        flags.append(" Short registration that expires soon")

    return bonus, flags 