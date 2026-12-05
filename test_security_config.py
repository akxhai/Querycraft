import unittest

from config import validate_security_settings


class SecurityConfigurationTests(unittest.TestCase):

    def test_loopback_api_can_run_without_authentication(self):
        validate_security_settings(
            "127.0.0.1",
            None
        )

    def test_non_loopback_api_requires_a_key(self):
        with self.assertRaisesRegex(ValueError, "API_KEY is required"):
            validate_security_settings(
                "0.0.0.0",
                None
            )

    def test_api_key_must_have_minimum_length(self):
        with self.assertRaisesRegex(ValueError, "32 characters"):
            validate_security_settings(
                "127.0.0.1",
                "too-short"
            )


if __name__ == "__main__":
    unittest.main()
