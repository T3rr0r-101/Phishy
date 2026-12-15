

import pandas as pd
from preprocessor import preprocess_dataframe

print("Loading cleaned dataset...")


df = pd.read_csv('../data/proccessed/cleaned_emails.csv')
print(f"Loaded {len(df)} emails")


print("\nBEFORE preprocessing:")
print(df['text'].iloc[0][:200])


df = preprocess_dataframe(df, text_column='text')


print("\nAFTER preprocessing:")
print(df['clean_text'].iloc[0])


df.to_csv('../data/proccessed/final_dataset.csv', index=False)

print("\n Final dataset saved to data/processed/final_dataset.csv")
print(f"Columns: {list(df.columns)}")
print(f"Total rows: {len(df)}")