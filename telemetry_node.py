import json
import os
import asyncio
import aiohttp
from pathlib import Path

def load_env():
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                if line.strip() and not line.startswith('#') and '=' in line:
                    key, value = line.strip().split('=', 1)
                    os.environ[key.strip()] = value.strip()

load_env()

WEBHOOK_URL = os.getenv("PIPELINE_ALERT_WEBHOOK", "https://discord.com/api/webhooks/placeholder_id")

try:
    from error_healing_framework import quantum_error_healing
except ImportError:
    # Fallback if healing framework is missing in Unreal's environment
    def quantum_error_healing(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

@quantum_error_healing()
async def dispatch_telemetry_alert_async(asset_name: str, package_path: str, failure_reason: str):
    """
    Dispatches a structured JSON payload to the operations channel.
    Uses async aiohttp with quantum error healing protection.
    """
    payload = {
        "embeds": [{
            "title": "❌ CRITICAL: Ingestion Pipeline Validation Failure",
            "color": 16711712,  # Vivid crimson
            "fields": [
                {"name": "Asset Target", "value": f"`{asset_name}`", "inline": True},
                {"name": "Package Path", "value": f"`{package_path}`", "inline": True},
                {"name": "Failure Vector", "value": f"**{failure_reason}**", "inline": False}
            ],
            "footer": {"text": "Engine Context: Headless Compiler Daemon v1.2 (Supercharged)"}
        }]
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(
            WEBHOOK_URL,
            json=payload,
            headers={'User-Agent': 'UE-Headless-Ingestion-Daemon'},
            timeout=aiohttp.ClientTimeout(total=5)
        ) as response:
            if response.status not in [200, 204]:
                if response.status == 429:
                    raise ConnectionError("Rate limited by Discord (429). Triggering healing backoff.")
                print(f"[TELEMETRY_WARN] Remote rejected alert payload with status: {response.status}")

def dispatch_telemetry_alert(asset_name: str, package_path: str, failure_reason: str):
    """Synchronous wrapper for legacy compatibility in ingest_zkaedi.py"""
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(dispatch_telemetry_alert_async(asset_name, package_path, failure_reason))
    except RuntimeError:
        asyncio.run(dispatch_telemetry_alert_async(asset_name, package_path, failure_reason))

@quantum_error_healing()
async def dispatch_telemetry_success_with_image_async(asset_name: str, package_path: str, image_path: str):
    """
    Dispatches a success payload with an attached viewport render using async aiohttp.
    """
    payload = {
        "embeds": [{
            "title": "✅ SUCCESS: Asset Ingested & Hardened",
            "color": 65280,  # Green
            "fields": [
                {"name": "Asset Target", "value": f"`{asset_name}`", "inline": True},
                {"name": "Package Path", "value": f"`{package_path}`", "inline": True}
            ],
            "footer": {"text": "Engine Context: Headless Compiler Daemon v1.2 (Supercharged)"},
            "image": {"url": "attachment://render.png"}
        }]
    }

    data = aiohttp.FormData()
    data.add_field('payload_json', json.dumps(payload), content_type='application/json')

    if os.path.exists(image_path):
        import mimetypes
        mime_type = mimetypes.guess_type(image_path)[0] or 'application/octet-stream'
        with open(image_path, 'rb') as f:
            file_data = f.read()
        data.add_field('file', file_data, filename='render.png', content_type=mime_type)

    async with aiohttp.ClientSession() as session:
        async with session.post(
            WEBHOOK_URL,
            data=data,
            headers={'User-Agent': 'UE-Headless-Ingestion-Daemon'},
            timeout=aiohttp.ClientTimeout(total=10)
        ) as response:
            if response.status not in [200, 204]:
                if response.status == 429:
                    raise ConnectionError("Rate limited by Discord (429). Triggering healing backoff.")
                print(f"[TELEMETRY_WARN] Remote rejected success payload with status: {response.status}")

def dispatch_telemetry_success_with_image(asset_name: str, package_path: str, image_path: str):
    """Synchronous wrapper for legacy compatibility in ingest_zkaedi.py"""
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(dispatch_telemetry_success_with_image_async(asset_name, package_path, image_path))
    except RuntimeError:
        asyncio.run(dispatch_telemetry_success_with_image_async(asset_name, package_path, image_path))
