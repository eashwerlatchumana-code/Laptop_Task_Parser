import os
from dotenv import load_dotenv

load_dotenv()


def _require(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required setting: {name} (check your .env file)")
    return value


LMSTUDIO_BASE_URL = _require("LM_URL")
MODEL_KEY = _require("MODEL_KEY")
TEMPERATURE = 0.1
REQUEST_TIMEOUT_SECONDS = 30