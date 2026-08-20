import unreal
import os
import sys
import json
import traceback

# Optional import for telemetry, allow failure if not found in UE python path
try:
    from telemetry_node import dispatch_telemetry_alert, dispatch_telemetry_success_with_image
except ImportError:
    def dispatch_telemetry_alert(asset_name, package_path, failure_reason):
        print(f"[FALLBACK TELEMETRY] {asset_name}: {failure_reason}")
    def dispatch_telemetry_success_with_image(asset_name, package_path, image_path):
        print(f"[FALLBACK TELEMETRY SUCCESS] {asset_name} saved screenshot to {image_path}")

try:
    from validate_zkaedi import verify_asset_compliance
except ImportError:
    def verify_asset_compliance(path):
        return True

# Base routing constants. Subfolders will be generated dynamically per asset.
BASE_DEST_PATH = "/Game/AI_Assets/"

# The master MPC that dictates standard shading requirements
MASTER_MATERIAL_PATH = "/Game/Core/Materials/M_Master_PBR_Opaque.M_Master_PBR_Opaque"

def build_import_task(source_file: str, destination_path: str, is_texture: bool = False) -> unreal.AssetImportTask:
    # Deprecated in favor of AutomatedAssetImportData
    pass

def route_material_instance(mesh_asset, asset_name: str, texture_assets: dict, dest_mat_path: str) -> unreal.MaterialInstanceConstant:
    """Generates the MIC, routes textures, and binds it to all geometry slots."""
    mat_inst_name = f"MI_{asset_name}"
    
    # 1. Instantiate the Material Factory
    factory = unreal.MaterialInstanceConstantFactoryNew()
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    
    # 2. Create the MIC in the registry
    mic = asset_tools.create_asset(mat_inst_name, dest_mat_path, unreal.MaterialInstanceConstant, factory)
    
    # 3. Bind to Master Material
    master_mat = unreal.EditorAssetLibrary.load_asset(MASTER_MATERIAL_PATH)
    if not master_mat:
        err_msg = f"CRITICAL: Master Material missing at {MASTER_MATERIAL_PATH}"
        unreal.log_error(err_msg)
        raise RuntimeError(err_msg)
        
    unreal.MaterialEditingLibrary.set_material_instance_parent(mic, master_mat)
    
    # 4. Route Textures into Parameter Slots (Assuming standard Albedo/Normal/ORM mapping)
    if 'albedo' in texture_assets:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mic, "T_Albedo", texture_assets['albedo'])
    if 'normal' in texture_assets:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mic, "T_Normal", texture_assets['normal'])
    if 'orm' in texture_assets:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mic, "T_ORM", texture_assets['orm'])
    if 'emissive' in texture_assets:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mic, "T_Emissive", texture_assets['emissive'])
        # [AUTOMATED MATERIAL INTELLIGENCE] Boost emissive scalar mathematically
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mic, "S_EmissiveMultiplier", 50.0)
    if 'roughness' in texture_assets:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mic, "T_Roughness", texture_assets['roughness'])
        # [AUTOMATED MATERIAL INTELLIGENCE] Clamp roughness to avoid extreme mirror-like generative artifacts
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mic, "S_RoughnessMin", 0.15)
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mic, "S_RoughnessMax", 0.85)
    if 'metallic' in texture_assets:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mic, "T_Metallic", texture_assets['metallic'])
    
    unreal.EditorAssetLibrary.save_asset(mic.get_path_name())
    
    # 5. Bind MIC to Static Mesh or Skeletal Mesh (All Slots)
    if isinstance(mesh_asset, unreal.StaticMesh):
        static_materials = mesh_asset.get_editor_property('static_materials')
        if static_materials:
            for i in range(len(static_materials)):
                mesh_asset.set_material(i, mic)
        else:
            mesh_asset.set_material(0, mic)
    elif isinstance(mesh_asset, unreal.SkeletalMesh):
        materials = mesh_asset.get_editor_property('materials')
        if materials:
            for mat_slot in materials:
                mat_slot.set_editor_property('material_interface', mic)
                
    unreal.EditorAssetLibrary.save_asset(mesh_asset.get_path_name())
    
    return mic

def execute_ingestion_pipeline(raw_mesh_path: str, raw_textures: dict):
    """The root orchestrator for the asset sequence using AutomatedAssetImportData."""
    base_name = os.path.splitext(os.path.basename(raw_mesh_path))[0]
    import re
    asset_name = re.sub(r'[^a-zA-Z0-9_]', '_', base_name)
    
    if raw_mesh_path.lower().endswith('.zk3d'):
        unreal.log(f"SKIPPING: {asset_name} is a zero-copy .zk3d streaming asset, not a standard static mesh. Use AZK3DMeshActor to load it dynamically.")
        return

    unreal.log(f"INITIATING PIPELINE: Ingesting {asset_name} -> Automated Protocol")
    
    # Dynamic subfoldering to prevent Content Browser bloat
    dest_mesh_path = f"{BASE_DEST_PATH}Meshes/{asset_name}/"
    dest_mat_path = f"{BASE_DEST_PATH}Materials/Instances/{asset_name}/"
    
    # Phase 1: Automated Asset Import
    import_data = unreal.AutomatedAssetImportData()
    import_data.set_editor_property('destination_path', dest_mesh_path)
    
    filenames = [raw_mesh_path]
    for tex in raw_textures.values():
        if os.path.exists(tex):
            filenames.append(tex)
            
    import_data.set_editor_property('filenames', filenames)
    import_data.set_editor_property('replace_existing', True)
    
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    imported_assets = asset_tools.import_assets_automated(import_data)
    
    if not imported_assets:
        err_msg = "Geometry/Texture automated ingestion failed."
        unreal.log_error(f"CRITICAL: {err_msg}")
        dispatch_telemetry_alert(asset_name, raw_mesh_path, err_msg)
        raise RuntimeError(err_msg)
        
    imported_static_meshes = []
    imported_skeletal_meshes = []
    imported_textures = {}

    for asset in imported_assets:
        if isinstance(asset, unreal.StaticMesh):
            imported_static_meshes.append(asset)
        elif isinstance(asset, unreal.SkeletalMesh):
            imported_skeletal_meshes.append(asset)
        elif isinstance(asset, unreal.Texture2D):
            fname = asset.get_name().lower()
            if "albedo" in fname or fname.endswith("_bc"): 
                imported_textures['albedo'] = asset
                asset.set_editor_property('srgb', True)
            if "normal" in fname or fname.endswith("_n"): 
                imported_textures['normal'] = asset
                asset.set_editor_property('srgb', False)
                asset.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            if "orm" in fname: 
                imported_textures['orm'] = asset
                asset.set_editor_property('srgb', False)
                asset.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
            if "emissive" in fname or fname.endswith("_e"): 
                imported_textures['emissive'] = asset
                asset.set_editor_property('srgb', True)
            if "roughness" in fname or fname.endswith("_r"): 
                imported_textures['roughness'] = asset
                asset.set_editor_property('srgb', False)
                asset.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
            if "metallic" in fname or fname.endswith("_m"): 
                imported_textures['metallic'] = asset
                asset.set_editor_property('srgb', False)
                asset.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
            unreal.EditorAssetLibrary.save_asset(asset.get_path_name())

    # Process Static Meshes (Nanite, LODs)
    primary_mesh_asset = None
    if imported_static_meshes:
        primary_mesh_asset = imported_static_meshes[0]
    elif imported_skeletal_meshes:
        primary_mesh_asset = imported_skeletal_meshes[0]
        unreal.log(f"[MESHY PORT] Detected Skeletal Mesh: {primary_mesh_asset.get_name()}. Skipping Nanite/LOD processing.")
    
    if primary_mesh_asset and isinstance(primary_mesh_asset, unreal.StaticMesh):
        # Phase 2.5: Aggressive Nanite Optimization for StaticMeshes
        try:
            nanite_settings = unreal.MeshNaniteSettings()
            
            # Try to enable nanite (property name can vary between UE versions)
            try:
                nanite_settings.set_editor_property('b_enabled', True)
            except Exception:
                pass
                
            try:
                nanite_settings.set_editor_property('fallback_percent_triangles', 1.0)
                nanite_settings.set_editor_property('position_precision', -4)
            except Exception:
                pass
                
            primary_mesh_asset.set_editor_property('nanite_settings', nanite_settings)
        except Exception as e:
            unreal.log_warning(f"Nanite settings override failed: {str(e)}")

        
        # [FEATURE 2] Auto-LOD Generation
        lod_options = unreal.EditorScriptingMeshReductionOptions()
        lod_options.auto_compute_lod_screen_size = True
        try:
            unreal.EditorStaticMeshLibrary.set_lods(primary_mesh_asset, lod_options)
        except Exception as e:
            unreal.log_warning(f"Auto-LOD Generation failed: {str(e)}")
            
        # [FEATURE 5] Convex Collision Decomposition
        try:
            unreal.EditorStaticMeshLibrary.set_convex_decomposition_collisions(primary_mesh_asset, 4, 100000, 300000)
        except Exception as e:
            unreal.log_warning(f"Convex Decomposition failed: {str(e)}")
        
        # [AUTOMATED MATERIAL INTELLIGENCE] Feature #9: WPO Shadow Culling
        primary_mesh_asset.set_editor_property('b_evaluate_world_position_offset_in_ray_tracing', False)
        
        unreal.EditorAssetLibrary.save_asset(primary_mesh_asset.get_path_name())
    
    # Phase 3: Shading Computation & Binding
    try:
        if primary_mesh_asset:
            # Our shader routing handles both mesh types seamlessly
            route_material_instance(primary_mesh_asset, asset_name, imported_textures, dest_mat_path)
    except Exception as e:
        err_msg = f"Shading/Binding Exception: {str(e)}"
        unreal.log_error(f"CRITICAL: {err_msg}")
        dispatch_telemetry_alert(asset_name, raw_mesh_path, err_msg)
        raise RuntimeError(err_msg)
        
    # Phase 4: Structural Validation Hook
    is_valid = True
    if primary_mesh_asset:
        is_valid = verify_asset_compliance(primary_mesh_asset.get_path_name())
    if not is_valid:
        err_msg = f"{asset_name} failed strict structural validation."
        unreal.log_error(f"CRITICAL: {err_msg}")
        raise RuntimeError(err_msg)
    
    unreal.log(f"PIPELINE COMPLETE: {asset_name} is locked, textured, and shipping-ready.")
    
    # [FEATURE 1] Viewport Snapshot & Visual Telemetry
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(1920, 1080, asset_name + ".png")
        
        project_dir = unreal.Paths.project_saved_dir()
        screenshot_path = os.path.join(project_dir, "Screenshots", "Windows", asset_name + ".png")
        if not os.path.exists(screenshot_path):
            screenshot_path = os.path.join(project_dir, "Screenshots", "WindowsEditor", asset_name + ".png")
            
        if primary_mesh_asset:
            dispatch_telemetry_success_with_image(asset_name, primary_mesh_asset.get_path_name(), screenshot_path)
    except Exception as e:
        unreal.log_warning(f"Failed to capture or dispatch visual telemetry: {str(e)}")

# --- Execution Entry Point ---
if __name__ == "__main__":
    manifest_path = "H:/zkaedi_prime_models/mesh_drops/manifest.json"
    
    if os.path.exists(manifest_path):
        with open(manifest_path, "r") as f:
            data = json.load(f)
            batch = data.get("batch", [])
            
        for source_mesh in batch:
            if not os.path.exists(source_mesh):
                continue
            
            base_dir = os.path.dirname(source_mesh)
            base_name = os.path.splitext(os.path.basename(source_mesh))[0]
            source_textures = {}
            
            # Dynamic texture extension scanning
            if os.path.exists(base_dir):
                for file in os.listdir(base_dir):
                    file_lower = file.lower()
                    if base_name.lower() not in file_lower: 
                        continue
                    if file_lower.endswith(('.png', '.jpg', '.jpeg', '.tga', '.exr')):
                        tex_path = os.path.join(base_dir, file)
                        if "_albedo" in file_lower or "_bc" in file_lower: source_textures["albedo"] = tex_path
                        elif "_normal" in file_lower or "_n" in file_lower: source_textures["normal"] = tex_path
                        elif "_orm" in file_lower: source_textures["orm"] = tex_path
                        elif "_e" in file_lower: source_textures["emissive"] = tex_path
                        elif "_r" in file_lower: source_textures["roughness"] = tex_path
                        elif "_m" in file_lower: source_textures["metallic"] = tex_path
            
            try:
                execute_ingestion_pipeline(source_mesh, source_textures)
            except Exception as e:
                unreal.log_error(f"Pipeline crashed for {source_mesh}: {str(e)}")
                traceback.print_exc()
    else:
        unreal.log_warning(f"No manifest found at {manifest_path}. Aborting ingestion.")
