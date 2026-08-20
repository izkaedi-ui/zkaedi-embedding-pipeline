import os
import sys
import time
import asyncio
import aiohttp
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Load environment configuration
load_dotenv(Path(__file__).parent / ".env")

API_KEY = os.getenv("MESHY_API_KEY")
WATCH_DIR = Path(os.getenv("WATCH_DIR", "C:/temp_ai_gen"))

# If error healing is available, load it. Otherwise mock it.
try:
    from error_healing_framework import quantum_error_healing, ErrorHealingEngine, CircuitBreaker
    HEALING_ENABLED = True
except ImportError:
    HEALING_ENABLED = False
    def quantum_error_healing(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

@quantum_error_healing()
async def create_task(session: aiohttp.ClientSession, prompt: str, art_style: str = "realistic") -> str:
    print(f"[MESHY CLOUD] Requesting Generation. Prompt: '{prompt}'")
    payload = {
        "mode": "preview",
        "prompt": prompt,
        "art_style": art_style,
        "should_remesh": True
    }
    
    async with session.post("https://api.meshy.ai/v2/text-to-3d", headers=HEADERS, json=payload) as response:
        if response.status == 429:
            raise ConnectionError(f"Rate limited creating task for '{prompt}'")
        if response.status not in [200, 202]:
            error_text = await response.text()
            raise ValueError(f"Failed to create task for '{prompt}': {error_text}")
        
        data = await response.json()
        return data.get("result")

@quantum_error_healing()
async def poll_task(session: aiohttp.ClientSession, task_id: str) -> dict:
    print(f"[MESHY CLOUD] Polling Task ID: {task_id}...")
    while True:
        async with session.get(f"https://api.meshy.ai/v2/text-to-3d/{task_id}", headers=HEADERS) as response:
            if response.status == 429:
                raise ConnectionError(f"Rate limited polling task '{task_id}'")
            if response.status != 200:
                error_text = await response.text()
                raise ValueError(f"Failed to poll task '{task_id}': {error_text}")
                
            data = await response.json()
            status = data.get("status")
            
            if status == "SUCCEEDED":
                print(f"[SUCCESS] Generation Complete for {task_id}.")
                return data
            elif status == "FAILED":
                raise ValueError(f"Task {task_id} failed on the cloud node.")
            elif status in ["PENDING", "IN_PROGRESS"]:
                progress = data.get('progress', 0)
                print(f"[MESHY CLOUD] Status: {status}. Progress: {progress}%. Sleeping...")
                await asyncio.sleep(5)
            else:
                print(f"[MESHY CLOUD] Unknown status: {status}. Sleeping...")
                await asyncio.sleep(5)

@quantum_error_healing()
async def refine_task(session: aiohttp.ClientSession, preview_task_id: str) -> str:
    print(f"[MESHY CLOUD] Requesting High-Res Refinement for Task ID: {preview_task_id}")
    payload = {
        "mode": "refine",
        "preview_task_id": preview_task_id,
        "texture_richness": "high"
    }
    async with session.post("https://api.meshy.ai/v2/text-to-3d", headers=HEADERS, json=payload) as response:
        if response.status == 429:
            raise ConnectionError(f"Rate limited refining task '{preview_task_id}'")
        if response.status not in [200, 202]:
            error_text = await response.text()
            raise ValueError(f"Failed to refine task '{preview_task_id}': {error_text}")
        
        data = await response.json()
        return data.get("result")

@quantum_error_healing()
async def download_payload(session: aiohttp.ClientSession, model_urls: dict, safe_name: str):
    """Downloads the FBX or GLB payload to the watch directory."""
    WATCH_DIR.mkdir(parents=True, exist_ok=True)
    
    target_url = model_urls.get("fbx") or model_urls.get("glb")
    if not target_url:
        raise ValueError(f"No valid model URL found for {safe_name}.")
        
    ext = "fbx" if "fbx" in model_urls else "glb"
    if ".zip" in target_url.lower():
        ext = "zip"
        
    output_path = WATCH_DIR / f"{safe_name}.{ext}"
    
    print(f"[MESHY CLOUD] Downloading payload for '{safe_name}'...")
    async with session.get(target_url) as response:
        if response.status == 429:
            raise ConnectionError(f"Rate limited downloading payload for '{safe_name}'")
        if response.status != 200:
            error_text = await response.text()
            raise ValueError(f"Failed to download payload '{safe_name}': {error_text}")
            
        with open(output_path, "wb") as f:
            while True:
                chunk = await response.content.read(8192)
                if not chunk:
                    break
                f.write(chunk)
                
    print(f"[NODE_ACTIVE] Payload dropped at {output_path}. Watcher Daemon will intercept.")

async def process_prompt(session: aiohttp.ClientSession, prompt: str, fast: bool):
    """End-to-end processing pipeline for a single prompt."""
    safe_name = prompt.replace(" ", "_").replace("'", "").replace('"', '')[:30]
    
    try:
        preview_id = await create_task(session, prompt)
        preview_data = await poll_task(session, preview_id)
        
        if fast:
            await download_payload(session, preview_data.get("model_urls", {}), safe_name)
        else:
            refine_id = await refine_task(session, preview_id)
            refine_data = await poll_task(session, refine_id)
            await download_payload(session, refine_data.get("model_urls", {}), safe_name)
    except Exception as e:
        print(f"[CRITICAL_FAIL] Unrecoverable error processing prompt '{prompt}': {str(e)}")

async def main():
    parser = argparse.ArgumentParser(description="Autonomous Meshy API Controller (Supercharged)")
    parser.add_argument("prompts", type=str, nargs="+", help="One or multiple generative prompts.")
    parser.add_argument("--fast", action="store_true", help="Skip refinement and just download the preview.")
    args = parser.parse_args()
    
    if not API_KEY or API_KEY == "your_meshy_api_key_here":
        print("[CRITICAL_FAIL] MESHY_API_KEY is not configured in .env")
        sys.exit(1)

    print(f"[SUPERCHARGED] Launching {len(args.prompts)} parallel generative bombardments...")
    
    async with aiohttp.ClientSession() as session:
        tasks = [process_prompt(session, prompt, args.fast) for prompt in args.prompts]
        await asyncio.gather(*tasks)
        
    print("[SUPERCHARGED] Bombardment sequence complete.")

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
