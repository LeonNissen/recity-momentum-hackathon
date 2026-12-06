"""Checks for development preservation and exclusion of the exposed first test."""

import copy
import unittest

from expand import audit, forbidden_test, is_forbidden


def record(key, split, annotation):
    return {"id": key, "split": split, "source_split": "val" if split == "test" else "train",
            "source_sha256": f"source-{key}", "image_sha256": f"crop-{key}",
            "target_annotation_id": annotation}


class ExpandedDataTests(unittest.TestCase):
    def setUp(self):
        self.old = [record("train/a/oldtrain", "train", 1), record("train/a/oldval", "val", 2),
                    record("val/a/oldtest", "test", 3)]
        self.forbidden = forbidden_test(self.old)
        self.new = [*copy.deepcopy(self.old[:2]), record("train/a/newtrain", "train", 4),
                    record("val/a/freshtest", "test", 5)]

    def test_preserves_development_and_excludes_previous_test(self):
        result = audit(self.new, self.old, self.forbidden)
        self.assertEqual(result["preserved_development_samples"], 2)
        self.assertEqual(result["excluded_previous_test_samples"], 1)
        self.assertEqual(result["counts"], {"train": 2, "val": 1, "test": 1})

    def test_old_membership_cannot_move(self):
        self.new[1]["split"] = "train"
        with self.assertRaisesRegex(ValueError, "membership changed"):
            audit(self.new, self.old, self.forbidden)

    def test_all_previous_test_identifiers_forbidden(self):
        for field in ("id", "source_sha256", "image_sha256", "target_annotation_id"):
            with self.subTest(field=field):
                leaked = record("val/a/looksdifferent", "test", 99)
                leaked[field] = self.old[-1][field]
                self.assertTrue(is_forbidden(leaked, self.forbidden))

    def test_duplicate_crop_rejected(self):
        self.new[-1]["image_sha256"] = self.new[0]["image_sha256"]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            audit(self.new, self.old, self.forbidden)

    def test_annotation_shared_between_splits_rejected(self):
        self.new[-1]["target_annotation_id"] = self.new[0]["target_annotation_id"]
        with self.assertRaisesRegex(ValueError, "Annotation shared"):
            audit(self.new, self.old, self.forbidden)

    def test_official_source_partition_is_checked(self):
        self.new[-1]["source_split"] = "train"
        with self.assertRaisesRegex(ValueError, "official source"):
            audit(self.new, self.old, self.forbidden)

    def test_missing_annotation_cannot_be_called_audited(self):
        self.new[-1]["target_annotation_id"] = None
        with self.assertRaisesRegex(ValueError, "Missing target"):
            audit(self.new, self.old, self.forbidden)


if __name__ == "__main__":
    unittest.main()
