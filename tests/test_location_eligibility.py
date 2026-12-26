import unittest

from engine.location_eligibility import (
    evaluate_location,
    is_ambiguous_remote_location,
    is_india_eligible_location,
    is_location_eligible,
    is_target_city_location,
    match_target_city,
)


class LocationEligibilityTests(unittest.TestCase):

    def test_local_target_cities_are_eligible(self):
        cases = [
            ("Nagpur", "Nagpur"),
            ("Pune, Maharashtra", "Pune"),
            ("Hyderabad, Telangana, India", "Hyderabad"),
        ]
        for location, expected_city in cases:
            with self.subTest(location=location):
                result = evaluate_location(location, is_remote=False)
                self.assertTrue(result.eligible)
                self.assertEqual(result.reason, "target_city")
                self.assertEqual(result.matched_city, expected_city)
                self.assertEqual(result.location, location)
                self.assertFalse(result.is_remote)
                self.assertFalse(result.review_required)
                self.assertTrue(is_target_city_location(location))
                self.assertTrue(is_location_eligible(location))

    def test_local_non_target_cities_are_rejected(self):
        for location in ["Mumbai", "Bengaluru, India", "Delhi NCR", "Puneet"]:
            with self.subTest(location=location):
                result = evaluate_location(location, is_remote=False)
                self.assertFalse(result.eligible)
                self.assertEqual(result.reason, "outside_target_locations")
                self.assertFalse(result.review_required)
                self.assertEqual(result.location, location)
                self.assertFalse(is_target_city_location(location))

    def test_remote_india_eligible_locations_are_accepted(self):
        for location in ["India", "Remote - India", "India only", "Pune, India"]:
            with self.subTest(location=location):
                result = evaluate_location(location, is_remote=True)
                self.assertTrue(result.eligible)
                self.assertEqual(result.reason, "remote_india_eligible")
                self.assertFalse(result.review_required)
                self.assertEqual(result.location, location)
                self.assertTrue(result.is_remote)
                self.assertTrue(is_india_eligible_location(location))

    def test_remote_worldwide_is_rejected_and_flagged_for_review(self):
        result = evaluate_location("Worldwide", is_remote=True)
        self.assertFalse(result.eligible)
        self.assertEqual(result.reason, "ambiguous_remote_location")
        self.assertTrue(result.review_required)
        self.assertEqual(result.location, "Worldwide")
        self.assertTrue(is_ambiguous_remote_location("Worldwide"))
        self.assertTrue(is_ambiguous_remote_location("Anywhere"))
        self.assertTrue(is_ambiguous_remote_location("APAC"))
        self.assertFalse(is_india_eligible_location("Worldwide"))

    def test_missing_or_blank_location_is_never_eligible(self):
        for location in [None, "", "   "]:
            for is_remote in [False, True]:
                with self.subTest(location=location, is_remote=is_remote):
                    result = evaluate_location(location, is_remote=is_remote)
                    self.assertFalse(result.eligible)
                    self.assertEqual(result.reason, "missing_location")
                    self.assertFalse(result.review_required)

    def test_remote_non_india_locations_are_rejected(self):
        for location in ["USA only", "Europe", "Canada"]:
            with self.subTest(location=location):
                result = evaluate_location(location, is_remote=True)
                self.assertFalse(result.eligible)
                self.assertIn(
                    result.reason,
                    ("remote_not_india_eligible", "ambiguous_remote_location"),
                )

    def test_india_marker_uses_word_boundaries(self):
        self.assertFalse(is_india_eligible_location("Indianapolis, USA"))
        result = evaluate_location("Indianapolis, USA", is_remote=True)
        self.assertFalse(result.eligible)
        self.assertFalse(is_target_city_location("Puneet"))

    def test_target_city_matching_can_use_custom_cities(self):
        self.assertTrue(is_target_city_location("Pune", ["Pune"]))
        self.assertFalse(is_target_city_location("Nagpur", ["Pune"]))
        result = evaluate_location(
            "Nagpur",
            is_remote=False,
            target_cities=["Pune"],
        )
        self.assertFalse(result.eligible)
        self.assertEqual(match_target_city("Nagpur, India", ["Pune", "Nagpur"]), "Nagpur")


if __name__ == "__main__":
    unittest.main()
