import pandas as pd
import numpy as np
import joblib
import os
import json
import time
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix,
    classification_report
)
import re

from preprocessor import preprocess_text
from features import extract_all_features
from vectorizer import fit_vectorizer, save_vectorizers

DATA_PATH  = r"D:\Projects\Phishy\data\proccessed\final_dataset.csv"
MODELS_DIR = 'models'
RESULTS_PATH = 'models/training_results.json'

RANDOM_STATE = 42

def load_dataset(path):
    """
    Load the preprocessed dataset.
    Expects columns: 'texts', 'clean_text', 'label'
    """
    print("\n" + "=" * 60)
    print("STEP 1: Loading Dataset")
    print("=" * 60)
    
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Dataset not found at {path}\n"
            "Have you run prepare_dataset.py?"
        )
        
    df = pd.read_csv(path)
    print(f"Loaded {len(df)} emails")
    print(f"Columns: {len(df.columns)}")
    print(f"Label distribution:\n{df['label'].value_counts()}")
    
    return df

def extract_features_from_dataset(df):
    """
    Extract engineered features for every email in dataset.
    
    Returns list of feature dicts(one per email).
    This is the slow step - extract URL, text, domainfeatures.
    """
    print("\n" + "=" * 60)
    print("STEP 2: Extracting Engineered Features")
    print("="*60)
    
    url_pattern = re.compile(r'https?//\S+|www\. \S+')
    
    eng_features_list = []
    total = len(df)
    
    for i, row in df.iterrows():
        raw_text = row['text']
        
        urls = url_pattern.findall(raw_text)
        url = urls[0] if urls else None
        
        features = extract_all_features(raw_text)
        eng_features_list.append(features)
        
        processed = len(eng_features_list)
        if processed % 2000 == 0:
            print(f"    Processed {processed}/{total} emails...")
            
    print(f"    Feature extraction complete. {len(eng_features_list)} emails processed.")
    print(f"    Features per email: {len(eng_features_list[0])}")
    
    return eng_features_list

def split_dataset(df, eng_features_list):
    """
    Split into 80% training and 20% test sets.
    
    StraitifiedKFold ensures both splits have the same
    phishing/safe ratio as the full dataset.
    """
    print("\n" + "=" * 60)
    print("Step 3: Train/Test Split")
    print("=" * 60)
    
    clean_texts = df['clean_text'].tolist()
    labels = df['label'].tolist()
    
    (clean_train, clean_test,
     feat_train, feat_test,
     y_train, y_test) = train_test_split(
         clean_texts,
         eng_features_list,
         labels,
         test_size=0.2,
         random_state=RANDOM_STATE,
         stratify=labels
    )
     
    print(f"Training set:   {len(clean_train)} emails")
    print(f"Test set:       {len(clean_test)} emails")
    print(f"Train phishing: {sum(y_train)} / {len(y_train)}")
    print(f"Test phishing:  {sum(y_test)} / {len(y_test)}")
     
    return clean_train, clean_test, feat_train, feat_test, y_train, y_test

def  vectorize_training_data(clean_train, feat_train):
    """
    Fit TF-IDF + scaler on training data only.
    Returns fitted vectorizers + transformed training matrix.
    """
    print("\n" + "=" * 60)
    print("STEP 4: Vectorizing Training Data")
    print("=" * 60)
    
    tfidf, scaler, X_train, feature_names = fit_vectorizer(
        clean_train, feat_train
    )
    
    print(f"Training matrix shape: {X_train.shape}")

    return tfidf, scaler, X_train, feature_names

def train_model(X_train, y_train):
    """
    Train Random forest classifer on training data.
    Times the training for reporting.
    """
    print("\n" + "=" * 60)
    print("STEP 5: Training Random Forest")
    print("=" * 60)
    
    print("Intializing Random Forest with 200 tree...")
    print("This may take 2-5 minutes depending on the CPU...\n")
    
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=None,
        min_samples_split=5,
        min_samples_leaf=2,
        max_features='sqrt',
        class_weight='balanced',
        random_state=RANDOM_STATE,
        n_jobs=-1
    )
    
    start_time = time.time()
    
    model.fit(X_train, y_train)
    
    training_time = time.time() - start_time
    
    print(f" Training complete")
    print(f" Training time: {training_time:.1f} seconds")
    print(f" Tress trained: {model.n_estimators}")
    print(f" Feature count: {model.n_features_in_}")
    
    return model, training_time

def evaluate_model(model,tfidf,scaler,clean_test,feat_test,y_test):
    """
    Evaluate training model on held-out test set.
    Compute all metrics and prints confusion matrix.
    """
    print("\n" + "=" * 60)
    print("STEP 6: Evaluating Model")
    print("=" * 60)
    
    from vectorizer import transform_data
    
    X_test = transform_data(tfidf,scaler,clean_test,feat_test)
    
    y_pred = model.predict(X_test)
    
    y_pred_proba = model.predict_proba(X_test)[:,1]
    
    accuracy = accuracy_score(y_test, y_pred)
    
    precision = precision_score(y_test, y_pred,zero_division=0)
    recall = recall_score(y_test,y_pred,zero_division=0)
    f1 = f1_score(y_test,y_pred,zero_division=0)
    auc = roc_auc_score(y_test,y_pred_proba)
    
    cm = confusion_matrix(y_test,y_pred)
    tn,fp,fn,tp = cm.ravel()
    
    print(f"\n{'METRIC':<20} {'SCORE':<10} {'MEANING'}")
    print("-" * 60)
    print(f"{'Accuracy':<20} {accuracy:.4f}  {accuracy*100:.1f}% of all predictions correct")
    print(f"{'Precision':<20} {precision:.4f}     {precision*100:.1f}% of flagged emails were real phishing")
    print(f"{'Recall':<20} {recall:.4f}     {recall*100:.1f}% of phishing emails caught")
    print(f"{'F1 Score':<20} {f1:.4f}     Balance of precision + recall")
    print(f"{'AUC-ROC':<20} {auc:.4f}     Overall discrimination ability")

    print(f"\nCONFUSION MATRIX:")
    print(f"{'':20}  Predicted Safe  Predicted Phishing")
    print(f"  {'Actual Safe':<18}  {tn:^14}  {fp:^18}")
    print(f"  {'Actual Phishing':<18}  {fn:^14}  {tp:^18}")

    print(f"\nDETAILED BREAKDOWN:")
    print(f"  True Positives  (caught phishing):     {tp}")
    print(f"  True Negatives  (correctly safe):      {tn}")
    print(f"  False Positives (false alarms):        {fp}")
    print(f"  False Negatives (missed phishing):   {fn}")
    
    print(f"\nFULL CLASSIFICATION REPORT:")
    print(classification_report(
        y_test, y_pred,
        target_names=['Safe', 'Phishing']
    ))
    
    results = {
        'accuracy': round(accuracy, 4),
        'precision': round(precision, 4),
        'recall': round(recall, 4),
        'f1_score': round(f1, 4),
        'auc_roc': round(auc, 4),
        'true_positives': int(tp),
        'true_negatives': int(tn),
        'false_positives': int(fp),
        'false_negatives': int(fn),
        'test_set_size': len(y_test)
    }
    
    return results

def run_cross_validation(model,X_train, y_train):
    """
    Run 5-fold cross-validation to verify model consistency.
    Uses already-fitted model structure but re-evaluvates on split.
    """
    print("\n" + "=" * 60)
    print("STEP 7: Cross-Validation")
    print("=" * 60)
    
    print("Running 5-fold stratified cross-validation...")
    
    
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    
    y_train_array = np.array(y_train)
    cv_scores = cross_val_score(
        model, X_train, y_train_array,
        cv=cv,
        scoring='f1',
        n_jobs=-1
    )
    print(f"\nCross-Validation F1 Scores: ")
    for i, score in enumerate(cv_scores, 1):
       if np.isnan(score):
           print(f" Fold {i}: FAILED (empty fold - check data)")
       else:
           bar = '█' * int(score * 20)
           print(f" Fold {i}: {score:.4f} {bar}")

    valid_scores = cv_scores[~np.isnan(cv_scores)]

    if len(valid_scores) == 0:
        print("All")
        print(f"\n  Mean F1:  {cv_scores.mean():.4f}")
        print(f"  Std Dev:  {cv_scores.std():.4f}")

        if cv_scores.std() < 0.02:
            print("  ✅ Very consistent model (std < 0.02)")
        elif cv_scores.std() < 0.05:
            print("  ✅ Reasonably consistent model (std < 0.05)")
        else:
            print("  ⚠️  High variance detected — consider more data or tuning")
    return cv_scores

def analyze_feature_importance(model, feature_names, top_n=20):
    """
    Print top N most important features.
    This is the explainability component — critical for resume!
    """
    print("\n" + "=" * 60)
    print(f"STEP 8: TOP {top_n} MOST IMPORTANT FEATURES")
    print("=" * 60)

    importances = model.feature_importances_

    feature_importance_pairs = sorted(
        zip(importances, feature_names),
        reverse=True
    )[:top_n]

    print(f"\n{'Rank':<5} {'Feature':<35} {'Importance':<12} {'Bar'}")
    print("-" * 70)

    for rank, (importance, name) in enumerate(feature_importance_pairs, 1):
        bar = '█' * int(importance * 500)
        print(f"{rank:<5} {name:<35} {importance:.6f}     {bar}")

    return feature_importance_pairs



def save_all_artifacts(model, tfidf, scaler, feature_names,
                       metrics, cv_scores, training_time):
    """
    Save model + vectorizers + metadata to disk.

    After this function runs, the FastAPI backend can load
    everything and serve predictions without retraining.
    """
    print("\n" + "=" * 60)
    print("STEP 9: SAVING MODEL AND ARTIFACTS")
    print("=" * 60)

    os.makedirs(MODELS_DIR, exist_ok=True)

    model_path = os.path.join(MODELS_DIR, 'phishy_model.pkl')
    joblib.dump(model, model_path)
    model_size = os.path.getsize(model_path) / (1024*1024)
    print(f"✅ Model saved to {model_path} ({model_size:.1f} MB)")

    save_vectorizers(tfidf, scaler, feature_names, MODELS_DIR)

    results = {
        'model_name': 'Phishy Random Forest v1',
        'training_date': str(pd.Timestamp.now()),
        'training_time_seconds': round(training_time, 1),
        'model_params': {
            'n_estimators': 200,
            'max_features': 'sqrt',
            'min_samples_split': 5,
            'min_samples_leaf': 2,
            'class_weight': 'balanced'
        },
        'metrics': metrics,
        'cross_validation': {
            'mean_f1': round(cv_scores.mean(), 4),
            'std_f1': round(cv_scores.std(), 4),
            'all_folds': [round(s, 4) for s in cv_scores.tolist()]
        }
    }

    with open(RESULTS_PATH, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"✅ Training results saved to {RESULTS_PATH}")


 

if __name__ == "__main__":

    print("\n" + "█" * 60)
    print("█" + " " * 20 + "PHISHY TRAINING" + " " * 23 + "█")
    print("█" * 60)

    total_start = time.time()

    df                                              = load_dataset(DATA_PATH)
    eng_features_list                               = extract_features_from_dataset(df)
    clean_train, clean_test, feat_train, feat_test, y_train, y_test = split_dataset(df, eng_features_list)
    tfidf, scaler, X_train, feature_names          = vectorize_training_data(clean_train, feat_train)
    model, training_time                            = train_model(X_train, y_train)
    metrics                                         = evaluate_model(model, tfidf, scaler, clean_test, feat_test, y_test)
    cv_scores                                       = run_cross_validation(model, X_train, y_train)
    analyze_feature_importance(model, feature_names, top_n=20)
    save_all_artifacts(model, tfidf, scaler, feature_names, metrics, cv_scores, training_time)

    total_time = time.time() - total_start

    print("\n" + "█" * 60)
    print(f"  TRAINING COMPLETE in {total_time/60:.1f} minutes")
    print(f"  Accuracy:  {metrics['accuracy']*100:.1f}%")
    print(f"  Recall:    {metrics['recall']*100:.1f}%  (phishing caught)")
    print(f"  Precision: {metrics['precision']*100:.1f}%")
    print(f"  AUC-ROC:   {metrics['auc_roc']:.4f}")
    print("█" * 60)
    print("\nNext step: Run the FastAPI backend!")
    print("  cd backend && uvicorn main:app --reload")