"""Duplicate Grievance Detector using TF-IDF Cosine Similarity & Geospatial Haversine."""
import math
from datetime import datetime
from typing import Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.core.config import settings
from app.ml.preprocessor import clean_text


def haversine_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two points on Earth in meters."""
    R = 6371000.0  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


class DuplicateDetector:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)

    def calculate_text_similarity(self, text_a: str, text_b: str) -> float:
        """Compute cosine similarity between two cleaned complaint texts."""
        clean_a = clean_text(text_a)
        clean_b = clean_text(text_b)
        if not clean_a or not clean_b:
            return 0.0

        try:
            tfidf_matrix = self.vectorizer.fit_transform([clean_a, clean_b])
            sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(sim)
        except Exception:
            return 0.0

    def evaluate_pair(
        self,
        text_a: str,
        lat_a: float,
        lon_a: float,
        time_a: datetime,
        text_b: str,
        lat_b: float,
        lon_b: float,
        time_b: datetime,
    ) -> Tuple[bool, float, float, str]:
        """Evaluate if complaint B is a potential duplicate of complaint A.
        Returns: (is_candidate, similarity_pct, distance_meters, summary)
        """
        sim = self.calculate_text_similarity(text_a, text_b)
        sim_pct = round(sim * 100.0, 1)

        dist_meters = round(haversine_distance_meters(lat_a, lon_a, lat_b, lon_b), 1)

        from datetime import timezone
        if time_a.tzinfo is None:
            time_a = time_a.replace(tzinfo=timezone.utc)
        if time_b.tzinfo is None:
            time_b = time_b.replace(tzinfo=timezone.utc)
        time_diff_hours = abs((time_a - time_b).total_seconds()) / 3600.0

        is_text_match = sim >= settings.DUPLICATE_SIMILARITY_THRESHOLD
        is_geo_match = dist_meters <= settings.DUPLICATE_DISTANCE_METERS
        is_time_match = time_diff_hours <= settings.DUPLICATE_TIME_WINDOW_HOURS

        is_candidate = is_text_match and is_geo_match and is_time_match

        summary = (
            f"Similarity: {sim_pct}% · Distance: {dist_meters}m · Time Window: {round(time_diff_hours, 1)}h"
        )
        return is_candidate, sim_pct, dist_meters, summary


duplicate_detector_instance = DuplicateDetector()
