import pandas as pd
import numpy as np

print("Starting data cleaning....")

df = pd.read_csv('D:\Projects\Phishy\dataset\phishing_email.csv')
original_size = len(df)
print(f"Orginal dataset size: {original_size} rows")

df.columns = df.columns.str.lower().str.strip()

column_mapping = {
    'email_text': 'text',
    'body': 'text',
    'content': 'text',
    'message': 'text',
    'class': 'label',
    'spam': 'label',
    'target': 'label'
}

df.rename(columns={
    k: v for k, v in column_mapping.items()
    if k in df.columns
}, inplace=True)

print(f"Columns after standardization: {list(df.columns)}")


df = df[['text', 'label']]

before = len(df)
df.dropna(subset=['text'],inplace=True)
after = len(df)
print(f"Removed {before - after} rows with missing text")

before = len(df)
df.drop_duplicates(subset=['text'], keep='first',inplace=True)
after = len(df)
print(f"Removed {before - after} duplicate rows")


unique_labels = df['label'].unique()
print(f"Unique label values found: {unique_labels}")

label_mapping = {
    'phishing': 1, 'spam': 1, 'malicious': 1,'1': 1, 1: 1,
    'safe': 0, 'ham': 0, 'legitimate': 0, '0':0, 0: 0
}
df['label'] = df['label'].map(label_mapping)

before = len(df)
df.dropna(subset=['label'], inplace=True)
after = len(df)
print(f"Removed {before - after} rows with unrecognized labels")

df['label'] = df['label'].astype(int)

before = len(df)
df = df[df['text'].str.len()>=20]
after = len(df)
print(f"Removed { before - after} rows with text too short (<20 characters)")

label_counts = df['label'].value_counts()
print(f"\nLabel distribution after cleaning:")
print(f"Safe (0):      {label_counts[0]}")
print(f"Phishing (1):  {label_counts[1]}")

ratio = label_counts[0]/label_counts[1]

if ratio > 3 or ratio < 0.33:
    print("Imbalanced dataset detected.Balancing..")
    
    min_count = min(label_counts[0], label_counts[1])
    
    safe_df = df[df['label'] == 0].sample(n=min_count, random_state=42)
    phishing_df = df[df['label'] == 1].sample(n=min_count, random_state=42)
    
    df = df.sample(frac=1, random_state = 42).reset_index(drop=True)
    
    print(f"Balanced to {min_count} sample per class")
else:
    print("Dataset is already balanced")
    
    
print("\n" + "=" * 50)
print("Cleaning Complete")
print("=" * 50)
print(f"Original rows:  {original_size}")
print(f"Clean rows:   {len(df)}")
print(f"Removed:   {original_size - len(df)} rows total")
print(f"\nFinal label distibuution: ")
print(df['label'].value_counts())

df.to_csv('D:\Projects\Phishy\data\proccessed/cleaned_emails.csv',index=False)
print(f"\n Clean dataset saved")