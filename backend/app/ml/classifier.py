"""NLP Category Classifier using TF-IDF and Logistic Regression."""
import os
from typing import Dict, Tuple
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from app.core.config import settings
from app.ml.preprocessor import clean_text

TRAINING_CORPUS = [
    # Water Pipeline
    ("Main water supply pipeline burst opposite primary school flooding road and low pressure", "Water Pipeline"),
    ("Drinking water pipe broken leaking potable water on street for two days", "Water Pipeline"),
    ("Low water pressure in residential tap distribution line valve damaged", "Water Pipeline"),
    ("Underground pipe leak causing water stagnation near market entrance", "Water Pipeline"),
    ("Distribution pipeline joint cracked water wastage in sector lane", "Water Pipeline"),
    ("Sluice valve chamber leaking continuously near temple heritage corridor", "Water Pipeline"),
    
    # Water Quality
    ("Turbid water supply with bad smell reported by multiple households", "Water Quality"),
    ("Dirty yellow tap water contamination from sewage line mixing", "Water Quality"),
    ("Foul odor and muddy drinking water supply in apartment block", "Water Quality"),
    ("Contaminated water from municipal tap causing stomach illness in ward", "Water Quality"),
    ("Rust colored water flowing from kitchen taps since yesterday morning", "Water Quality"),
    
    # Drainage
    ("Stormwater culvert overflow knee deep waterlogging on main road", "Drainage"),
    ("Open drain slab broken hazard for pedestrians near bus stop", "Drainage"),
    ("Roadside gutter blocked with silt sewage water overflowing onto footpath", "Drainage"),
    ("Sewer manhole cover damaged dangerous open pit in commercial area", "Drainage"),
    ("Monsoon drain clogged desilting machine required immediately", "Drainage"),
    
    # Road Repair
    ("Deep pothole cluster on arterial road damaging two-wheelers", "Road Repair"),
    ("Crater on flyover descent severe traffic congestion and accident hazard", "Road Repair"),
    ("Broken bitumen and loose gravel along hospital approach road", "Road Repair"),
    ("Road cut restoration pending after pipeline laying unfinished crater", "Road Repair"),
    ("Asphalt sunken road surface near market square needs cold mix patch", "Road Repair"),
    
    # Solid Waste
    ("Missed door to door garbage collection for three consecutive days", "Solid Waste"),
    ("Overflowing community dustbin garbage scattered by stray animals on road", "Solid Waste"),
    ("Dry leaves and pruned branches dumped on sidewalk near park gate", "Solid Waste"),
    ("Compactor bin full stench spreading near residential school lane", "Solid Waste"),
    ("Commercial waste dumped illegally on vacant plot foul odor", "Solid Waste"),
    
    # Street Lighting
    ("Streetlight poles not working dark stretch on capital hospital road", "Street Lighting"),
    ("High mast tower light blinking timer relay jammed daytime on", "Street Lighting"),
    ("Underground cable fault 12 LED lights dark safety hazard at night", "Street Lighting"),
    ("Broken lamp fixture hanging from electrical pole near pedestrian crossing", "Street Lighting"),
    ("Sodium vapor light fused street pitch dark for past one week", "Street Lighting"),
    
    # Encroachment
    ("Illegal roadside stalls and vegetable vendors blocking footpath", "Encroachment"),
    ("Unauthorized temporary kiosks erected on pedestrian walkway station square", "Encroachment"),
    ("Construction material dumped on public road obstructing two lanes", "Encroachment"),
    ("Commercial shop extended counter encroaching public service road", "Encroachment"),
    ("Permanent iron shed built on municipal sidewalk footpath occupied", "Encroachment"),
]


CATEGORY_TO_DEPT_CODE: Dict[str, str] = {
    "Water Pipeline": "PHEO",
    "Water Quality": "PHEO",
    "Solid Waste": "SWM",
    "Sanitation": "SWM",
    "Drainage": "RD",
    "Road Repair": "RD",
    "Street Lighting": "LIGHT",
    "Encroachment": "ENFORCE",
}


class GrievanceClassifier:
    def __init__(self):
        self.model: Pipeline = None
        self.model_path = os.path.join(settings.MODEL_ARTIFACTS_DIR, "category_classifier.joblib")
        self._load_or_train()

    def _load_or_train(self):
        os.makedirs(settings.MODEL_ARTIFACTS_DIR, exist_ok=True)
        if os.path.exists(self.model_path):
            try:
                self.model = joblib.load(self.model_path)
                return
            except Exception:
                pass
        
        # Train baseline classifier
        texts = [clean_text(item[0]) for item in TRAINING_CORPUS]
        labels = [item[1] for item in TRAINING_CORPUS]
        
        self.model = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
            ("clf", LogisticRegression(C=5.0, max_iter=300, class_weight="balanced")),
        ])
        self.model.fit(texts, labels)
        joblib.dump(self.model, self.model_path)

    def predict(self, text: str) -> Tuple[str, float]:
        """Predict grievance category and return (category_name, confidence_pct)."""
        cleaned = clean_text(text)
        if not cleaned:
            return "Solid Waste", 50.0
            
        probas = self.model.predict_proba([cleaned])[0]
        classes = self.model.classes_
        top_idx = int(np.argmax(probas))
        confidence = float(probas[top_idx]) * 100.0
        return str(classes[top_idx]), round(confidence, 1)


# Global singleton instance
classifier_instance = GrievanceClassifier()
