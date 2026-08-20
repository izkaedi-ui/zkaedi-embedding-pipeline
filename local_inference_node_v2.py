import os
import sys
import torch
import rembg
from PIL import Image
from diffusers import AutoPipelineForText2Image
import time
import trimesh

# Add TripoSR to path
sys.path.append(os.path.join(os.path.dirname(__file__), "TripoSR"))
from tsr.system import TSR

def generate_3d_model(prompt: str, output_dir: str):
    print(f"[{time.strftime('%H:%M:%S')}] Zkaedi Prime: Initializing SOTA SDXL + TripoSR Pipeline...")
    os.makedirs(output_dir, exist_ok=True)
    
    # Enable TF32 for speed
    torch.backends.cuda.matmul.allow_tf32 = True

    print(f"[{time.strftime('%H:%M:%S')}] Phase 1: Text-to-Image Generation (SDXL)")
    pipeline = AutoPipelineForText2Image.from_pretrained(
        "stabilityai/stable-diffusion-xl-base-1.0",
        torch_dtype=torch.float16,
        variant="fp16",
        use_safetensors=True
    )
    # Enable VRAM Optimizations
    pipeline.enable_model_cpu_offload()
    pipeline.enable_vae_slicing()
    try:
        pipeline.enable_xformers_memory_efficient_attention()
    except Exception as e:
        print("Xformers not available, proceeding without it.")
    
    image = pipeline(prompt, num_inference_steps=30).images[0]
    
    # Free VRAM immediately
    del pipeline
    torch.cuda.empty_cache()

    print(f"[{time.strftime('%H:%M:%S')}] Phase 2: Background Removal")
    # rembg requires a byte or numpy array, or PIL image, but for best results we use it directly
    image_nobg = rembg.remove(image)
    
    # Resize to 85% with white background to give TripoSR standard framing
    image_nobg.thumbnail((512, 512))
    new_image = Image.new("RGBA", (512, 512), (255, 255, 255, 255))
    new_image.paste(image_nobg, (int((512 - image_nobg.size[0]) / 2), int((512 - image_nobg.size[1]) / 2)), image_nobg)
    new_image = new_image.convert("RGB")
    
    print(f"[{time.strftime('%H:%M:%S')}] Phase 3: Fast Feed-Forward 3D Extrusion (TripoSR)")
    model = TSR.from_pretrained(
        "stabilityai/TripoSR",
        config_name="config.yaml",
        weight_name="model.ckpt",
    )
    model.renderer.set_chunk_size(8192)
    model.to("cuda")
    
    with torch.no_grad():
        scene_codes = model([new_image], device="cuda")
        mesh = model.extract_mesh(scene_codes, True, resolution=256)[0]
    
    # TripoSR coordinates adjustments
    mesh.apply_transform([
        [1, 0, 0, 0],
        [0, -1, 0, 0],
        [0, 0, -1, 0],
        [0, 0, 0, 1]
    ])
    
    import zk3d_writer
    out_file = os.path.join(output_dir, f"SOTA_{prompt.replace(' ', '_')}_{int(time.time())}.zk3d")
    
    metadata = {
        "prompt": prompt,
        "generator": "Zkaedi Prime SDXL + TripoSR Node",
        "timestamp": time.time()
    }
    
    vertex_colors = mesh.visual.vertex_colors[:, :4] if hasattr(mesh.visual, 'vertex_colors') and mesh.visual.vertex_colors is not None else None
    
    zk3d_writer.export_zk3d(out_file, mesh.vertices, mesh.faces, vertex_colors, metadata)

if __name__ == "__main__":
    prompt = "a highly detailed futuristic house, architectural render, white background"
    out_dir = "H:/zkaedi_prime_models/mesh_drops/"
    generate_3d_model(prompt, out_dir)
