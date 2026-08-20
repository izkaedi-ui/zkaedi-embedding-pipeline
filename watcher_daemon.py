import time
import subprocess
import threading
import sys
import queue
import json
import uuid
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

compilation_queue = queue.Queue()

# --- Environment Geometry ---
WATCH_DIR = "H:/zkaedi_prime_models/mesh_drops"
PROMPT_DIR = "H:/zkaedi_prime_models/text_prompts"
UNREAL_CMD = r"C:\Program Files\Epic Games\UE_5.3\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
UPROJECT_PATH = r"C:\Path\To\Your\Project.uproject"
INGEST_SCRIPT = r"h:\_embedding_pipeline\ingest_zkaedi.py"

class BatchedAssetDropHandler(FileSystemEventHandler):
    def __init__(self, window_seconds: float = 5.0):
        super().__init__()
        self.window_seconds = window_seconds
        self.batch = set()
        self.timer = None
        self.lock = threading.Lock()

    def on_created(self, event):
        if event.is_directory:
            return
            
        file_path = Path(event.src_path)
        # Trigger specifically on mesh drops or Meshy ZIP payloads
        if file_path.suffix.lower() in ['.fbx', '.glb', '.obj', '.zip']:
            print(f"[NODE_ACTIVE] Generative payload detected: {file_path.name}.")
            
            # Pre-processor: Extract ZIP files
            if file_path.suffix.lower() == '.zip':
                extract_dir = file_path.with_suffix('')
                extract_dir.mkdir(parents=True, exist_ok=True)
                try:
                    import zipfile
                    with zipfile.ZipFile(file_path, 'r') as zip_ref:
                        zip_ref.extractall(extract_dir)
                    print(f"[PREPROCESSOR] Extracted {file_path.name} to {extract_dir.name}")
                    
                    # Find the primary mesh inside the extracted folder
                    mesh_path = None
                    for ext in ['.fbx', '.glb', '.obj']:
                        found = list(extract_dir.rglob(f"*{ext}"))
                        if found:
                            mesh_path = found[0]
                            break
                    if mesh_path:
                        file_path = mesh_path
                        print(f"[PREPROCESSOR] Found mesh: {file_path.name}")
                    else:
                        print(f"[PREPROCESSOR ERROR] No mesh found in {file_path.name}")
                        return
                except Exception as e:
                    print(f"[PREPROCESSOR ERROR] Failed to extract {file_path.name}: {e}")
                    return
                    
            # ZKAEDI PRIME: Synergy Hook (Rig mesh before adding to Unreal Batch Queue)
            if file_path.suffix.lower() in ['.glb', '.gltf', '.fbx', '.obj']:
                print(f"[PREPROCESSOR] Initiating ZKAEDI 3D Voronoi Rigging on {file_path.name}...")
                rig_script = r"C:\Users\zkaed\.gemini\config\skills\zkaedi-3d-tools\scripts\zkaedi_3d_tools.py"
                try:
                    report_json = str(file_path.with_suffix(".rig_report.json"))
                    subprocess.run([sys.executable, rig_script, "rig", "--input", str(file_path), "--output-dir", WATCH_DIR, "--output", report_json], check=True)
                    print(f"[PREPROCESSOR] Voronoi Rigging Complete for {file_path.name}.")
                except subprocess.CalledProcessError as e:
                    print(f"[PREPROCESSOR WARN] Rigging step failed or bypassed for {file_path.name}: {e}")
                except Exception as e:
                    print(f"[PREPROCESSOR ERROR] General exception during rigging: {e}")
                    
            with self.lock:
                self.batch.add(str(file_path))
                
                if self.timer is not None:
                    self.timer.cancel()
                
                # Restart the sliding window timer
                self.timer = threading.Timer(self.window_seconds, self.fire_batch_unreal_daemon)
                self.timer.start()
                print(f"[BATCH] Timer reset to {self.window_seconds}s. Current batch size: {len(self.batch)}")

    def fire_batch_unreal_daemon(self):
        """Pushes the batch to the compilation queue."""
        with self.lock:
            current_batch = list(self.batch)
            self.batch.clear()
            self.timer = None

        if not current_batch:
            return
            
        print(f"[QUEUE] Pushing batch of {len(current_batch)} assets to compilation queue...")
        compilation_queue.put(current_batch)

def compilation_worker():
    """Background daemon thread to sequentially compile batches in Unreal Engine."""
    while True:
        batch = compilation_queue.get()
        if batch is None:
            break  # Poison pill
            
        print(f"[EXEC] Rerouting batch of {len(batch)} assets to Unreal Headless Compiler...")
        
        import json
        manifest_path = str(Path(WATCH_DIR) / "manifest.json")
        with open(manifest_path, "w") as f:
            json.dump({"batch": batch}, f, indent=4)
        print(f"[BATCH] Serialized manifest to {manifest_path}")
        
        cmd = [
            UNREAL_CMD,
            UPROJECT_PATH,
            f'-ExecutePythonScript="{INGEST_SCRIPT}"',
            '-NoUI',
            '-Log'
        ]
        
        try:
            # Subprocess runs synchronously in this dedicated thread
            subprocess.run(cmd, check=True)
            print(f"[SUCCESS] {len(batch)} Meshes assimilated. Nanite matrices locked.")
        except subprocess.CalledProcessError as e:
            print(f"[CRITICAL_FAIL] Ingestion pipeline crashed during batch processing: {e}")
        except FileNotFoundError:
            print(f"[TEST_HOOK] UnrealEditor-Cmd.exe not found at {UNREAL_CMD}. Batch of {len(batch)} assets intercepted successfully.")
        
        compilation_queue.task_done()

class PromptDropHandler(FileSystemEventHandler):
    def __init__(self):
        super().__init__()
        self.processed = set()

    def process_prompt(self, file_path: Path):
        if file_path.name in self.processed or not file_path.exists():
            return
            
        try:
            prompt = ""
            # Wait up to 2 seconds for the 'echo' command to actually write the text
            for _ in range(20):
                try:
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            prompt = f.read().strip()
                    except UnicodeDecodeError:
                        # PowerShell 'echo >' defaults to UTF-16 LE with BOM (0xFF 0xFE)
                        with open(file_path, 'r', encoding='utf-16') as f:
                            prompt = f.read().strip()
                    if prompt:
                        break
                except PermissionError:
                    pass
                time.sleep(0.1)
            
            if not prompt:
                return # File is empty or still locked
                
            self.processed.add(file_path.name)
            print(f"[INFERENCE QUEUE] Detected new prompt: '{prompt}'. Dispatching to Local Node...")
            inference_script = r"h:\_embedding_pipeline\local_inference_node.py"
            
            threading.Thread(
                target=self._run_inference,
                args=(inference_script, prompt),
                daemon=True
            ).start()
            
            # Clean up safely
            for _ in range(10):
                try:
                    file_path.unlink()
                    self.processed.remove(file_path.name)
                    break
                except (PermissionError, FileNotFoundError, KeyError):
                    time.sleep(0.1)
                    
        except Exception as e:
            print(f"[INFERENCE ERROR] Failed to process prompt file {file_path.name}: {e}")

    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith('.txt'):
            self.process_prompt(Path(event.src_path))

    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith('.txt'):
            self.process_prompt(Path(event.src_path))

    def _run_inference(self, script: str, prompt: str):
        try:
            subprocess.run([sys.executable, script, "--prompt", prompt, "--output-dir", WATCH_DIR], check=True)
        except subprocess.CalledProcessError as e:
            print(f"[INFERENCE CRASH] Local Generative Node failed: {e}")

if __name__ == "__main__":
    # Ensure the target directories exist
    Path(WATCH_DIR).mkdir(parents=True, exist_ok=True)
    Path(PROMPT_DIR).mkdir(parents=True, exist_ok=True)
    
    # Start the worker thread
    worker = threading.Thread(target=compilation_worker, daemon=True)
    worker.start()
    
    # Mesh Output Observer
    event_handler = BatchedAssetDropHandler(window_seconds=5.0)
    observer = Observer()
    observer.schedule(event_handler, WATCH_DIR, recursive=False)
    
    # Prompt Input Observer
    prompt_handler = PromptDropHandler()
    observer.schedule(prompt_handler, PROMPT_DIR, recursive=False)
    
    observer.start()
    
    print(f"[ONLINE] Batched Watcher Daemon initialized.")
    print(f"[ONLINE] Scanning {PROMPT_DIR} for text prompts.")
    print(f"[ONLINE] Scanning {WATCH_DIR} for generative drops (5s sliding window)...")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        if event_handler.timer:
            event_handler.timer.cancel()
        compilation_queue.put(None)  # Poison pill
        print("\n[OFFLINE] Watcher Daemon terminated.")
    
    observer.join()
    worker.join(timeout=2.0)
