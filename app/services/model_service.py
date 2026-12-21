import subprocess
from pathlib import Path 
import sys 
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.config import MODEL_KEY, LMSTUDIO_BASE_URL
import requests

def start_server():
    LMS_PATH = r"F:\LMStudio-data\bin\lms.exe"
    try:
        result = subprocess.run(
            [LMS_PATH, "server", "start"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except FileNotFoundError:
        raise RuntimeError("LM Studio CLI (lms) not found. Is it installed and on your PATH?")
    except subprocess.TimeoutExpired:
        raise RuntimeError("Starting the LM Studio server timed out.")

    if result.returncode != 0:
        raise RuntimeError(f"Could not start LM Studio server: {result.stderr.strip()}")

def get_loaded_ids(): # Helper function to see all the loaded models, to see if there are more than one copy of the same model. 
    URL = f"{LMSTUDIO_BASE_URL}/api/v1/models"
    try:
        response = requests.get(URL, timeout=5)
        response.raise_for_status()
        data = response.json()
    except requests.ConnectionError:
        raise RuntimeError("LM Studio server is not running.")
    except requests.Timeout:
        raise RuntimeError("Listing models timed out.")
    except requests.HTTPError as e:
        raise RuntimeError(f"List failed: {e.response.status_code} {e.response.text}")
    except ValueError:
        raise RuntimeError("Response was not valid JSON.")

    for model in data.get("models", []):
        if model.get("key") == MODEL_KEY:
            return [inst["id"] for inst in model.get("loaded_instances", [])] # This runs a for loop and all the indiceis of the for loop of the value will stored as a list. 
    return []

def load_model():
    if is_model_loaded():
        return
    lms_load_url = LMSTUDIO_BASE_URL+r"/api/v1/models/load" 
    body = {
        "model": MODEL_KEY,
        "flash_attention": True,
        "echo_load_config": True,
    }
    try:
        response = requests.post(lms_load_url, json=body, timeout=120) # requesting the LM Studio Rest API 
        response.raise_for_status()
    except requests.ConnectionError:
        raise RuntimeError("LM Studio server is not running.")
    except requests.Timeout:
        raise RuntimeError("Loading the model timed out.")
    except requests.HTTPError as e:
        raise RuntimeError(f"Load failed: {e.response.status_code} {e.response.text}")
    status = response.json()["status"]
    if status != "loaded":
        raise RuntimeError(f"Model did not load: {status}")

def unload_model():
    UNLOAD_URL = f"{LMSTUDIO_BASE_URL}/api/v1/models/unload"
    for instance_id in get_loaded_ids():
        body = {"instance_id": instance_id}
        try:
            response = requests.post(UNLOAD_URL, json=body, timeout=30)
            response.raise_for_status()
        except requests.ConnectionError:
            raise RuntimeError("LM Studio server is not running.")
        except requests.Timeout:
            raise RuntimeError("Unloading the model timed out.")
        except requests.HTTPError as e:
            raise RuntimeError(f"Unload failed: {e.response.status_code} {e.response.text}")

def is_model_loaded():
    return len(get_loaded_ids()) > 0
