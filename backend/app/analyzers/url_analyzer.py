"""AITIP URL Threat Analyzer.

Logs both the active URL-model score and heuristic score
to help debug URL classification and risk-fusion issues.
"""

from __future__ import annotations

import ipaddress
import logging
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import urlparse

import joblib

from app.config import settings
from app.core.utils import clamp, domain_from_url
from app.core.xai import explain_url_model

logger = logging.getLogger(__name__)

SUSPICIOUS_TOKENS = frozenset({
    "login",
    "verify",
    "secure",
    "account",
    "update",
    "bank",
    "password",
    "confirm",
    "wallet",
    "invoice",
    "reward",
    "bonus",
    "urgent",
})

URL_SHORTENERS = frozenset({
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "is.gd",
    "ow.ly",
    "buff.ly",
})

# Verify these labels against the labels used by your training script.
MALICIOUS_CLASS_NAMES = frozenset({
    "1",
    "1.0",
    "malicious",
    "malware",
    "phishing",
    "phish",
    "fraud",
    "spam",
    "unsafe",
    "bad",
    "positive",
    "true",
    "threat",
    "attack",
})


class URLAnalyzer:
    """Extract URL features and calculate a prototype risk score."""

    def __init__(self, model_path: Path | None = None) -> None:
        default_path = (
            Path(settings.AITIP_MODEL_DIR) / "url_model.joblib"
        )

        self.model_path = model_path or default_path
        self.model = self._load_model()

    def _load_model(self) -> Any | None:
        """Load the trained URL model if it exists."""
        if not self.model_path.exists():
            logger.warning(
                "[AITIP URL DEBUG] Model not found at %s; "
                "using heuristic baseline.",
                self.model_path,
            )
            return None

        try:
            model = joblib.load(self.model_path)

            logger.info(
                "[AITIP URL DEBUG] Loaded model: %s",
                self.model_path,
            )

            logger.info(
                "[AITIP URL DEBUG] Model classes at load: %s",
                self._model_classes(model),
            )

            return model

        except Exception:
            logger.exception(
                "[AITIP URL DEBUG] Failed to load URL model; "
                "using heuristic baseline."
            )
            return None

    @staticmethod
    def _parse_url(url: str):
        """Parse a URL, assuming HTTP if no scheme is provided."""
        candidate = url.strip()

        if not candidate:
            raise ValueError("URL must not be empty.")

        if "://" not in candidate:
            candidate = f"http://{candidate}"

        return urlparse(candidate)

    def features(self, url: str) -> dict[str, int]:
        """Extract URL features using the existing model schema."""
        if not isinstance(url, str):
            raise ValueError("URL must be provided as text.")

        if not url.strip():
            raise ValueError("URL must not be empty.")

        raw_url = url.strip()
        parsed = self._parse_url(raw_url)

        try:
            host = (parsed.hostname or "").lower().rstrip(".")
        except ValueError:
            host = ""

        try:
            ipaddress.ip_address(host)
            is_ip_host = 1
        except ValueError:
            is_ip_host = 0

        lowered_url = raw_url.lower()

        query_params = (
            parsed.query.count("&") + 1
            if parsed.query
            else 0
        )

        path_depth = len([
            part
            for part in parsed.path.split("/")
            if part
        ])

        suspicious_token_count = sum(
            token in lowered_url
            for token in SUSPICIOUS_TOKENS
        )

        # Keep the original feature names for model compatibility.
        return {
            "length": len(raw_url),
            "dots": host.count("."),
            "hyphens": host.count("-"),
            "digits": sum(ch.isdigit() for ch in raw_url),
            "at_symbol": int("@" in raw_url),
            "is_ip_host": is_ip_host,
            "https": int(parsed.scheme.lower() == "https"),
            "path_depth": path_depth,
            "query_params": query_params,
            "suspicious_tokens": suspicious_token_count,
            "shortener": int(host in URL_SHORTENERS),
        }

    @staticmethod
    def _model_classes(model: Any) -> list[Any] | None:
        """Retrieve class labels from a classifier or pipeline."""
        classes = getattr(model, "classes_", None)

        if classes is not None:
            return list(classes)

        named_steps = getattr(model, "named_steps", None)

        if named_steps:
            for estimator in reversed(list(named_steps.values())):
                classes = getattr(estimator, "classes_", None)

                if classes is not None:
                    return list(classes)

        return None

    @classmethod
    def _malicious_probability_index(
        cls,
        model: Any,
        probability_count: int,
    ) -> int:
        """Find the probability column corresponding to malicious."""
        classes: Sequence[Any] | None = cls._model_classes(model)

        if classes is None:
            raise ValueError(
                "Model class labels are unavailable. "
                "Cannot safely select the malicious probability."
            )

        if len(classes) != probability_count:
            raise ValueError(
                "Model classes do not match predict_proba output."
            )

        labels = [
            str(label).strip().lower()
            for label in classes
        ]

        matches = [
            index
            for index, label in enumerate(labels)
            if label in MALICIOUS_CLASS_NAMES
        ]

        if len(matches) == 1:
            return matches[0]

        if len(labels) == 2 and set(labels) == {"0", "1"}:
            return labels.index("1")

        raise ValueError(
            f"Cannot identify the malicious class from {labels!r}. "
            "Check the labels used during model training."
        )

    def _predict_with_model(
        self,
        features: dict[str, int],
    ) -> tuple[float, str, list[dict[str, Any]]]:
        """Predict with the trained model and optionally explain it."""
        if self.model is None:
            raise RuntimeError("URL model is unavailable.")

        import pandas as pd

        feature_frame = pd.DataFrame([features])

        probabilities = self.model.predict_proba(feature_frame)[0]

        classes = self._model_classes(self.model)

        malicious_index = self._malicious_probability_index(
            self.model,
            len(probabilities),
        )

        score = float(probabilities[malicious_index])

        logger.info(
            "[AITIP URL DEBUG] model_classes=%s "
            "probabilities=%s malicious_index=%s "
            "malicious_probability=%.4f",
            classes,
            [round(float(p), 6) for p in probabilities],
            malicious_index,
            score,
        )

        explanation: list[dict[str, Any]] = []

        try:
            explanation = explain_url_model(
                self.model,
                feature_frame,
                settings.AITIP_EXPLANATION_MAX_FEATURES,
            ) or []

        except Exception:
            # Explanation failure must not discard a valid prediction.
            logger.exception(
                "[AITIP URL DEBUG] Prediction succeeded, "
                "but explanation generation failed."
            )

        return score, "trained-url-model", explanation

    def analyze(self, url: str) -> dict[str, Any]:
        """Analyze a URL and return score, features and evidence."""
        features = self.features(url)

        reasons: list[dict[str, Any]] = []
        model_explanation: list[dict[str, Any]] = []

        # Calculate the heuristic score for comparison and debugging.
        heuristic_score = float(self._heuristic(features))

        if self.model is not None:
            try:
                score, mode, model_explanation = (
                    self._predict_with_model(features)
                )

            except Exception:
                logger.exception(
                    "[AITIP URL DEBUG] Model prediction failed; "
                    "using heuristic fallback."
                )

                score = heuristic_score
                mode = "heuristic-fallback"

        else:
            score = heuristic_score
            mode = "heuristic-baseline"

        evidence_messages = (
            (
                "is_ip_host",
                "URL uses a raw IP address as host",
            ),
            (
                "at_symbol",
                "URL contains @, which can obscure the destination",
            ),
            (
                "shortener",
                "URL uses a configured URL-shortening service",
            ),
        )

        for feature_name, message in evidence_messages:
            if features[feature_name]:
                reasons.append({
                    "feature": feature_name,
                    "impact": "risk+",
                    "detail": message,
                })

        if features["suspicious_tokens"] > 0:
            reasons.append({
                "feature": "suspicious_tokens",
                "impact": "risk+",
                "detail": (
                    f"Contains {features['suspicious_tokens']} "
                    "security/urgency token(s)"
                ),
            })

        if features["https"]:
            reasons.append({
                "feature": "https",
                "impact": "risk-",
                "detail": (
                    "HTTPS is present; this does not prove legitimacy"
                ),
            })

        try:
            domain = domain_from_url(url)
        except Exception:
            logger.exception(
                "[AITIP URL DEBUG] Could not extract URL domain."
            )
            domain = ""

        final_score = round(clamp(float(score)), 4)

        # These logs help identify whether the low score originates
        # from the model or the heuristic analyzer.
        logger.info(
            "[AITIP URL DEBUG] mode=%s model_loaded=%s "
            "model_score=%s heuristic_score=%.4f "
            "selected_url_score=%.4f features=%s",
            mode,
            self.model is not None,
            (
                f"{final_score:.4f}"
                if mode == "trained-url-model"
                else "not-used"
            ),
            heuristic_score,
            final_score,
            features,
        )

        # Preserve the response fields expected by the orchestrator.
        return {
            "score": final_score,
            "features": features,
            "reasons": reasons + model_explanation,
            "domain": domain,
            "model_mode": mode,
        }

    @staticmethod
    def _heuristic(features: dict[str, int]) -> float:
        """Calculate the deterministic fallback score.

        This is a rule-based score, not a calibrated probability.
        """
        score = 0.06

        score += 0.24 * features["is_ip_host"]
        score += 0.16 * features["at_symbol"]
        score += 0.12 * features["shortener"]

        score += min(
            0.28,
            0.07 * features["suspicious_tokens"],
        )

        score += 0.08 if features["length"] > 90 else 0.0
        score += 0.07 if features["hyphens"] >= 3 else 0.0
        score += 0.05 if features["digits"] >= 8 else 0.0
        score -= 0.04 * features["https"]

        return clamp(score)