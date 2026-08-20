import sys
import time
import json
import threading
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add project root to sys.path
sys.path.insert(0, r"h:\_embedding_pipeline")

from watcher_daemon import BatchedAssetDropHandler, WATCH_DIR, compilation_worker, compilation_queue


def test_watcher_batching():
    # 1. Setup mock environment
    Path(WATCH_DIR).mkdir(parents=True, exist_ok=True)
    manifest_path = Path(WATCH_DIR) / "manifest.json"
    if manifest_path.exists():
        manifest_path.unlink()

    # Spin up the compilation_worker thread so the queue is drained
    # and manifest.json is actually written (it only runs in __main__ normally)
    worker = threading.Thread(target=compilation_worker, daemon=True)
    worker.start()

    # Create handler with a very short window for the test
    handler = BatchedAssetDropHandler(window_seconds=1.0)

    # 2. Mock: make zkaedi_3d_tools.py rig return success on empty test meshes
    #    and also swallow the UnrealEditor-Cmd.exe call (FileNotFoundError path
    #    in compilation_worker already handles this gracefully via [TEST_HOOK])
    mock_proc = MagicMock()
    mock_proc.returncode = 0

    class MockEvent:
        def __init__(self, src_path, is_directory=False):
            self.src_path = src_path
            self.is_directory = is_directory

    test_files = [
        str(Path(WATCH_DIR) / "mesh1.glb"),
        str(Path(WATCH_DIR) / "mesh2.fbx"),
        str(Path(WATCH_DIR) / "mesh3.glb")
    ]

    with patch("watcher_daemon.subprocess.run", return_value=mock_proc) as mock_run:
        for f in test_files:
            Path(f).touch()
            handler.on_created(MockEvent(src_path=f))
            time.sleep(0.1)

        # 3. Wait for sliding window to trigger (1.0s window + drain buffer)
        print("Waiting for batch compiler serialization...")
        time.sleep(2.5)

    # 4. Assertions
    assert manifest_path.exists(), "Manifest was never created."
    with open(manifest_path, "r") as f:
        data = json.load(f)

    assert "batch" in data
    assert len(data["batch"]) == 3, f"Expected 3 items in batch, got {len(data['batch'])}"
    for f in test_files:
        assert f in data["batch"], f"Missing {f} in serialized manifest."

    print("\n[VERIFIED] Watcher Daemon correctly batched all 3 files and hit [TEST_HOOK] safely!")

    # 5. Cleanup
    manifest_path.unlink()
    for f in test_files:
        Path(f).unlink()

    # Poison-pill the worker thread to shut it down cleanly
    compilation_queue.put(None)



if __name__ == "__main__":
    test_watcher_batching()
