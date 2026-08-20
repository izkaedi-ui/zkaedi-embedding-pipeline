import zipfile
import os

zip_path = r"F:\C_Drive_Backup\Desktop_Browser_Copies\browser - Copy (10)\cf\svgeez\elite_gpt_training_batches.zip"
out_dir = r"h:\_embedding_pipeline\elite_gpt_training_batches"

os.makedirs(out_dir, exist_ok=True)

if os.path.exists(zip_path):
    print(f"Extracting {zip_path} -> {out_dir}...")
    with zipfile.ZipFile(zip_path, 'r') as z:
        z.extractall(out_dir)
        names = z.namelist()
        print(f"Extracted {len(names)} files successfully.")
        print("Sample files:")
        for name in names[:20]:
            print(" -", name)
else:
    print("Error: Zip file not found at", zip_path)
