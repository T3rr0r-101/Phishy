import numpy as np
import joblib
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from scipy.sparse import hstack, csr_matrix


def create_tfidf_vectorizer():
    return TfidfVectorizer(
        max_features=3000,
        ngram_range=(1, 2),
        min_df=1,
        max_df=0.95,
        sublinear_tf=True,
        strip_accents="unicode",
        analyzer="word",
        token_pattern=r"\b[a-zA-Z]{2,}\b"
    )


def fit_vectorizer(clean_texts, engineered_features_list):
    print("Fitting TF-IDF vectorizer on training data...")

    tfidf = create_tfidf_vectorizer()
    X_tfidf = tfidf.fit_transform(clean_texts)

    print(f"TF-IDF matrix shape: {X_tfidf.shape}")
    print(f"Vocabulary size: {len(tfidf.vocabulary_)}")

    feature_names_eng = sorted(engineered_features_list[0].keys())

    X_engineered = np.array([
        [sample[feat] for feat in feature_names_eng]
        for sample in engineered_features_list
    ])

    print(f"Engineered features shape: {X_engineered.shape}")

    scaler = StandardScaler()
    X_eng_scaled = scaler.fit_transform(X_engineered)
    X_eng_sparse = csr_matrix(X_eng_scaled)

    X_combined = hstack([X_tfidf, X_eng_sparse])

    print(f"Final combined matrix shape: {X_combined.shape}")
    print(f"Total features per email: {X_combined.shape[1]}")

    tfidf_feature_names = tfidf.get_feature_names_out().tolist()
    all_feature_names = tfidf_feature_names + feature_names_eng

    print("Vectorizers fitted successfully.")

    return tfidf, scaler, X_combined, all_feature_names


def transform_data(tfidf, scaler, clean_texts, engineered_features_list):
    X_tfidf = tfidf.transform(clean_texts)

    feature_names_eng = sorted(engineered_features_list[0].keys())

    X_engineered = np.array([
        [sample[feat] for feat in feature_names_eng]
        for sample in engineered_features_list
    ])

    X_eng_scaled = scaler.transform(X_engineered)
    X_eng_sparse = csr_matrix(X_eng_scaled)

    X_combined = hstack([X_tfidf, X_eng_sparse])

    return X_combined


def save_vectorizers(tfidf, scaler, feature_names, models_dir="models"):
    os.makedirs(models_dir, exist_ok=True)

    tfidf_path = os.path.join(models_dir, "tfidf_vectorizer.pkl")
    scaler_path = os.path.join(models_dir, "feature_scaler.pkl")
    feature_path = os.path.join(models_dir, "feature_names.pkl")

    joblib.dump(tfidf, tfidf_path)
    print(f"TF-IDF vectorizer saved to {tfidf_path}")

    joblib.dump(scaler, scaler_path)
    print(f"Scaler saved to {scaler_path}")

    joblib.dump(feature_names, feature_path)
    print(f"Feature names saved to {feature_path}")


def load_vectorizers(models_dir="models"):
    tfidf_path = os.path.join(models_dir, "tfidf_vectorizer.pkl")
    scaler_path = os.path.join(models_dir, "feature_scaler.pkl")
    feature_path = os.path.join(models_dir, "feature_names.pkl")

    for path in [tfidf_path, scaler_path, feature_path]:
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Required file not found: {path}\n"
                f"Have you run train.py yet?"
            )

    tfidf = joblib.load(tfidf_path)
    scaler = joblib.load(scaler_path)
    feature_names = joblib.load(feature_path)

    print(f"Vectorizers loaded from {models_dir}/")

    return tfidf, scaler, feature_names


def vectorize_single(tfidf, scaler, clean_text, eng_features_dict):
    X_tfidf = tfidf.transform([clean_text])

    feature_names_eng = sorted(eng_features_dict.keys())

    X_engineered = np.array([
        [eng_features_dict[feat] for feat in feature_names_eng]
    ])

    X_eng_scaled = scaler.transform(X_engineered)
    X_eng_sparse = csr_matrix(X_eng_scaled)

    X_combined = hstack([X_tfidf, X_eng_sparse])

    return X_combined