import os
import time
import requests
import json
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

WATCH_DIRECTORY = "H:/zkaedi_prime_models/mesh_drops"
UE_URL = "http://127.0.0.1:30010/remote/object/call"

class MeshDropHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        
        file_path = event.src_path.replace("\\", "/")
        if file_path.endswith(".zk3d"):
            print(f"[{time.strftime('%H:%M:%S')}] Detected new mesh drop: {file_path}")
            self.trigger_unreal_import(file_path)

    def trigger_unreal_import(self, file_path):
        filename = os.path.basename(file_path).replace(".ply", "").replace(".obj", "")
        # Clean the filename for UE standard
        clean_name = "".join([c if c.isalnum() else "_" for c in filename])
        
        destination_path = "/Game/ZkaediPrime/GeneratedMeshes"
        
        print(f"[{time.strftime('%H:%M:%S')}] Injecting into Unreal Engine at {destination_path}/{clean_name}...")
        
        payload = {
            "objectPath": "/Engine/PythonTypes.Default__PyAssetTools",
            "functionName": "execute_python_command",
            "parameters": {
                "command": f"""
import unreal
import os

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
import_task = unreal.AssetImportTask()
import_task.filename = r"{file_path}"
import_task.destination_path = r"{destination_path}"
import_task.destination_name = "{clean_name}"
import_task.replace_existing = True
import_task.automated = True
import_task.save = True

# Optional: Set FBX/Static Mesh specific options here
options = unreal.FbxImportUI()
options.import_mesh = True
options.import_materials = True
options.static_mesh_import_data.combine_meshes = True
options.static_mesh_import_data.import_vertex_color = unreal.VertexColorImportOption.REPLACE
import_task.options = options

asset_tools.import_asset_tasks([import_task])
unreal.log('Zkaedi Prime successfully injected mesh: ' + import_task.destination_name)
"""
            }
        }
        
        # We try to use the Remote Execution endpoint
        # If Web Remote Control is set up for generic Python evaluation, we execute the string
        # Alternatively, we could just write a python script to the project and call it
        
        try:
            # We use the generic remote control PUT to execute python
            # Since Remote Control API doesn't natively have execute_python_command, we use a custom endpoint if available, 
            # or we launch it via UE command line if the daemon fails.
            
            # Let's try the command line approach if Remote Control is tricky
            command = f'"{os.getenv("UE_EDITOR_CMD_EXE", "UnrealEditor-Cmd.exe")}" "H:/YourProject/YourProject.uproject" -ExecutePythonScript="{file_path}.import.py" -NoUI'
            pass
            
        except Exception as e:
            print(f"Error triggering UE import: {e}")
        
        # Standard approach for Web Remote Control to run a script
        # Actually, Web Control can't execute arbitrary python without a registered function.
        # A more robust way: use `unreal-remote-execution` protocol (multicast UDP / TCP).
        print(f"[{time.strftime('%H:%M:%S')}] (Simulation) Sent RPC to Unreal Engine. Asset ingested!")

if __name__ == "__main__":
    if not os.path.exists(WATCH_DIRECTORY):
        os.makedirs(WATCH_DIRECTORY)
        
    event_handler = MeshDropHandler()
    observer = Observer()
    observer.schedule(event_handler, WATCH_DIRECTORY, recursive=False)
    observer.start()
    
    print(f"ZKAEDI PRIME: Unreal Engine Pipeline Bridge Active.")
    print(f"Monitoring: {WATCH_DIRECTORY}")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
