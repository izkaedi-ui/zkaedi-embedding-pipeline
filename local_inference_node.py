import argparse
import sys
import uuid
import os
from pathlib import Path
import torch

try:
    from shap_e.diffusion.sample import sample_latents
    from shap_e.diffusion.gaussian_diffusion import diffusion_from_config
    from shap_e.models.download import load_model, load_config
    from shap_e.util.notebooks import decode_latent_mesh
except ImportError as e:
    print(f"[INFERENCE NODE] ImportError: {e}")
    print("[INFERENCE NODE] shap-e library or one of its dependencies not found.")
    print("Please ensure you installed: pip install torch torchvision trimesh watchdog aiohttp && pip install git+https://github.com/openai/shap-e.git")
    sys.exit(1)

def generate_mesh(prompt: str, output_dir: str):
    print(f"[INFERENCE NODE] Booting Local PyTorch Generator (Shap-E) for Prompt: '{prompt}'")
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"[INFERENCE NODE] Utilizing compute device: {device}")
    
    # [ZKAEDI PRIME SAFETY] VRAM Fragmentation Armor and TF32 Unlocking
    os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
    if torch.cuda.is_available():
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
        print("[INFERENCE NODE] TF32 Tensor Cores ENABLED. VRAM Armor ACTIVE.")
    
    # Load Models
    xm = load_model('transmitter', device=device)
    model = load_model('text300M', device=device)
    diffusion = diffusion_from_config(load_config('diffusion'))
    
    batch_size = 1
    guidance_scale = 25.0
    
    print("[INFERENCE NODE] Sampling Latents... (This may take a moment)")
    latents = sample_latents(
        batch_size=batch_size,
        model=model,
        diffusion=diffusion,
        guidance_scale=guidance_scale,
        model_kwargs=dict(texts=[prompt] * batch_size),
        progress=True,
        clip_denoised=True,
        use_fp16=True,
        use_karras=True,
        karras_steps=1024,
        sigma_min=1e-3,
        sigma_max=160,
        s_churn=0,
    )
    
    print("[INFERENCE NODE] Decoding Latent Mesh (EXTREME DIVE GEOMETRY)...")
    # [ZKAEDI PRIME OVERRIDE] Pushing marching cubes resolution to the absolute brink (384^3)
    xm.renderer.grid_size = 384
    mesh = decode_latent_mesh(xm, latents[0]).tri_mesh()
    
    # Save to disk
    safe_name = prompt.replace(" ", "_").replace("/", "").replace("\\", "").lower()[:20]
    output_filename = f"{safe_name}_{uuid.uuid4().hex[:6]}.obj"
    output_path = Path(output_dir) / output_filename
    
    with open(output_path, 'w') as f:
        mesh.write_obj(f)
        
    print(f"[INFERENCE NODE] Successfully generated offline 3D Model: {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Local 3D Inference Node")
    parser.add_argument("--prompt", type=str, required=True, help="Text prompt to generate")
    parser.add_argument("--output-dir", type=str, default="H:/zkaedi_prime_models/mesh_drops", help="Output directory")
    args = parser.parse_args()
    
    os.makedirs(args.output_dir, exist_ok=True)
    generate_mesh(args.prompt, args.output_dir)
