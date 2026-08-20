import time
import os
from pathlib import Path

WATCH_DIR = "C:/temp_ai_gen"

def generate_burn_in_payloads(count=100):
    print(f"Initializing Burn-In Sequence: Dropping {count} payloads into {WATCH_DIR}...")
    
    # Ensure directory exists
    Path(WATCH_DIR).mkdir(parents=True, exist_ok=True)
    
    # Generate a dummy binary payload representing a .glb file
    # GLB magic number is 'glTF' (0x46546C67), version 2 (0x00000002)
    # This is a minimal valid header to pass simple file type checks.
    dummy_glb_content = b'glTF\x02\x00\x00\x00\x00\x00\x00\x00' + (b'\x00' * 1024)
    
    start_time = time.time()
    
    for i in range(count):
        file_path = Path(WATCH_DIR) / f"burn_in_mesh_{i:03d}.glb"
        with open(file_path, "wb") as f:
            f.write(dummy_glb_content)
            
    end_time = time.time()
    duration = end_time - start_time
    
    print(f"Burn-In Complete.")
    print(f"Dropped {count} files in {duration:.4f} seconds.")
    print("Watcher Daemon should now capture these in a single sliding window batch.")

if __name__ == "__main__":
    generate_burn_in_payloads(100)
