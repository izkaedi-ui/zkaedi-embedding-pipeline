import os
import shutil
import zipfile

def flatten_meshy_zip(zip_path, output_dir, target_filename="Meshy_AI_model.glb"):
    """
    Crawls directly inside a ZIP file, finds all files matching target_filename,
    and extracts them to a single flat directory by prefixing their parent UUID folder name 
    so they don't overwrite each other.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created output directory: {output_dir}")
        
    print(f"Scanning ZIP {zip_path} for '{target_filename}' files...")
    
    count = 0
    try:
        with zipfile.ZipFile(zip_path, 'r') as z:
            for file_info in z.infolist():
                # file_info.filename looks like "4a48bc8d-.../Meshy_AI_model.glb"
                if file_info.filename.endswith(target_filename):
                    path_parts = file_info.filename.split('/')
                    if len(path_parts) >= 2:
                        uuid_folder = path_parts[-2]
                    else:
                        uuid_folder = "root"
                    
                    # Construct the new non-clashing filename
                    new_filename = f"{uuid_folder}_{target_filename}"
                    dst_path = os.path.join(output_dir, new_filename)
                    
                    # Extract directly from the zip to the destination
                    with z.open(file_info) as source, open(dst_path, "wb") as target:
                        shutil.copyfileobj(source, target)
                        
                    print(f"[+] Extracted & Renamed: {new_filename}")
                    count += 1
                    
        print(f"\n[SYSTEM] Successfully flattened and extracted {count} GLB files into {output_dir}")
    except FileNotFoundError:
        print(f"[-] ERROR: Could not find ZIP file at {zip_path}")
    except Exception as e:
        print(f"[-] ERROR: {e}")

if __name__ == "__main__":
    # Point directly to the ZIP file
    source_zip = r"H:\_studio_tripo3d\Meshy_AI_assets_20260609_041952.zip"
    output_folder = r"H:\_studio_tripo3d\Meshy_Flattened_GLBs"
    
    flatten_meshy_zip(source_zip, output_folder)
