"""
Unit Tests for Biodiversity Estimation & Two-Stage Bird Recognition Pipeline
============================================================================
Tests:
1. Ecological mathematical formulations (Richness S, Relative Abundance p_i,
   Shannon H', Evenness J', Simpson D, Gini-Simpson 1-D).
2. Biodiversity safeguard: Rejected human/non-bird/uncertain records are strictly excluded.
3. Stage 1 BirdDetector & Stage 2 BirdClassifier on:
   - Supported resident & migratory bird images
   - Unsupported bird species ("Unknown or unsupported bird species.")
   - Human portraits ("No bird detected. Please upload a bird photograph.")
   - Non-bird animals: dog, cat, cow ("No bird detected. Please upload a bird photograph.")
   - Non-bird objects: vehicle, abstract noise ("No bird detected. Please upload a bird photograph.")
   - Mixed Person + Bird photograph (accepts and identifies the bird)
   - Multiple Birds photograph (identifies both birds)
   - Blurry / unclear image ("Unable to confirm a bird. Please upload a clearer image.")
"""

import os
import math
import unittest
from PIL import Image

from biodiversity import (
    calculate_species_richness,
    calculate_relative_abundance,
    calculate_shannon_index,
    calculate_simpson_index,
    compute_biodiversity_dataframe
)
from model import (
    BirdClassifier,
    MSG_NO_BIRD,
    MSG_UNCERTAIN_BIRD,
    MSG_UNSUPPORTED_SPECIES
)


class TestBiodiversityIndices(unittest.TestCase):
    
    def test_species_richness(self):
        self.assertEqual(calculate_species_richness({}), 0)
        counts = {"Indian Peafowl": 5, "House Sparrow": 10, "Common Myna": 2}
        self.assertEqual(calculate_species_richness(counts), 3)
        counts_with_zero = {"Indian Peafowl": 5, "Bar-headed Goose": 0}
        self.assertEqual(calculate_species_richness(counts_with_zero), 1)

    def test_relative_abundance_sum_to_one(self):
        counts = {"Species A": 20, "Species B": 30, "Species C": 50}
        p = calculate_relative_abundance(counts)
        self.assertAlmostEqual(p["Species A"], 0.20, places=3)
        self.assertAlmostEqual(p["Species B"], 0.30, places=3)
        self.assertAlmostEqual(p["Species C"], 0.50, places=3)
        self.assertAlmostEqual(sum(p.values()), 1.0, places=3)

    def test_single_species_monoculture(self):
        """When only one species exists: H' = 0, D = 1.0, 1 - D = 0.0"""
        counts = {"Indian Peafowl": 100}
        h, j = calculate_shannon_index(counts)
        d, one_minus_d, inv_d = calculate_simpson_index(counts)
        
        self.assertEqual(h, 0.0)
        self.assertEqual(d, 1.0)
        self.assertEqual(one_minus_d, 0.0)
        self.assertEqual(inv_d, 1.0)

    def test_uniform_distribution(self):
        S = 4
        counts = {f"Species {i}": 25 for i in range(S)}
        h, j = calculate_shannon_index(counts)
        d, one_minus_d, _ = calculate_simpson_index(counts)
        
        expected_h = round(math.log(S), 4)
        expected_d = round(1.0 / S, 4)
        expected_one_minus_d = round(1.0 - (1.0 / S), 4)
        
        self.assertAlmostEqual(h, expected_h, places=3)
        self.assertAlmostEqual(j, 1.0, places=3)
        self.assertAlmostEqual(d, expected_d, places=3)
        self.assertAlmostEqual(one_minus_d, expected_one_minus_d, places=3)

    def test_empty_observations_dataframe(self):
        df, metrics = compute_biodiversity_dataframe([])
        self.assertEqual(metrics["total_observations"], 0)
        self.assertEqual(metrics["species_richness"], 0)
        self.assertEqual(metrics["shannon_index"], 0.0)
        self.assertEqual(metrics["simpson_diversity"], 0.0)
        self.assertTrue(df.empty)

    def test_rejected_non_bird_excluded_from_biodiversity(self):
        """Ensure rejected human, animal, and uncertain records never enter biodiversity statistics."""
        mixed_records = [
            {"species": "Indian Peafowl", "confidence": 0.90, "bird_detected": True, "is_uncertain": False},
            {"species": "House Sparrow", "confidence": 0.96, "bird_detected": True, "is_uncertain": False},
            {"species": "No Bird Detected", "confidence": 0.0, "bird_detected": False, "is_uncertain": True},
            {"species": "Unknown or unsupported bird species.", "confidence": 0.36, "bird_detected": True, "is_uncertain": True},
            {"species": "Uncertain / Unverified", "confidence": 0.25, "bird_detected": False, "is_uncertain": True},
        ]
        df, metrics = compute_biodiversity_dataframe(mixed_records)
        self.assertEqual(metrics["total_observations"], 2)
        self.assertEqual(metrics["species_richness"], 2)
        self.assertEqual(set(df["Species"].tolist()), {"Indian Peafowl", "House Sparrow"})


class TestTwoStageBirdPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.clf = BirdClassifier()
        cls.sample_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "sample_images"
        )

    def _predict_sample(self, filename: str):
        path = os.path.join(self.sample_dir, filename)
        self.assertTrue(os.path.exists(path), f"Sample image missing: {path}")
        with Image.open(path) as img:
            return self.clf.predict(img, confidence_threshold=0.50)

    def test_supported_resident_and_migratory_birds(self):
        expected = {
            "sample_indian_peafowl.jpg": "Indian Peafowl",
            "sample_house_sparrow.jpg": "House Sparrow",
            "sample_bar_headed_goose.jpg": "Bar-headed Goose",
            "test_shoveler.jpg": "Northern Shoveler",
            "test_crane.jpg": "Demoiselle Crane",
        }
        for fname, exp_species in expected.items():
            res = self._predict_sample(fname)
            self.assertTrue(res["bird_detected"], f"Expected bird detected in {fname}")
            self.assertFalse(res["is_uncertain"], f"Expected confident prediction in {fname}")
            self.assertTrue(res["can_accept_biodiversity"])
            self.assertEqual(res["top_species"], exp_species)

    def test_global_non_indian_birds_and_abstention_guard(self):
        # BioCLIP Global identifies non-Indian birds accurately
        expected_global = {
            "sample_common_myna.jpg": "Blue-and-gold Macaw",
            "sample_kingfisher.jpg": "Common Kingfisher",
        }
        for fname, exp_species in expected_global.items():
            res = self._predict_sample(fname)
            self.assertTrue(res["bird_detected"])
            self.assertFalse(res["is_uncertain"])
            self.assertEqual(res["top_species"], exp_species)

        # Abstention mechanism still triggers when threshold is stricter than model confidence
        with Image.open(os.path.join(self.sample_dir, "test_crane.jpg")) as img:
            strict_res = self.clf.predict(img, confidence_threshold=0.995)
        self.assertTrue(strict_res["bird_detected"])
        self.assertTrue(strict_res["is_uncertain"])
        self.assertFalse(strict_res["can_accept_biodiversity"])
        self.assertEqual(strict_res["status_message"], MSG_UNSUPPORTED_SPECIES)

    def test_reject_human_and_non_bird_animals_and_objects(self):
        non_bird_files = [
            "test_human.jpg",
            "test_dog.jpg",
            "test_cat.jpg",
            "test_cow.jpg",
            "test_car.jpg",
            "sample_unknown_noise.jpg",
        ]
        for fname in non_bird_files:
            res = self._predict_sample(fname)
            self.assertFalse(res["bird_detected"], f"Should reject non-bird image: {fname}")
            self.assertEqual(res["detection_status"], "NO_BIRD")
            self.assertEqual(res["status_message"], MSG_NO_BIRD)
            self.assertFalse(res["can_accept_biodiversity"])

    def test_person_and_bird_mixed_image(self):
        res = self._predict_sample("test_person_and_bird.jpg")
        self.assertTrue(res["bird_detected"])
        self.assertEqual(res["detection_status"], "BIRD_CONFIRMED")
        non_bird_labels = [x["label"] for x in res["detected_non_birds"]]
        self.assertIn("person", non_bird_labels)

    def test_multiple_birds_image(self):
        res = self._predict_sample("test_multiple_birds.jpg")
        self.assertTrue(res["bird_detected"])
        self.assertEqual(len(res["detected_birds"]), 2)
        species_found = {b["top_species"] for b in res["detected_birds"]}
        self.assertIn("Indian Peafowl", species_found)
        self.assertTrue(res["can_accept_biodiversity"])

    def test_uncertain_blurry_image(self):
        res = self._predict_sample("test_blurry_unclear.jpg")
        self.assertFalse(res["bird_detected"])
        self.assertTrue(res["detector_uncertain"])
        self.assertEqual(res["detection_status"], "UNCERTAIN_BIRD")
        self.assertEqual(res["status_message"], MSG_UNCERTAIN_BIRD)
        self.assertFalse(res["can_accept_biodiversity"])

    def test_complete_species_dossier_fields(self):
        from species_data import get_complete_species_dossier
        d = get_complete_species_dossier("Indian Peafowl")
        self.assertEqual(d["species_name"], "Indian Peafowl")
        self.assertEqual(d["scientific_name"], "Pavo cristatus")
        self.assertEqual(d["order"], "Galliformes")
        self.assertEqual(d["family"], "Phasianidae")
        self.assertIn("Linnaeus", d["authority"])
        self.assertIn("Mor", d["vernacular_names"])
        self.assertIn("100", d["body_length"])
        self.assertIn("Schedule I", d["wpa_schedule"])
        self.assertIn("Systema Naturae", d["discovery_history"])
        self.assertIn("survey_stats", d)

    def test_generate_final_report_markdown_and_html(self):
        from species_data import generate_bird_final_report_markdown, generate_bird_final_report_html, generate_bird_final_report_pdf
        md = generate_bird_final_report_markdown("Indian Peafowl")
        self.assertIn("# COMPREHENSIVE AVIAN FINAL REPORT & SCIENTIFIC DOSSIER", md)
        self.assertIn("Pavo cristatus", md)
        self.assertIn("Morphology, Biometrics", md)
        self.assertIn("Historical Discovery", md)
        
        html = generate_bird_final_report_html("Indian Peafowl")
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("Indian Peafowl", html)
        self.assertIn("Pavo cristatus", html)
        self.assertIn("Taxonomic Classification", html)
        self.assertIn("Historical Discovery", html)

        pdf_bytes = generate_bird_final_report_pdf("Indian Peafowl")
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(len(pdf_bytes) > 2000, "PDF byte stream should be substantial")
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"), "Stream should begin with PDF signature")


if __name__ == "__main__":
    unittest.main()
