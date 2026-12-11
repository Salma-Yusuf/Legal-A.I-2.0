
import unittest
from unittest.mock import patch, Mock

from multilingual.language_validator import validate_language


class TestLanguageValidator(unittest.TestCase):

    def setUp(self):
        self.detector = Mock()

        self.patcher = patch(
            "multilingual.language_validator.load_language_detector",
            return_value=self.detector
        )

        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()

    def set_prediction(self, code, confidence=0.99):
        self.detector.predict.return_value = (
            (f"__label__{code}",),
            [confidence]
        )

    def test_valid_english(self):
        self.set_prediction("eng_Latn")
        result = validate_language(
            "Everyone has the right to personal liberty.",
            "English"
        )
        self.assertEqual(result["status"], "valid")

    def test_valid_yoruba(self):
        self.set_prediction("yor_Latn")
        result = validate_language(
            "Gbogbo eniyan ni ẹtọ si ominira ara ẹni.",
            "Yoruba"
        )
        self.assertEqual(result["status"], "valid")

    def test_valid_hausa(self):
        self.set_prediction("hau_Latn")
        result = validate_language(
            "Kowane mutum yana da hakkin samun yancin kai.",
            "Hausa"
        )
        self.assertEqual(result["status"], "valid")

    def test_valid_igbo(self):
        self.set_prediction("ibo_Latn")
        result = validate_language(
            "Onye ọ bụla nwere ikike na nnwere onwe nkeonwe.",
            "Igbo"
        )
        self.assertEqual(result["status"], "valid")

    def test_language_mismatch(self):
        self.set_prediction("yor_Latn")
        result = validate_language(
            "Gbogbo eniyan ni ẹtọ si ominira ara ẹni.",
            "Hausa"
        )
        self.assertEqual(result["status"], "mismatch")

    def test_empty_question(self):
        result = validate_language("", "English")
        self.assertEqual(result["status"], "empty")

    def test_invalid_language(self):
        result = validate_language("This is a legal question.", "French")
        self.assertEqual(result["status"], "invalid_selection")

    def test_short_question(self):
        result = validate_language("Hello there", "English")
        self.assertEqual(result["status"], "uncertain")

    def test_low_confidence(self):
        self.set_prediction("eng_Latn", 0.40)
        result = validate_language(
            "Everyone has the right to personal liberty.",
            "English"
        )
        self.assertEqual(result["status"], "uncertain")

    def test_unsupported_language(self):
        self.set_prediction("fra_Latn")
        result = validate_language(
            "Everyone has the right to personal liberty.",
            "English"
        )
        self.assertEqual(result["status"], "unsupported")

    def test_detector_failure(self):
        self.detector.predict.side_effect = RuntimeError("Model unavailable")
        result = validate_language(
            "Everyone has the right to personal liberty.",
            "English"
        )
        self.assertEqual(result["status"], "detector_unavailable")


if __name__ == "__main__":
    unittest.main()
