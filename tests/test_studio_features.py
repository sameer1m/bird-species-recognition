"""
Unit Tests for SQLite History Store & Report Generator
====================================================
"""

import os
import tempfile
import unittest

from history_store import (
    classify_confidence_status,
    clear_all_history,
    delete_analysis_record,
    get_all_history,
    get_dashboard_summary,
    init_db,
    save_analysis_record,
    search_history,
)
from report_generator import (
    generate_analysis_csv,
    generate_analysis_html,
    generate_analysis_pdf,
)


class TestHistoryAndReports(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test_history.db")
        init_db(self.db_path)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_empty_dashboard_summary_has_no_fake_stats(self):
        records = get_all_history(self.db_path)
        summary = get_dashboard_summary(records)
        self.assertEqual(summary["total_images_analyzed"], 0)
        self.assertEqual(summary["total_bird_detections"], 0)
        self.assertEqual(summary["unique_species_identified"], 0)
        self.assertEqual(summary["average_confidence_percent"], "N/A")
        self.assertEqual(summary["most_frequent_species"], "N/A")

    def test_crud_search_and_reports(self):
        id1 = save_analysis_record(
            {
                "filename": "peafowl.jpg",
                "image_dimensions": "800 x 600 px",
                "file_size_bytes": 12345,
                "predicted_species": "Indian Peafowl",
                "scientific_name": "Pavo cristatus",
                "confidence": 0.94,
                "confidence_percent": "94.0%",
                "confidence_status": classify_confidence_status(True, "BIRD_CONFIRMED", False, 0.94),
                "detection_status": "BIRD_CONFIRMED",
                "bird_detected": True,
                "is_uncertain": False,
                "bird_count": 1,
                "status_message": "Species Identified with High Confidence",
            },
            db_path=self.db_path,
        )
        id2 = save_analysis_record(
            {
                "filename": "human.jpg",
                "image_dimensions": "640 x 480 px",
                "file_size_bytes": 5432,
                "predicted_species": "No Bird Detected",
                "scientific_name": "",
                "confidence": 0.0,
                "confidence_percent": "0.0%",
                "confidence_status": classify_confidence_status(False, "NO_BIRD", True, 0.0),
                "detection_status": "NO_BIRD",
                "bird_detected": False,
                "is_uncertain": True,
                "bird_count": 0,
                "status_message": "No bird detected. Please upload a bird photograph.",
            },
            db_path=self.db_path,
        )

        all_recs = get_all_history(self.db_path)
        self.assertEqual(len(all_recs), 2)

        summary = get_dashboard_summary(all_recs)
        self.assertEqual(summary["total_images_analyzed"], 2)
        self.assertEqual(summary["total_bird_detections"], 1)
        self.assertEqual(summary["unique_species_identified"], 1)
        self.assertEqual(summary["most_frequent_species"], "Indian Peafowl")

        filtered = search_history(query="peafowl", db_path=self.db_path)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["analysis_id"], id1)

        csv_txt = generate_analysis_csv(all_recs)
        self.assertIn("Indian Peafowl", csv_txt)
        self.assertIn("Pavo cristatus", csv_txt)

        html_txt = generate_analysis_html(all_recs)
        self.assertIn("WingWatch AI", html_txt)
        self.assertIn("Indian Peafowl", html_txt)

        pdf_bytes = generate_analysis_pdf(all_recs)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 1500)

        self.assertTrue(delete_analysis_record(id2, db_path=self.db_path))
        self.assertEqual(len(get_all_history(self.db_path)), 1)

        cleared = clear_all_history(self.db_path)
        self.assertEqual(cleared, 1)
        self.assertEqual(len(get_all_history(self.db_path)), 0)


if __name__ == "__main__":
    unittest.main()
