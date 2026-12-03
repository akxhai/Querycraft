import uvicorn

from config import API_HOST, API_PORT, is_loopback_host


def run_server():
    uvicorn.run(
        "app:app",
        host=API_HOST,
        port=API_PORT,
        reload=is_loopback_host(API_HOST)
    )


if __name__ == "__main__":
    run_server()
