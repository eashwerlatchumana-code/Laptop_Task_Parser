import sys 
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.model_service import * 
import time 
start = time.perf_counter() 
print(get_loaded_ids())
load_model()
load_model()
print(get_loaded_ids())
unload_model()
end = time.perf_counter()
print(is_model_loaded())
print(f"Total time: {end - start:.4f} seconds")