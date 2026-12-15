from features import extract_url_features, extract_email_features, extract_all_features

print("=" * 60)
print("URL FEATURE EXTRACTION TEST")
print("=" * 60)


phishing_url = "http://secure-paypal-login-verify.xyz/account@evil.tk"
print(f"\nURL: {phishing_url}")
print("=" * 40)
features = extract_url_features(phishing_url)
for key, value in features.items():
    print(f"{key:30}: {value}")
    
    
safe_url = "https://www.paypal.com/signin"
print(f"\n\nURL: {safe_url}")
print("-" * 40)
features = extract_url_features(safe_url)
for key, value in features.items():
    print(f"{key:30}: {value}")
    
print("\n" + "=" * 60)
print("EMAIL FEAATURE EXTRACTION TEST")
print("=" * 60)

phishing_email = """
Dear Customer,
Your ACCOUNT has been SUSPENDED!!!
Click HERE IMMEDIATELY to verify: http://fake-bank.xyz/login
Act NOW or lose access within 24 hours!!!
"""

print(f"\nEmail: {phishing_email[:80]}...")
print("-" * 40)
features = extract_email_features(
    phishing_email,
    sender="support@realbank.com",
    reply_to="sccammer@randomdomain.xyz"
)
for key, value in features.items():
    print(f"{key:30}: {value}")
