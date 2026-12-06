import json
import unittest
from unittest.mock import patch

from bonus_model import review_seattle as review


class BlindReview(unittest.TestCase):
    def setUp(self):
        # The locked experiment remains 69 cases; publication is a separate 65-find choice.
        population = patch.object(review, "HERE", review.HERE / "frozen-69")
        population.start()
        self.addCleanup(population.stop)

    def test_blank_packet_hides_predictions_and_counts_missing(self):
        packet = review.packet()
        self.assertEqual(packet, json.loads(review.PACKET.read_text()))
        for feature in packet["features"]:
            self.assertEqual(set(feature["properties"]),
                             {"case", "target_date", "label", "image_source", "image_date", "notes"})
        self.assertEqual(review.score(packet)["all"]["missing"], len(packet["features"]))

    def test_uncertain_and_missing_stay_separate_and_duplicates_fail(self):
        packet = review.packet()
        rows = packet["features"]
        rows[0]["properties"]["label"] = "uncertain"
        rows[1]["properties"]["label"] = "other"
        with self.assertRaises(ValueError):
            review.score(packet)
        rows[1]["properties"].update(image_source="fixture", image_date="2025-06-08")
        rows.reverse()
        self.assertEqual(review.score(packet)["all"],
                         dict(agree=0, disagree=1, uncertain=1, missing=len(rows) - 2))
        rows.append(rows[0])
        with self.assertRaises(ValueError):
            review.score(packet)
