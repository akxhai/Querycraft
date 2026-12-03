import importlib
import unittest


class EnvironmentTests(unittest.TestCase):

    def test_runtime_dependencies_are_importable(self):
        modules = (
            "fastapi",
            "openpyxl",
            "pandas",
            "dotenv",
            "sqlglot",
            "uvicorn"
        )

        for module in modules:
            with self.subTest(module=module):
                self.assertIsNotNone(importlib.import_module(module))


if __name__ == "__main__":
    unittest.main()