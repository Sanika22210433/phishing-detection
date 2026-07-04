"""
PhishGuard — ML Model Training Script
══════════════════════════════════════

This script:
  1. Loads phishing dataset (CSV) or generates a synthetic one for demo purposes
  2. Extracts numeric + TF-IDF features from URLs / text
  3. Trains a Random Forest classifier inside a sklearn Pipeline
  4. Evaluates the model with classification report + confusion matrix
  5. Saves model.pkl (and optionally vectorizer.pkl) to the ml_model/ directory

Dataset
-------
Expected CSV columns:
    url     (str)  The URL or text sample
    label   (int)  0 = safe, 1 = phishing

Recommended public datasets:
    • Kaggle — "Web page Phishing Detection Dataset"
    • PhishTank open API
    • UCI Phishing Websites Dataset

Usage
-----
    # With a real dataset:
    python train.py --dataset data/phishing_dataset.csv

    # Demo mode (synthetic data):
    python train.py --demo
"""

import os
import sys
import argparse
import logging

import numpy  as np
import pandas as pd
import joblib

from sklearn.ensemble         import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model     import LogisticRegression
from sklearn.pipeline         import Pipeline, FeatureUnion
from sklearn.preprocessing    import StandardScaler
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection  import train_test_split, cross_val_score
from sklearn.metrics          import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
)
from sklearn.base import BaseEstimator, TransformerMixin

# Make sure the backend app is importable so we can reuse FeatureExtractor
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

# Inline copy of FeatureExtractor (avoids Flask import when running standalone)
# If running inside the full backend context, import from app.ml.feature_extractor
try:
    from app.ml.feature_extractor import FeatureExtractor
except ImportError:
    # Fallback: minimal inline implementation
    import re, math, string
    from urllib.parse import urlparse

    PHISHING_KEYWORDS = [
        "verify","account","update","login","signin","secure","bank",
        "password","credential","confirm","suspend","urgent","alert",
        "click here","limited time","act now","expires","paypal","amazon",
    ]
    URGENCY_WORDS = ["urgent","immediately","action required","warning","critical","expires"]
    SUSPICIOUS_TLDS = {".tk",".ml",".ga",".cf",".gq",".xyz",".top",".club",".online",".site"}
    BRAND_NAMES = ["paypal","ebay","amazon","apple","microsoft","google","netflix","facebook"]

    def _entropy(s):
        if not s: return 0.0
        freq = {}
        for c in s: freq[c] = freq.get(c, 0) + 1
        n = len(s)
        return -sum((f/n)*math.log2(f/n) for f in freq.values())

    class FeatureExtractor:
        def extract(self, text, input_type="url"):
            feats = {}
            lower = text.lower()
            if input_type == "url":
                parsed   = urlparse(text if "://" in text else "http://"+text)
                hostname = parsed.hostname or ""
                parts    = [p for p in hostname.split(".") if p]
                feats.update({
                    "url_length":        len(text),
                    "hostname_len":      len(hostname),
                    "path_len":          len(parsed.path or ""),
                    "query_len":         len(parsed.query or ""),
                    "num_subdomains":    max(len(parts)-2,0),
                    "num_dots":          text.count("."),
                    "num_hyphens":       text.count("-"),
                    "num_underscores":   text.count("_"),
                    "num_slashes":       text.count("/"),
                    "num_at_signs":      text.count("@"),
                    "num_equals":        text.count("="),
                    "num_ampersands":    text.count("&"),
                    "num_percent":       text.count("%"),
                    "num_special_chars": text.count("-")+text.count("_")+text.count("@"),
                    "has_ip_address":    int(bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$",hostname))),
                    "uses_https":        int(parsed.scheme=="https"),
                    "has_suspicious_tld":int(("."+parts[-1]) in SUSPICIOUS_TLDS if parts else 0),
                    "has_brand_name":    int(any(b in hostname and not hostname.endswith(f"{b}.com") for b in BRAND_NAMES)),
                    "is_shortened":      int(hostname in {"bit.ly","tinyurl.com","goo.gl"}),
                    "hostname_entropy":  _entropy(hostname),
                    "digit_ratio":       sum(c.isdigit() for c in hostname)/len(hostname) if hostname else 0,
                })
            feats.update({
                "text_length":              len(text),
                "word_count":               len(re.findall(r"\b\w+\b",lower)),
                "suspicious_keyword_count": sum(1 for k in PHISHING_KEYWORDS if k in lower),
                "urgency_score":            sum(1 for w in URGENCY_WORDS if w in lower),
                "url_count":                len(re.findall(r"https?://\S+|www\.\S+",text)),
                "exclamation_count":        text.count("!"),
                "caps_ratio":               sum(c.isupper() for c in text)/len(text) if text else 0,
                "num_digits":               sum(c.isdigit() for c in text),
                "num_punctuation":          sum(c in string.punctuation for c in text),
            })
            return feats

        def _feature_keys(self):
            return [
                "url_length","hostname_len","path_len","query_len","num_subdomains",
                "num_dots","num_hyphens","num_underscores","num_slashes","num_at_signs",
                "num_equals","num_ampersands","num_percent","num_special_chars",
                "has_ip_address","uses_https","has_suspicious_tld","has_brand_name",
                "is_shortened","hostname_entropy","digit_ratio",
                "text_length","word_count","suspicious_keyword_count","urgency_score",
                "url_count","exclamation_count","caps_ratio","num_digits","num_punctuation",
            ]

        def to_vector(self, feats):
            return np.array([float(feats.get(k,0)) for k in self._feature_keys()], dtype=np.float32)


logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
logger = logging.getLogger(__name__)

# ── Custom sklearn transformer ────────────────────────────────────────────────

class HandcraftedFeatures(BaseEstimator, TransformerMixin):
    """Transforms raw URL/text strings into a numeric feature matrix."""

    def __init__(self, input_type="url"):
        self.input_type = input_type
        self._extractor = FeatureExtractor()

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return np.vstack([
            self._extractor.to_vector(
                self._extractor.extract(str(x), self.input_type)
            )
            for x in X
        ])


# ── Synthetic dataset generator ───────────────────────────────────────────────

def generate_synthetic_dataset(n_samples: int = 5000) -> pd.DataFrame:
    """
    Generate a balanced synthetic phishing/safe URL dataset for demo purposes.
    NOT suitable as a replacement for a real labelled dataset.
    """
    rng = np.random.default_rng(42)

    safe_templates = [
        "https://www.{domain}.com/{path}",
        "https://{domain}.org/{path}",
        "https://shop.{domain}.com/{path}",
    ]
    phishing_templates = [
        "http://{domain}-verify.{tld}/login?redirect={path}",
        "http://{ip}/secure/{domain}/{path}",
        "https://{domain}.{tld}/account-suspended?token={token}",
        "http://www.{domain}-update.tk/confirm/{path}",
    ]

    legit_domains   = ["google","github","amazon","microsoft","apple","openai","wikipedia"]
    random_domains  = ["xk3f","p9zq","ab7y","mxv2","qr5t","zfp8"]
    tlds            = ["tk","ml","xyz","top","club","ga"]
    paths           = ["home","about","products","login","dashboard","settings"]

    records = []
    for _ in range(n_samples // 2):
        d = rng.choice(legit_domains)
        p = rng.choice(paths)
        t = rng.choice(safe_templates)
        records.append({"url": t.format(domain=d, path=p), "label": 0})

    for _ in range(n_samples // 2):
        d = rng.choice(legit_domains + random_domains)
        p = rng.choice(paths)
        tld = rng.choice(tlds)
        ip  = f"{rng.integers(1,255)}.{rng.integers(1,255)}.{rng.integers(1,255)}.{rng.integers(1,255)}"
        tok = "".join(rng.choice(list("abcdef0123456789"), 16))
        t   = rng.choice(phishing_templates)
        records.append({
            "url":   t.format(domain=d, path=p, tld=tld, ip=ip, token=tok),
            "label": 1,
        })

    df = pd.DataFrame(records).sample(frac=1, random_state=42).reset_index(drop=True)
    logger.info("Generated synthetic dataset  shape=%s", df.shape)
    return df


# ── Training ──────────────────────────────────────────────────────────────────

def train(dataset_path: str | None = None, demo: bool = False, model_type: str = "rf"):
    """
    Main training routine.

    Parameters
    ----------
    dataset_path  Path to a CSV file with columns [url, label]
    demo          If True, use the synthetic dataset regardless of dataset_path
    model_type    "rf" (Random Forest) | "lr" (Logistic Regression) | "gb" (Gradient Boost)
    """
    # 1. Load data
    if demo or dataset_path is None:
        logger.info("Using synthetic demo dataset…")
        df = generate_synthetic_dataset()
    else:
        logger.info("Loading dataset from %s…", dataset_path)
        df = pd.read_csv(dataset_path)

    # Normalise column names
    df.columns = df.columns.str.lower().str.strip()
    url_col    = next((c for c in df.columns if c in ("url","text","input","sample")), df.columns[0])
    lbl_col    = next((c for c in df.columns if c in ("label","class","phishing","target")), df.columns[-1])

    df = df[[url_col, lbl_col]].rename(columns={url_col: "url", lbl_col: "label"})
    df = df.dropna().reset_index(drop=True)
    df["label"] = df["label"].astype(int)

    logger.info("Dataset loaded  shape=%s  phishing=%.1f%%",
                df.shape, df["label"].mean() * 100)

    # 2. Train / test split
    X_train, X_test, y_train, y_test = train_test_split(
        df["url"], df["label"], test_size=0.2, random_state=42, stratify=df["label"]
    )

    # 3. Build pipeline
    # Combine hand-crafted numeric features + TF-IDF character n-grams
    feature_union = FeatureUnion([
        ("handcrafted", HandcraftedFeatures(input_type="url")),
        ("tfidf",       TfidfVectorizer(
            analyzer      = "char_wb",
            ngram_range   = (3, 5),
            max_features  = 3000,
            sublinear_tf  = True,
        )),
    ])

    # Choose classifier
    classifiers = {
        "rf": RandomForestClassifier(
            n_estimators     = 200,
            max_depth        = None,
            min_samples_leaf = 2,
            class_weight     = "balanced",
            random_state     = 42,
            n_jobs           = -1,
        ),
        "lr": LogisticRegression(
            C            = 1.0,
            max_iter     = 500,
            class_weight = "balanced",
            random_state = 42,
        ),
        "gb": GradientBoostingClassifier(
            n_estimators     = 150,
            learning_rate    = 0.1,
            max_depth        = 5,
            random_state     = 42,
        ),
    }

    clf = classifiers.get(model_type, classifiers["rf"])
    logger.info("Using classifier: %s", clf.__class__.__name__)

    pipeline = Pipeline([
        ("features",   feature_union),
        ("scaler",     StandardScaler(with_mean=False)),
        ("classifier", clf),
    ])

    # 4. Train
    logger.info("Training…")
    pipeline.fit(X_train, y_train)

    # 5. Evaluate
    y_pred  = pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)[:, 1]

    logger.info("\n%s", classification_report(y_test, y_pred,
                                               target_names=["safe", "phishing"]))

    cm  = confusion_matrix(y_test, y_pred)
    auc = roc_auc_score(y_test, y_proba)
    logger.info("Confusion matrix:\n%s", cm)
    logger.info("ROC-AUC score: %.4f", auc)

    # Cross-validation (only for smaller datasets)
    if len(df) <= 20_000:
        cv_scores = cross_val_score(pipeline, df["url"], df["label"],
                                    cv=5, scoring="roc_auc", n_jobs=-1)
        logger.info("5-fold CV ROC-AUC: %.4f ± %.4f", cv_scores.mean(), cv_scores.std())

    # 6. Save
    out_dir    = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(out_dir, "model.pkl")
    joblib.dump(pipeline, model_path)
    logger.info("Model saved → %s", model_path)

    return pipeline


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train PhishGuard ML model")
    parser.add_argument("--dataset", type=str, default=None,
                        help="Path to phishing CSV dataset")
    parser.add_argument("--demo",   action="store_true",
                        help="Use synthetic dataset for testing")
    parser.add_argument("--model",  type=str, default="rf",
                        choices=["rf", "lr", "gb"],
                        help="Classifier type: rf | lr | gb")
    args = parser.parse_args()

    train(dataset_path=args.dataset, demo=args.demo, model_type=args.model)
