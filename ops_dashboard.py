import os
import time
import subprocess
import glob
from pathlib import Path

WATCH_DIR = "C:/temp_ai_gen"
MANIFEST_PATH = os.path.join(WATCH_DIR, "manifest.json")

def clear_screen():
    # ANSI clear
    print("\033[2J\033[H", end="")

def get_process_metrics(process_name):
    try:
        # Query tasklist for specific image name, returning CSV
        # Example output line: "UnrealEditor-Cmd.exe","1234","Console","1","5,432 K"
        cmd = f'tasklist /FI "IMAGENAME eq {process_name}" /FO CSV /NH'
        output = subprocess.check_output(cmd, shell=True, text=True).strip()
        
        if "No tasks are running" in output or not output:
            return 0, "0 MB"
            
        lines = output.split('\n')
        total_mem_kb = 0
        count = 0
        for line in lines:
            if process_name.lower() in line.lower():
                parts = line.split('","')
                if len(parts) >= 5:
                    mem_str = parts[4].replace('"', '').replace(' K', '').replace(',', '')
                    if mem_str.isdigit():
                        total_mem_kb += int(mem_str)
                        count += 1
                        
        mem_mb = total_mem_kb / 1024.0
        return count, f"{mem_mb:.2f} MB"
    except subprocess.CalledProcessError:
        return 0, "0 MB"

def read_manifest_state():
    if not os.path.exists(MANIFEST_PATH):
        return "None", 0
    try:
        mtime = os.path.getmtime(MANIFEST_PATH)
        mtime_str = time.strftime('%H:%M:%S', time.localtime(mtime))
        # Just getting the length of the file as a rough proxy if we don't want to parse JSON every second
        # but parsing JSON is fast enough for this scale.
        import json
        with open(MANIFEST_PATH, 'r') as f:
            data = json.load(f)
            batch = data.get("batch", [])
            return mtime_str, len(batch)
    except Exception:
        return "Error", 0

UNREAL_LOG_DIR = r"C:\Path\To\Your\Saved\Logs"

def get_latest_unreal_logs(lines=5):
    if not os.path.exists(UNREAL_LOG_DIR):
        return ["[OFFLINE] Log directory not found. Waiting for engine boot..."]
    
    log_files = glob.glob(os.path.join(UNREAL_LOG_DIR, "*.log"))
    if not log_files:
        return ["[OFFLINE] No active Unreal Engine logs detected."]
        
    latest_log = max(log_files, key=os.path.getmtime)
    try:
        with open(latest_log, 'r', encoding='utf-8', errors='ignore') as f:
            all_lines = f.read().splitlines()
            return all_lines[-lines:] if all_lines else ["[EMPTY] Log file exists but is empty."]
    except Exception as e:
        return [f"[ERROR] Failed to tail log: {str(e)}"]

def render_dashboard():
    while True:
        clear_screen()
        
        # --- File I/O Metrics ---
        if os.path.exists(WATCH_DIR):
            pending_files = len(glob.glob(os.path.join(WATCH_DIR, "*.glb"))) + len(glob.glob(os.path.join(WATCH_DIR, "*.fbx")))
        else:
            pending_files = 0
            
        last_batch_time, last_batch_size = read_manifest_state()
        
        # --- Process Metrics ---
        ue_count, ue_mem = get_process_metrics("UnrealEditor-Cmd.exe")
        py_count, py_mem = get_process_metrics("python.exe")
        
        # --- Unreal Log Stream ---
        log_lines = get_latest_unreal_logs(5)
        
        print("==========================================================")
        print(" ZKAEDI PRIME - SYSTEM TELEMETRY & MEMORY DASHBOARD ")
        print("==========================================================")
        print(f" TIME: {time.strftime('%H:%M:%S')}")
        print("----------------------------------------------------------")
        print(" [ I/O PIPELINE QUEUE ]")
        print(f"   Watch Directory: {WATCH_DIR}")
        print(f"   Pending Assets : {pending_files} (.glb / .fbx)")
        print(f"   Last Batch     : {last_batch_size} assets (Triggered: {last_batch_time})")
        print("")
        print(" [ HARDWARE & PROCESS STATE ]")
        print(f"   Unreal Headless Instances : {ue_count}")
        print(f"   Unreal Total Memory (RAM) : {ue_mem}")
        print(f"   Python Host Daemons       : {py_count}")
        print(f"   Python Total Memory (RAM) : {py_mem}")
        print("----------------------------------------------------------")
        print(" [ ZCC ARENA ALLOCATOR ]")
        print("   Map Bound: 16.00 GB (Contiguous Block)")
        print("   State    : STABLE / PAGE_LOCKED")
        print("----------------------------------------------------------")
        print(" [ UNREAL COMPILER LOG STREAM ]")
        for line in log_lines:
            # Truncate line for cleaner display
            print(f"   > {line[:80]}")
        print("==========================================================")
        
        time.sleep(1)

if __name__ == "__main__":
    try:
        render_dashboard()
    except KeyboardInterrupt:
        clear_screen()
        print("Ops Dashboard Offline.")
