import pandas as pd
import numpy as np

df = pd.read_csv('D:\Projects\Phishy\dataset\phishing_email.csv')

print("=" * 50)
print("DATASET OVERVIEW")
print("=" * 50)

print(f"Total emails: {df.shape[0]}")
print(f"Total columns: {df.shape[1]}")
print(f"Column names: {list(df.columns)}")

print("\n" + "=" * 50)
print("FIRST 5 ROWS")
print("=" * 50)

print(df.head(5))

print("\n" + "=" * 50)
print("LABEL DISTRIBUTION")
print("=" * 50)

label_counts = df['label'].value_counts()

print(f"Safe emails (0): {label_counts[0]}")
print(f"Phishing emails (1): {label_counts[1]}")
print(f"Ratio: {label_counts[0]/label_counts[1]:.2f}:1")

if label_counts[0] / label_counts[1] > 3:
    print("Dataset imbalanced")
else:
    print("Dataset balanced")
    
print("\n" + "=" * 50)
print("Missing Values")
print("=" * 50)

missing = df.isnull().sum()
print(missing)

if missing.sum() == 0:
    print("No missing values found")
else:
    print(f" Found {missing.sum()} missing values - need to clean")
    
    
print("\n" + "=" * 50)    
print("Duplicate Rows")
print("=" * 50)

duplicates = df.duplicated().sum()
print(f"Duplicate rows: {duplicates}")

if duplicates > 0:
    print(f" Found {duplicates} duplicates")
else:
    print("No duplicates found")
    
print("\n" + "=" * 50)
print("TEXT LENGTH ANALYSIS")
print("=" * 50)

df['text_length'] = df['text'].apply(len)


avg_length = df.groupby('label')['text_length'].mean()

print(f"Avg length of Safe emails: {avg_length[0]:.2f} characters")
print(f"Avg length of Phishing emails: {avg_length[1]:.2f} characters")

print("\n" + "=" * 50)
print("Sample Phishing Emails")
print("=" * 50)

phishing_samples = df[df['label'] == 1]['text'].head(3)

for i, email in enumerate(phishing_samples, 1):
    print(f"\n--- Phishing Example {i} ---")
    
    print(email[:300])
    
    
    
print("\n" + "=" * 50)
print("Sample Safe Emails")
print("=" * 50)

safe_samples = df[df['label'] == 0]['text'].head(3)

for i, email in enumerate(safe_samples,1):
    print(f"\n--- Safe Examples {i} ---")
    print(email[:300])
    
print("\n" + "=" * 50)
print("EXPLORATION COMPLETE")
print("=" * 50)