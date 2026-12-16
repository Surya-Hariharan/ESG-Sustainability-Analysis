import os

from dotenv import load_dotenv

load_dotenv()  # optional .env in the working directory (see .env.template)


def _list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


CORS_ORIGINS = _list(os.getenv("CORS_ORIGINS", "http://127.0.0.1:8080,http://localhost:8080"))
