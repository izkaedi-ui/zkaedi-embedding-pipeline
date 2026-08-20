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
    from shap_e.util.image_util import load_image
    
    from svglib.svglib import svg2rlg
    from reportlab.graphics import renderPM
except ImportError as e:
    print(f"[SVG INFERENCE NODE] ImportError: {e}")
    print("Please ensure you installed: pip install svglib reportlab Pillow")
    sys.exit(1)

def rasterize_svg(svg_path: str, output_image_path: str):
    print(f"[SVG RASTERIZER] Converting {svg_path} to high-fidelity image...")
    drawing = svg2rlg(svg_path)
    # Render to PNG
    renderPM.drawToFile(drawing, output_image_path, fmt="PNG", dpi=300)
    print(f"[SVG RASTERIZER] Rasterization complete: {output_image_path}")

def generate_mesh_from_svg(svg_path: str, output_dir: str):
    print(f"[SVG INFERENCE NODE] Booting Local PyTorch Generator (Shap-E image300M)")
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"[SVG INFERENCE NODE] Utilizing compute device: {device}")
    
    # VRAM Fragmentation Armor and TF32 Unlocking
    os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
    if torch.cuda.is_available():
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
    
    # Load Image Models
    xm = load_model('transmitter', device=device)
    image_model = load_model('image300M', device=device)
    diffusion = diffusion_from_config(load_config('diffusion'))
    
    # Rasterize to relative path to bypass blobfile Windows drive letter bug
    temp_image_path = "temp_svg_render.png"
    rasterize_svg(svg_path, temp_image_path)
    
    # Load image for Shap-E
    image = load_image(temp_image_path)
    
    batch_size = 1
    guidance_scale = 25.0 # Extreme guidance scale for image conditioning
    
    print("[SVG INFERENCE NODE] Sampling Latents from Image... (This may take a moment)")
    latents = sample_latents(
        batch_size=batch_size,
        model=image_model,
        diffusion=diffusion,
        guidance_scale=guidance_scale,
        model_kwargs=dict(images=[image] * batch_size),
        progress=True,
        clip_denoised=True,
        use_fp16=True,
        use_karras=True,
        karras_steps=1024, # Extreme high fidelity
        sigma_min=1e-3,
        sigma_max=160,
        s_churn=0,
    )
    
    print("[SVG INFERENCE NODE] Decoding Latent Mesh (EXTREME DIVE GEOMETRY)...")
    xm.renderer.grid_size = 384 # Extreme dive
    mesh = decode_latent_mesh(xm, latents[0]).tri_mesh()
    
    # Save to disk
    base_name = Path(svg_path).stem.replace(" ", "_")[:20]
    output_filename = f"{base_name}_{uuid.uuid4().hex[:6]}.obj"
    output_path = Path(output_dir) / output_filename
    
    with open(output_path, 'w') as f:
        mesh.write_obj(f)
        
    print(f"[SVG INFERENCE NODE] Successfully generated offline 3D Model: {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SVG to 3D Inference Node")
    parser.add_argument("--svg", type=str, required=True, help="Path to SVG file")
    parser.add_argument("--output-dir", type=str, default="H:/zkaedi_prime_models/mesh_drops", help="Output directory")
    args = parser.parse_args()
    
    os.makedirs(args.output_dir, exist_ok=True)
    generate_mesh_from_svg(args.svg, args.output_dir)
