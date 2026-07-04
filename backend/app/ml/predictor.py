"""
PhishingPredictor
─────────────────
Loads the trained scikit-learn pipeline (model.pkl) and runs inference on
URLs, email bodies, and raw messages.

The predictor first extracts hand-crafted features and feeds them—together
with a TF-IDF character n-gram representation—into a stacked pipeline that
was trained in ml_model/train.py.
"""

import os
import re
import math
import logging
from urllib.parse import urlparse
from typing import Dict, Any

import joblib
import numpy as np

from app.ml.feature_extractor import FeatureExtractor

logger = logging.getLogger(__name__)


class PhishingPredictor:
    """
    Wraps a trained model and exposes a single predict() method.

    Parameters
    ----------
    model_path      Path to the serialised sklearn pipeline (model.pkl).
    vectorizer_path Optional separate TF-IDF vectorizer (vectorizer.pkl).
                    Not required when the vectorizer is embedded inside the pipeline.
    """

    def __init__(self, model_path: str, vectorizer_path: str | None = None):
        self.model_path      = os.path.abspath(model_path)
        self.vectorizer_path = vectorizer_path
        self._model          = None
        self._vectorizer     = None
        self._extractor      = FeatureExtractor()
        self._load()

    # ── Private ───────────────────────────────────────────────────────────────

    def _load(self):
        """Load the model (and optionally a separate vectorizer) from disk."""
        if not os.path.exists(self.model_path):
            logger.warning(
                "model.pkl not found at %s — using rule-based fallback.",
                self.model_path,
            )
            self._model = None
            return

        self._model = joblib.load(self.model_path)
        logger.info("Model loaded from %s", self.model_path)

        if self.vectorizer_path and os.path.exists(self.vectorizer_path):
            self._vectorizer = joblib.load(self.vectorizer_path)
            logger.info("Vectorizer loaded from %s", self.vectorizer_path)

    # ── Public ────────────────────────────────────────────────────────────────

    def predict(self, input_data: str, input_type: str) -> Dict[str, Any]:
        """
        Run phishing detection.

        Parameters
        ----------
        input_data  The raw URL / email / message string.
        input_type  "url" | "email" | "message"

        Returns
        -------
        dict with keys:
            label       "safe" | "phishing"
            confidence  float 0–1  (probability of the predicted class)
            features    dict of extracted feature values
        """
        features = self._extractor.extract(input_data, input_type)

        if self._model is None:
            return self._rule_based_fallback(input_data, input_type, features)

        feature_vector = self._extractor.to_vector(features)

        # Some pipelines embed a vectorizer for raw text; others expect only
        # numeric features. We handle both:
        if self._vectorizer is not None:
            text_vec   = self._vectorizer.transform([input_data]).toarray()
            X          = np.hstack([feature_vector.reshape(1, -1), text_vec])
        else:
            X          = feature_vector.reshape(1, -1)

        pred_class = int(self._model.predict(X)[0])          # 0=safe, 1=phishing
        proba      = self._model.predict_proba(X)[0]
        confidence = float(proba[pred_class])

        label = "phishing" if pred_class == 1 else "safe"
        return {"label": label, "confidence": confidence, "features": features}

    # ── Fallback (no model on disk) ───────────────────────────────────────────

    def _rule_based_fallback(
        self,
        input_data: str,
        input_type: str,
        features:   dict,
    ) -> Dict[str, Any]:
        """
        Simple heuristic rules used when model.pkl is absent.
        Useful for development and testing.
        """
        score = 0.0

        if input_type == "url":
            score += min(features.get("url_length", 0) / 200, 0.3)
            score += features.get("has_ip_address", 0) * 0.4
            score += features.get("uses_https", 1) * -0.1     # https is safer
            score += features.get("num_special_chars", 0) / 30
            score += features.get("has_suspicious_tld", 0) * 0.3
            score += features.get("num_subdomains", 0) / 10
        else:
            score += features.get("suspicious_keyword_count", 0) / 10
            score += features.get("urgency_score", 0) * 0.4
            score += features.get("url_count", 0) / 5

        score       = max(0.0, min(score, 1.0))
        label       = "phishing" if score >= 0.5 else "safe"
        # Make the fallback confidence less extreme (avoid 0 / 1 boundary)
        confidence  = 0.5 + abs(score - 0.5) * 0.8

        return {"label": label, "confidence": round(confidence, 4), "features": features}
