import unittest
from unittest.mock import patch

import run


class ServerStartupTests(unittest.TestCase):

    @patch("run.uvicorn.run")
    def test_remote_bind_disables_auto_reload(self, uvicorn_run):
        with (
            patch("run.API_HOST", "0.0.0.0"),
            patch("run.API_PORT", 8080)
        ):
            run.run_server()

        uvicorn_run.assert_called_once_with(
            "app:app",
            host="0.0.0.0",
            port=8080,
            reload=False
        )

    @patch("run.uvicorn.run")
    def test_loopback_bind_keeps_development_auto_reload(self, uvicorn_run):
        with (
            patch("run.API_HOST", "127.0.0.1"),
            patch("run.API_PORT", 8000)
        ):
            run.run_server()

        uvicorn_run.assert_called_once_with(
            "app:app",
            host="127.0.0.1",
            port=8000,
            reload=True
        )


if __name__ == "__main__":
    unittest.main()
