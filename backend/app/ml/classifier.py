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
    # Water Pipeline (15)
    ("Main water supply pipeline burst opposite primary school flooding road and low pressure", "Water Pipeline"),
    ("Drinking water pipe broken leaking potable water on street for two days", "Water Pipeline"),
    ("Low water pressure in residential tap distribution line valve damaged", "Water Pipeline"),
    ("Underground pipe leak causing water stagnation near market entrance", "Water Pipeline"),
    ("Distribution pipeline joint cracked water wastage in sector lane", "Water Pipeline"),
    ("Sluice valve chamber leaking continuously near temple heritage corridor", "Water Pipeline"),
    ("Water supply pipe leaking near main road wasting clean drinking water", "Water Pipeline"),
    ("No water supply in colony taps since morning pipeline repair needed", "Water Pipeline"),
    ("Burst municipal water pipe outside apartment gate road flooded", "Water Pipeline"),
    ("Broken water meter connection spraying water onto residential lane", "Water Pipeline"),
    ("Main rising water pipeline cracked near overhead tank junction", "Water Pipeline"),
    ("Household water pressure extremely weak across entire housing block", "Water Pipeline"),
    ("PHEO water line leaking near bus stand creating mud and puddles", "Water Pipeline"),
    ("Damaged potable water pipe junction requires urgent valve replacement", "Water Pipeline"),
    ("Continuous water pipe leakage under pavement near community center", "Water Pipeline"),

    # Water Quality (15)
    ("Turbid water supply with bad smell reported by multiple households", "Water Quality"),
    ("Dirty yellow tap water contamination from sewage line mixing", "Water Quality"),
    ("Foul odor and muddy drinking water supply in apartment block", "Water Quality"),
    ("Contaminated water from municipal tap causing stomach illness in ward", "Water Quality"),
    ("Rust colored water flowing from kitchen taps since yesterday morning", "Water Quality"),
    ("Greenish polluted drinking water coming out of public standpost", "Water Quality"),
    ("Bad taste and chlorine smell in supplied drinking water tank", "Water Quality"),
    ("Muddy brown water with suspended particles in residential tap supply", "Water Quality"),
    ("Sewage contaminated tap water posing health risk to school children", "Water Quality"),
    ("Impure foul smelling drinking water supplied after pipeline maintenance", "Water Quality"),
    ("Tap water turns black and smelly every morning in sector homes", "Water Quality"),
    ("Drinking water quality testing required due to foul odor and discoloration", "Water Quality"),
    ("Unhygienic contaminated water flowing in municipal overhead tank line", "Water Quality"),
    ("Yellowish dirty water with worms found in household tap supply", "Water Quality"),
    ("Unsafe turbid drinking water supply near hospital residential quarters", "Water Quality"),

    # Drainage (15)
    ("Stormwater culvert overflow knee deep waterlogging on main road", "Drainage"),
    ("Open drain slab broken hazard for pedestrians near bus stop", "Drainage"),
    ("Roadside gutter blocked with silt sewage water overflowing onto footpath", "Drainage"),
    ("Sewer manhole cover damaged dangerous open pit in commercial area", "Drainage"),
    ("Monsoon drain clogged desilting machine required immediately", "Drainage"),
    ("Blocked stormwater drain causing stagnant rainwater outside houses", "Drainage"),
    ("Overflowing sewage drain flooding residential colony entrance", "Drainage"),
    ("Broken drain cover and choked culvert breeding mosquitoes", "Drainage"),
    ("Drainage waterlogging in low lying lane after heavy rain", "Drainage"),
    ("Clogged street gutter overflowing dirty wastewater onto road", "Drainage"),
    ("Open sewer manhole without lid near primary school gate", "Drainage"),
    ("Blocked drainage channel near market complex causing foul stagnation", "Drainage"),
    ("Stormwater drain wall collapsed blocking natural rainwater flow", "Drainage"),
    ("Choked underground sewer line backing up into street drains", "Drainage"),
    ("Urgent drain desilting needed before monsoon flooding worsens", "Drainage"),

    # Road Repair (15)
    ("Deep pothole cluster on arterial road damaging two wheelers", "Road Repair"),
    ("Crater on flyover descent severe traffic congestion and accident hazard", "Road Repair"),
    ("Broken bitumen and loose gravel along hospital approach road", "Road Repair"),
    ("Road cut restoration pending after pipeline laying unfinished crater", "Road Repair"),
    ("Asphalt sunken road surface near market square needs cold mix patch", "Road Repair"),
    ("Large potholes causing traffic jam and vehicle damage on main road", "Road Repair"),
    ("Damaged tarmac and uneven road surface near railway crossing", "Road Repair"),
    ("Road cave in and deep pit in middle of residential street", "Road Repair"),
    ("Broken speed breaker and cracked asphalt causing biker accidents", "Road Repair"),
    ("Pothole filled with rainwater making highway service lane unsafe", "Road Repair"),
    ("Unpaved muddy damaged road stretch needs urgent blacktopping", "Road Repair"),
    ("Sunken concrete road slab near traffic junction needs patching", "Road Repair"),
    ("Severe road surface erosion and potholes along school bus route", "Road Repair"),
    ("Crumbled road edge and deep ruts outside industrial estate gate", "Road Repair"),
    ("Asphalt peeling off main avenue causing dust and skidding hazard", "Road Repair"),

    # Solid Waste (15)
    ("Missed door to door garbage collection for three consecutive days", "Solid Waste"),
    ("Overflowing community dustbin garbage scattered by stray animals on road", "Solid Waste"),
    ("Dry leaves and pruned branches dumped on sidewalk near park gate", "Solid Waste"),
    ("Compactor bin full stench spreading near residential school lane", "Solid Waste"),
    ("Commercial waste dumped illegally on vacant plot foul odor", "Solid Waste"),
    ("Uncollected garbage pile rotting near colony entrance", "Solid Waste"),
    ("Sanitation tractor did not arrive for household waste pickup today", "Solid Waste"),
    ("Piles of plastic trash and food waste overflowing from street bin", "Solid Waste"),
    ("Garbage dump burning smoke and foul smell near apartment", "Solid Waste"),
    ("Dead animal carcass and waste lying uncleaned on roadside", "Solid Waste"),
    ("Sweeping staff absent street full of litter and domestic waste", "Solid Waste"),
    ("Overflowing municipal waste container blocking corner lane", "Solid Waste"),
    ("Illegal trash dumping spot growing behind market complex", "Solid Waste"),
    ("Sanitation cleanup required for piled up wet garbage near temple", "Solid Waste"),
    ("Community waste bin damaged and trash spilling onto street", "Solid Waste"),

    # Street Lighting (15)
    ("Streetlight poles not working dark stretch on capital hospital road", "Street Lighting"),
    ("High mast tower light blinking timer relay jammed daytime on", "Street Lighting"),
    ("Underground cable fault 12 LED lights dark safety hazard at night", "Street Lighting"),
    ("Broken lamp fixture hanging from electrical pole near pedestrian crossing", "Street Lighting"),
    ("Sodium vapor light fused street pitch dark for past one week", "Street Lighting"),
    ("Street light pole not working at night causing dark blind spot", "Street Lighting"),
    ("Multiple LED street lamps off along colony main road", "Street Lighting"),
    ("Sparking electrical junction box on streetlight pole safety risk", "Street Lighting"),
    ("Flickering street lamp and faulty timer switch near park", "Street Lighting"),
    ("Pitch dark residential lane because three street lights are fused", "Street Lighting"),
    ("Damaged streetlight pole leaning dangerously after storm", "Street Lighting"),
    ("LED street light fixture dead outside womens hostel gate", "Street Lighting"),
    ("No illumination on flyover ramp streetlights completely off", "Street Lighting"),
    ("Street lighting feeder pillar tripped leaving entire ward dark", "Street Lighting"),
    ("Broken bulb and loose wire on municipal street lamp post", "Street Lighting"),

    # Encroachment (15)
    ("Illegal roadside stalls and vegetable vendors blocking footpath", "Encroachment"),
    ("Unauthorized temporary kiosks erected on pedestrian walkway station square", "Encroachment"),
    ("Construction material dumped on public road obstructing two lanes", "Encroachment"),
    ("Commercial shop extended counter encroaching public service road", "Encroachment"),
    ("Permanent iron shed built on municipal sidewalk footpath occupied", "Encroachment"),
    ("Hawkers and makeshift carts occupying entire pedestrian pavement", "Encroachment"),
    ("Illegal parking and shop extension blocking emergency fire lane", "Encroachment"),
    ("Unauthorized boundary wall constructed on public park land", "Encroachment"),
    ("Sand and bricks stacked illegally on road causing bottleneck", "Encroachment"),
    ("Street vendors encroaching bus bay and blocking traffic movement", "Encroachment"),
    ("Unlawful bamboo shed and banners erected on municipal footpath", "Encroachment"),
    ("Restaurant tables placed on public sidewalk forcing pedestrians onto road", "Encroachment"),
    ("Encroachment on government drainage reserve land near market", "Encroachment"),
    ("Abandoned commercial kiosks obstructing school pedestrian path", "Encroachment"),
    ("Illegal garage workshop operating on public municipal road", "Encroachment"),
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

        texts = [clean_text(t) for t, _ in TRAINING_CORPUS]
        labels = [label for _, label in TRAINING_CORPUS]

        self.model = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=2500)),
            ("clf", LogisticRegression(C=3.0, max_iter=1000, random_state=42)),
        ])
        self.model.fit(texts, labels)
        try:
            joblib.dump(self.model, self.model_path)
        except OSError:
            pass

    def load_or_train(self):
        """Public warmup hook for application startup."""
        self._load_or_train()

    def predict(self, text: str) -> Tuple[str, float]:
        """Predict grievance category and confidence percentage."""
        cleaned = clean_text(text)
        if not cleaned.strip():
            return "Solid Waste", 50.0
        probs = self.model.predict_proba([cleaned])[0]
        max_idx = int(np.argmax(probs))
        category = str(self.model.classes_[max_idx])
        confidence = round(float(probs[max_idx]) * 100.0, 1)
        return category, confidence


classifier_instance = GrievanceClassifier()
