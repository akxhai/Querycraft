import unittest

from config import validate_security_settings


class SecurityConfigurationTests(unittest.TestCase):

    def test_loopback_api_can_run_without_authentication(self):
        validate_security_settings(
            "127.0.0.1",
            None,
            "http://localhost:11434",
            None
        )

    def test_non_loopback_api_requires_a_key(self):
        with self.assertRaisesRegex(ValueError, "API_KEY is required"):
            validate_security_settings(
                "0.0.0.0",
                None,
                "http://localhost:11434",
                None
            )

    def test_api_key_must_have_minimum_length(self):
        with self.assertRaisesRegex(ValueError, "32 characters"):
            validate_security_settings(
                "127.0.0.1",
                "too-short",
                "http://localhost:11434",
                None
            )

    def test_remote_ollama_key_requires_https(self):
        with self.assertRaisesRegex(ValueError, "requires HTTPS"):
            validate_security_settings(
                "127.0.0.1",
                None,
                "http://ollama.example.com",
                "ollama-key"
            )

    def test_https_remote_ollama_key_is_allowed(self):
        validate_security_settings(
            "127.0.0.1",
            None,
            "https://ollama.example.com",
            "ollama-key"
        )


if __name__ == "__main__":
    unittest.main()
