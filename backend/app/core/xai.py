"""Model-grounded explanations.  Heuristic scores deliberately have no ML XAI claim."""
from __future__ import annotations

from typing import Any


def explain_url_model(model: Any, frame: Any, max_features: int = 8) -> list[dict]:
    """Return SHAP contributions for a fitted tree model when SHAP is available."""
    try:
        import shap
        values = shap.TreeExplainer(model).shap_values(frame)
        # SHAP returns either [class0, class1] or a sample x feature x class array.
        if isinstance(values, list):
            row = values[1][0]
        elif getattr(values, "ndim", 0) == 3:
            row = values[0, :, 1]
        else:
            row = values[0]
        pairs = sorted(zip(frame.columns, row), key=lambda x: abs(float(x[1])), reverse=True)[:max_features]
        return [{"feature": str(k), "impact": "risk+" if v >= 0 else "risk-",
                 "detail": f"SHAP contribution={float(v):.4f}", "method": "shap"} for k, v in pairs]
    except Exception:
        return []


def explain_message_model(model: Any, text: str, max_features: int = 8) -> list[dict]:
    """Explain a fitted TF-IDF logistic-regression pipeline by active coefficients."""
    try:
        vectorizer = model.named_steps["tfidf"]
        classifier = model.named_steps["clf"]
        vector = vectorizer.transform([text])
        names = vectorizer.get_feature_names_out()
        coefs = classifier.coef_[0]
        active = vector.nonzero()[1]
        pairs = sorted(((names[i], float(vector[0, i] * coefs[i])) for i in active),
                       key=lambda x: abs(x[1]), reverse=True)[:max_features]
        return [{"feature": str(k), "impact": "risk+" if v >= 0 else "risk-",
                 "detail": f"TF-IDF logistic-regression contribution={v:.4f}", "method": "model-coefficient"}
                for k, v in pairs]
    except Exception:
        return []
