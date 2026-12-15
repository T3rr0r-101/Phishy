import pandas as pd
from preprocessor import preprocess_text
from features import extract_all_features
from vectorizer import fit_vectorizer, transform_data, vectorize_single

print("=" * 60)
print("VECTORIZER TEST")
print("=" * 60)

raw_emails = [
    "Click here to verify your account immediately. Visit http://fake-sbi.xyz",
    "Dear Customer, your account is suspended! Act NOW: http://bit.ly/abc123",
    "Win FREE prize money!!! CLICK HERE NOW for your reward!!!",
    "Hi Sarah, meeting rescheduled to 3pm Tuesday. See you then.",
    "Please find attached the Q3 report as requested. Best regards, John",
    "Your Amazon order #4521 has been shipped. Expected delivery Monday.",
    "URGENT: Your SBI account will be deleted! Verify immediately: http://sbi-login.tk",
    "Team lunch is moved to Friday. Let me know if that works for everyone."
]

labels = [1, 1, 1, 0, 0, 0, 1, 0]

print("\nStep 1: preprocessing text...")
clean_texts = [preprocess_text(email) for email in raw_emails]

for i, (raw, clean) in enumerate(zip(raw_emails, clean_texts)):
    print(f" Email {i+1}: {raw[:50]:50} → {clean[:40]}")
    
print("\nStep 2: Extracting engineered features...")
import re
url_pattern = re.compile(r'https?://\S+|www\. \S+')

eng_features = []
for email in raw_emails:
    urls = url_pattern.findall(email)
    url = urls[0] if urls else None
    features = extract_all_features(email, url=url)
    eng_features.append(features)
    
print(f" Engineered features per email: {len(eng_features[0])}")
print(f" Sample features for Email 1:")
for k, v in list(eng_features[0].items())[:5]:
    print(f"    {k}: {v}")
    
    
print("\nStep 3: Fitting vectorizers on training data..")
tfidf, scaler, X_combined, feature_names = fit_vectorizer(
    clean_texts, eng_features
)

print(f"\n Final training matrix shape: {X_combined.shape}")
print(f"  Total feature names: {len(feature_names)}")
print(f"  First 10 TF-IDF features: {feature_names[:10]}")
print(f"  Last 5 features (engineered): {feature_names[-5:]}")

print("\nStep 4: Testing single email prediction pipeline...")

new_email = "Your PayPal account has been LIMITED. Verify now: http://paypal-verify.xyz"
new_url = "http://paypal-verify.xyz"

clean = preprocess_text(new_email)
feats = extract_all_features(new_email, url=new_url)
X_single = vectorize_single(tfidf, scaler,clean, feats)

print(f"    New email: {new_email}")
print(f"    Clean text: {clean}")
print(f"    Non-zero elements in vector: {X_single.nnz}")

print("\nStep 5: Top TF-IDF words analysis...")

import numpy as np

X_tfidf_only = tfidf.transform(clean_texts)
tfidf_vocab = tfidf.get_feature_names_out()

phishing_indices = [i for i, l in enumerate(labels) if l == 1]
safe_indices = [i for i, l in enumerate(labels) if l == 0]

phishing_tfidf = X_tfidf_only[phishing_indices].toarray().mean(axis=0)
safe_tfidf = X_tfidf_only[safe_indices].toarray().mean(axis=0)

top_phishing_idx = phishing_tfidf.argsort()[-10:][::-1]
print("\n  Top words in PHISHING emails: ")
for idx in top_phishing_idx:
    print(f"    '{tfidf_vocab[idx]}': {phishing_tfidf[idx]:.4f}")
    
top_safe_idx = safe_tfidf.argsort()[-10:][::-1]
print("\n Top words in SAFE emails:")
for idx in top_safe_idx:
    print(f"    '{tfidf_vocab[idx]}': {safe_tfidf[idx]:.4f}")
    
print("\n" + "=" * 60)
print("VECTORIZER TEST COMPLETE")
print("=" * 60)