"""
FeatureExtractor
────────────────
Converts raw URL / email / message strings into a dictionary of numeric
features that the ML model can consume.

Feature groups
--------------
URL features    (used when input_type == "url")
Text features   (used for email / message; also partially for URLs)
Combined        (always computed)
"""

import re
import math
import string
from urllib.parse import urlparse
from typing import Dict, Any

import numpy as np


# ── Suspicious keyword lists ──────────────────────────────────────────────────

PHISHING_KEYWORDS = [
    "verify", "account", "update", "login", "signin", "secure", "bank",
    "password", "credential", "confirm", "suspend", "urgent", "alert",
    "click here", "limited time", "act now", "expires", "verify now",
    "paypal", "ebay", "amazon", "apple", "microsoft", "google", "netflix",
    "invoice", "refund", "prize", "winner", "congratulations",
]

URGENCY_WORDS = [
    "urgent", "immediately", "action required", "warning", "critical",
    "expires", "suspended", "blocked", "limited", "final notice",
]

SUSPICIOUS_TLDS = {
    ".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top", ".club",
    ".online", ".site", ".website", ".info", ".biz",
}

# Legitimate brand names often spoofed in phishing URLs
BRAND_NAMES = [
    "paypal", "ebay", "amazon", "apple", "microsoft", "google",
    "netflix", "facebook", "instagram", "twitter", "linkedin",
    "chase", "wellsfargo", "bankofamerica", "citibank",
]


class FeatureExtractor:
    """Stateless feature extractor."""

    def extract(self, input_data: str, input_type: str) -> Dict[str, Any]:
        """
        Return a flat dictionary of feature_name → numeric value.

        input_type: "url" | "email" | "message"
        """
        features: Dict[str, Any] = {}

        if input_type == "url":
            features.update(self._url_features(input_data))
        
        features.update(self._text_features(input_data))

        return features

    def to_vector(self, features: Dict[str, Any]) -> np.ndarray:
        """
        Convert the features dict to a fixed-length numpy float array.
        The order MUST match what was used during training.
        """
        keys = self._feature_keys()
        return np.array([float(features.get(k, 0)) for k in keys], dtype=np.float32)

    # ── URL feature extraction ────────────────────────────────────────────────

    def _url_features(self, url: str) -> Dict[str, Any]:
        parsed     = urlparse(url if "://" in url else "http://" + url)
        hostname   = parsed.hostname or ""
        path       = parsed.path or ""
        full_url   = url.lower()

        # Basic length features
        url_length     = len(url)
        hostname_len   = len(hostname)
        path_len       = len(path)
        query_len      = len(parsed.query or "")

        # Subdomain count (labels in hostname)
        parts          = [p for p in hostname.split(".") if p]
        num_subdomains = max(len(parts) - 2, 0)

        # Special character counts
        num_dots        = url.count(".")
        num_hyphens     = url.count("-")
        num_underscores = url.count("_")
        num_slashes     = url.count("/")
        num_at_signs    = url.count("@")
        num_equals      = url.count("=")
        num_ampersands  = url.count("&")
        num_percent     = url.count("%")
        num_special_chars = (
            num_hyphens + num_underscores + num_at_signs
            + num_equals + num_ampersands + num_percent
        )

        # IP address instead of domain name?
        has_ip_address = int(bool(re.match(
            r"^\d{1,3}(\.\d{1,3}){3}$", hostname
        )))

        # Protocol
        uses_https     = int(parsed.scheme == "https")

        # Suspicious TLD
        tld            = "." + parts[-1] if parts else ""
        has_suspicious_tld = int(tld.lower() in SUSPICIOUS_TLDS)

        # Brand spoofing: contains a brand name in hostname but isn't the real domain
        has_brand_name = 0
        for brand in BRAND_NAMES:
            if brand in hostname and not hostname.endswith(f"{brand}.com"):
                has_brand_name = 1
                break

        # URL shortener heuristic
        SHORTENERS = {"bit.ly", "tinyurl.com", "goo.gl", "t.co", "ow.ly", "is.gd"}
        is_shortened = int(hostname in SHORTENERS)

        # Entropy of hostname (high entropy = random-looking = suspicious)
        hostname_entropy = _entropy(hostname)

        # Digit ratio in hostname
        digit_ratio = (
            sum(c.isdigit() for c in hostname) / len(hostname)
            if hostname else 0.0
        )

        return {
            "url_length":         url_length,
            "hostname_len":       hostname_len,
            "path_len":           path_len,
            "query_len":          query_len,
            "num_subdomains":     num_subdomains,
            "num_dots":           num_dots,
            "num_hyphens":        num_hyphens,
            "num_underscores":    num_underscores,
            "num_slashes":        num_slashes,
            "num_at_signs":       num_at_signs,
            "num_equals":         num_equals,
            "num_ampersands":     num_ampersands,
            "num_percent":        num_percent,
            "num_special_chars":  num_special_chars,
            "has_ip_address":     has_ip_address,
            "uses_https":         uses_https,
            "has_suspicious_tld": has_suspicious_tld,
            "has_brand_name":     has_brand_name,
            "is_shortened":       is_shortened,
            "hostname_entropy":   round(hostname_entropy, 4),
            "digit_ratio":        round(digit_ratio, 4),
        }

    # ── Text feature extraction ───────────────────────────────────────────────

    def _text_features(self, text: str) -> Dict[str, Any]:
        lower      = text.lower()
        words      = re.findall(r"\b\w+\b", lower)
        word_count = len(words)

        # Keyword counts
        suspicious_keyword_count = sum(
            1 for kw in PHISHING_KEYWORDS if kw in lower
        )
        urgency_score = sum(
            1 for w in URGENCY_WORDS if w in lower
        )

        # URLs embedded in text
        url_pattern = re.compile(r"https?://\S+|www\.\S+")
        url_count   = len(url_pattern.findall(text))

        # Exclamation and caps ratio
        exclamation_count = text.count("!")
        caps_ratio        = (
            sum(1 for c in text if c.isupper()) / len(text)
            if text else 0.0
        )

        # Character-level stats
        text_length    = len(text)
        num_digits     = sum(c.isdigit() for c in text)
        num_punctuation= sum(c in string.punctuation for c in text)

        return {
            "text_length":               text_length,
            "word_count":                word_count,
            "suspicious_keyword_count":  suspicious_keyword_count,
            "urgency_score":             urgency_score,
            "url_count":                 url_count,
            "exclamation_count":         exclamation_count,
            "caps_ratio":                round(caps_ratio, 4),
            "num_digits":                num_digits,
            "num_punctuation":           num_punctuation,
        }

    # ── Feature key ordering (matches training code) ─────────────────────────

    def _feature_keys(self):
        return [
            # URL features
            "url_length", "hostname_len", "path_len", "query_len",
            "num_subdomains", "num_dots", "num_hyphens", "num_underscores",
            "num_slashes", "num_at_signs", "num_equals", "num_ampersands",
            "num_percent", "num_special_chars", "has_ip_address", "uses_https",
            "has_suspicious_tld", "has_brand_name", "is_shortened",
            "hostname_entropy", "digit_ratio",
            # Text features
            "text_length", "word_count", "suspicious_keyword_count",
            "urgency_score", "url_count", "exclamation_count",
            "caps_ratio", "num_digits", "num_punctuation",
        ]


# ── Utility ───────────────────────────────────────────────────────────────────

def _entropy(s: str) -> float:
    """Shannon entropy of a string."""
    if not s:
        return 0.0
    freq = {}
    for c in s:
        freq[c] = freq.get(c, 0) + 1
    n = len(s)
    return -sum((f / n) * math.log2(f / n) for f in freq.values())
