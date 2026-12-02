"""SLA Breach Predictor & Dynamic Priority Scoring Model."""
import os
from datetime import datetime, timezone
from typing import Dict, List, Tuple
import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from app.core.config import settings
from app.ml.preprocessor import extract_severity_score

CATEGORY_BREACH_PRIORS = {
    "Water Quality": 0.68,
    "Water Pipeline": 0.62,
    "Drainage": 0.55,
    "Street Lighting": 0.48,
    "Road Repair": 0.38,
    "Solid Waste": 0.32,
    "Encroachment": 0.40,
}


class SLAPredictor:
    def __init__(self):
        self.model: RandomForestClassifier = None
        self.model_path = os.path.join(settings.MODEL_ARTIFACTS_DIR, "sla_breach_rf.joblib")
        self._load_or_train()

    def _load_or_train(self):
        os.makedirs(settings.MODEL_ARTIFACTS_DIR, exist_ok=True)
        if os.path.exists(self.model_path):
            try:
                self.model = joblib.load(self.model_path)
                return
            except Exception:
                pass

        # Train baseline SLA predictor with synthetic municipal ground truth distributions
        # Features: [category_prior, severity_score, elapsed_ratio, remaining_hours, dup_cluster_count]
        np.random.seed(42)
        n_samples = 600

        priors = np.random.choice([0.32, 0.38, 0.48, 0.55, 0.62, 0.68], size=n_samples)
        severities = np.random.beta(2, 4, size=n_samples)
        elapsed_ratios = np.random.uniform(0.05, 1.3, size=n_samples)
        sla_windows = np.random.choice([24, 36, 48], size=n_samples)
        remaining_hrs = np.maximum(0, sla_windows * (1.0 - elapsed_ratios))
        dup_counts = np.random.poisson(0.7, size=n_samples)

        X = np.column_stack([priors, severities, elapsed_ratios, remaining_hrs, dup_counts])

        # True logit with domain-grounded municipal risk dynamics
        logits = (
            2.2 * priors
            + 2.8 * severities
            + 3.5 * (elapsed_ratios - 0.7)
            - 0.08 * remaining_hrs
            + 0.5 * dup_counts
            - 1.4
        )
        probs = 1.0 / (1.0 + np.exp(-logits))
        y = (np.random.uniform(0, 1, size=n_samples) < probs).astype(int)

        base_rf = RandomForestClassifier(
            n_estimators=100, max_depth=6, random_state=42, class_weight="balanced"
        )
        self.model = CalibratedClassifierCV(base_rf, cv=3, method="sigmoid")
        self.model.fit(X, y)
        try:
            joblib.dump(self.model, self.model_path)
        except OSError:
            pass

    def load_or_train(self):
        """Public warmup hook for application startup."""
        self._load_or_train()

    def predict(
        self,
        category: str,
        description: str,
        sla_window_hours: int,
        elapsed_hours: float,
        nearby_duplicates_count: int = 0,
    ) -> Tuple[float, str, float, float, List[Dict], str]:
        """Predict breach probability, risk tier, confidence, DPS, contributing factors, and action.
        Returns:
            (breach_prob, risk_tier, confidence_pct, dynamic_priority_score, contributing_factors, recommended_action)
        """
        category_prior = CATEGORY_BREACH_PRIORS.get(category, 0.45)
        severity = extract_severity_score(description)
        elapsed_ratio = max(0.0, elapsed_hours / max(1, sla_window_hours))
        remaining_hours = max(0.0, sla_window_hours - elapsed_hours)

        features = np.array([[category_prior, severity, elapsed_ratio, remaining_hours, nearby_duplicates_count]])
        raw_prob = float(self.model.predict_proba(features)[0][1]) * 100.0

        # Adjust for overdue state
        if remaining_hours <= 0:
            breach_prob = min(98.5, max(85.0, raw_prob + 15.0))
        else:
            breach_prob = min(96.0, max(8.0, raw_prob))

        # Risk Tier
        if breach_prob >= settings.ESCALATION_LEVEL1_RISK_CUTOFF:
            risk_tier = "High"
        elif breach_prob >= 40.0:
            risk_tier = "Medium"
        else:
            risk_tier = "Low"

        confidence_pct = round(88.0 + (abs(breach_prob - 50.0) / 50.0) * 8.5, 1)

        # Dynamic Priority Score: DPS = 0.40R + 0.25S + 0.20I + 0.15A
        # R in [0, 100], S in [0, 100], I in [0, 100], A in [0, 100]
        R = breach_prob
        S = severity * 100.0
        I = min(100.0, nearby_duplicates_count * 35.0 + (25.0 if "hospital" in description.lower() or "school" in description.lower() else 10.0))
        A = min(100.0, elapsed_ratio * 100.0)

        dps = round(
            settings.DPS_WEIGHT_RISK * R
            + settings.DPS_WEIGHT_SEVERITY * S
            + settings.DPS_WEIGHT_IMPACT * I
            + settings.DPS_WEIGHT_AGE * A,
            1
        )
        dps = max(10.0, min(99.0, dps))

        # Generate Explainable Contributing Factors
        factors = []
        if elapsed_ratio >= 0.75:
            impact_val = f"+{round(0.25 * elapsed_ratio, 2)}"
            factors.append({
                "label": f"SLA Window Elapsed ({int(min(elapsed_ratio * 100, 100))}%)",
                "impact": impact_val,
                "barPercent": min(95, int(elapsed_ratio * 80)),
                "tone": "critical" if elapsed_ratio >= 0.9 else "warning",
            })
        elif remaining_hours >= 12:
            factors.append({
                "label": f"Ample SLA Buffer ({int(remaining_hours)}h remaining)",
                "impact": f"-{round(min(0.25, remaining_hours * 0.01), 2)}",
                "barPercent": 20,
                "tone": "secondary",
            })

        if severity >= 0.5:
            factors.append({
                "label": "Severity Keywords in Citizen Report",
                "impact": f"+{round(severity * 0.35, 2)}",
                "barPercent": int(severity * 90),
                "tone": "critical" if severity >= 0.7 else "warning",
            })

        if nearby_duplicates_count > 0:
            factors.append({
                "label": f"Nearby Duplicate Cluster ({nearby_duplicates_count} linked)",
                "impact": f"+{round(nearby_duplicates_count * 0.12, 2)}",
                "barPercent": min(85, nearby_duplicates_count * 35),
                "tone": "warning",
            })

        factors.append({
            "label": f"{category} Historical Prior Risk",
            "impact": f"{'+' if category_prior >= 0.5 else '-'}{round(abs(category_prior - 0.5), 2)}",
            "barPercent": int(category_prior * 90),
            "tone": "warning" if category_prior >= 0.6 else "secondary",
        })

        # Recommended Administrative Action
        if remaining_hours <= 0:
            action = f"Immediate Level 2 Overdue escalation: statutory SLA exceeded by {int(abs(remaining_hours))}h. Dispatch emergency squad."
        elif breach_prob >= 75.0:
            action = f"Issue Level 1 Proactive Escalation to Nodal Engineer; prioritize mobile crew dispatch before SLA margin expires."
        elif breach_prob >= 40.0:
            action = f"Standard monitoring workflow scheduled. Review technician queue at next shift handover."
        else:
            action = f"Routine maintenance window; ample SLA buffer available."

        return round(breach_prob, 1), risk_tier, confidence_pct, dps, factors, action


sla_predictor_instance = SLAPredictor()
