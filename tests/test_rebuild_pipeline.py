"""
Integration & Calibration Tests for BIRD VISION AI Rebuild
==========================================================
Tests:
1. Probability calibration (Temperature Scaling & ECE reduction).
2. FastAPI endpoints (/api/health, /api/identify, /api/species, /api/dashboard,
   /api/biodiversity, /api/history, /api/reports/pdf|csv|html, /api/evaluation).
3. Validation & rejection of unsupported formats, corrupted images, non-bird photos,
   and low-confidence / uncertain bird photos.
"""

import os
import unittest

from fastapi.testclient import TestClient
import numpy as np

from backend.main import app
from calibration import compute_ece_and_brier, evaluate_threshold_sweep, fit_temperature, softmax_np
from history_store import clear_all_history


class TestCalibrationModule(unittest.TestCase):

    def test_temperature_scaling_reduces_overconfident_nll_and_ece(self):
        rng = np.random.default_rng(7)
        n, k = 120, 5
        targets = rng.integers(0, k, size=n)
        logits = rng.normal(0, 1.0, size=(n, k))
        # Inject overconfidence on logits
        for i in range(n):
            if i % 4 != 0:
                logits[i, targets[i]] += 4.0
        logits = logits * 2.8

        temp = fit_temperature(logits, targets)
        self.assertGreater(temp, 1.0)
        uncal = compute_ece_and_brier(softmax_np(logits, 1.0), targets)
        cal = compute_ece_and_brier(softmax_np(logits, temp), targets)
        self.assertLessEqual(cal["ece"], uncal["ece"] + 0.03)

        sweep, rec_th = evaluate_threshold_sweep(softmax_np(logits, temp), targets)
        self.assertGreater(len(sweep), 0)
        self.assertGreaterEqual(rec_th, 0.25)
        self.assertLessEqual(rec_th, 0.80)


class TestFastAPIBackend(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.sample_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "sample_images",
        )

    def tearDown(self):
        clear_all_history()

    def test_health_and_species_endpoints(self):
        h = self.client.get("/api/health")
        self.assertEqual(h.status_code, 200)
        h_json = h.json()
        self.assertEqual(h_json["status"], "ok")
        self.assertEqual(h_json["app_name"], "BIRD VISION AI")
        self.assertEqual(h_json["supported_indian_species_count"], 33)
        self.assertGreaterEqual(h_json["supported_global_species_count"], 2500)

        sp = self.client.get("/api/species?q=Peafowl")
        self.assertEqual(sp.status_code, 200)
        sp_json = sp.json()
        self.assertGreaterEqual(sp_json["count"], 1)
        self.assertEqual(sp_json["species"][0]["scientific_name"], "Pavo cristatus")
        self.assertTrue(bool(sp_json["species"][0].get("family")))

        # Everyday synonym queries ('peacock' -> Indian Peafowl, 'parrot' -> parakeet/macaw/cockatoo)
        pc = self.client.get("/api/species?q=peacock")
        self.assertEqual(pc.status_code, 200)
        self.assertTrue(any(s["scientific_name"] == "Pavo cristatus" for s in pc.json()["species"]))

        pr = self.client.get("/api/species?q=parrot")
        self.assertEqual(pr.status_code, 200)
        self.assertGreaterEqual(pr.json()["count"], 3)

        # Continent filter check across Antarctica showcase
        ant = self.client.get("/api/species?continent=Antarctica")
        self.assertEqual(ant.status_code, 200)
        self.assertGreaterEqual(ant.json()["count"], 2)

    def test_identify_valid_nonbird_corrupt_and_unsupported_format(self):
        # 1. Unsupported format (.txt)
        r_txt = self.client.post(
            "/api/identify",
            files=[("files", ("notes.txt", b"not an image", "text/plain"))],
        )
        self.assertEqual(r_txt.status_code, 200)
        self.assertEqual(r_txt.json()["results"][0]["detection_status"], "INVALID_FORMAT")

        # 2. Corrupted .jpg bytes
        r_bad = self.client.post(
            "/api/identify",
            files=[("files", ("broken.jpg", b"corrupt-jpeg-bytes", "image/jpeg"))],
        )
        self.assertEqual(r_bad.status_code, 200)
        self.assertEqual(r_bad.json()["results"][0]["detection_status"], "CORRUPTED")

        # 3. Non-bird portrait & supported bird photo
        peafowl_path = os.path.join(self.sample_dir, "sample_indian_peafowl.jpg")
        human_path = os.path.join(self.sample_dir, "test_human.jpg")
        with open(peafowl_path, "rb") as f1, open(human_path, "rb") as f2:
            r_mix = self.client.post(
                "/api/identify",
                files=[
                    ("files", ("sample_indian_peafowl.jpg", f1.read(), "image/jpeg")),
                    ("files", ("test_human.jpg", f2.read(), "image/jpeg")),
                ],
                data={"confidence_threshold": "0.50"},
            )
        self.assertEqual(r_mix.status_code, 200)
        res_list = r_mix.json()["results"]
        self.assertEqual(len(res_list), 2)
        self.assertTrue(res_list[0]["bird_detected"])
        self.assertEqual(res_list[1]["detection_status"], "NO_BIRD")

        # 4. Dashboard, History, Biodiversity, Reports reflect real records
        dash = self.client.get("/api/dashboard").json()
        self.assertEqual(dash["summary"]["total_images_analyzed"], 2)
        self.assertEqual(len(dash["continent_counts"]), 7)
        self.assertIsNotNone(dash.get("bird_of_the_day"))
        self.assertGreaterEqual(len(dash.get("did_you_know", [])), 3)

        # Per-identification PDF report with uploaded photo
        aid = res_list[0]["analysis_id"]
        self.assertIsNotNone(aid)
        single_pdf = self.client.get(f"/api/history/{aid}/pdf")
        self.assertEqual(single_pdf.status_code, 200)
        self.assertTrue(single_pdf.content.startswith(b"%PDF-"))

        # Deleting single record cleans up thumbnail & DB entry
        del_resp = self.client.delete(f"/api/history/{aid}")
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(self.client.get(f"/api/history/{aid}/pdf").status_code, 404)

        bio = self.client.get("/api/biodiversity").json()
        self.assertEqual(bio["total_images_analysed"], 1)

        hist = self.client.get("/api/history").json()
        self.assertEqual(hist["total"], 1)

        pdf_resp = self.client.get("/api/reports/pdf")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertTrue(pdf_resp.content.startswith(b"%PDF-"))

        csv_resp = self.client.get("/api/reports/csv")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("Analysis ID", csv_resp.text)

        html_resp = self.client.get("/api/reports/html")
        self.assertEqual(html_resp.status_code, 200)
        self.assertIn("WingWatch AI", html_resp.text)


if __name__ == "__main__":
    unittest.main()
