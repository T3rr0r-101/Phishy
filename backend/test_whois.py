from whois_lookup import extract_registered_domain, lookup_domain, whois_risk_from_info

print("--- Domain extraction ---")
for u in ["http://login.sbi-secure.xyz/verify?x=1", "https://www.bbc.co.uk/news",
          "http://192.168.1.1/login", "not a url", ""]:
    print(f"{u!r:45} -> {extract_registered_domain(u)}")

print("\n--- Live lookups ---")
for u in ["https://www.google.com", "https://github.com", "http://this-domain-should-not-exist-98765.com"]:
    info = lookup_domain(u)
    print(info)
    print("  risk:", whois_risk_from_info(info))

print("\n--- Cache test (second call should be instant) ---")
import time
t = time.time(); lookup_domain("https://www.google.com")
print(f"Cached lookup took {(time.time()-t)*1000:.1f} ms")

print("\n--- Simulated brand-new domain ---")
fake = {"available": True, "domain_age_days": 3,
        "registration_length_days": 365, "days_until_expiry": 40}
print(whois_risk_from_info(fake))