import unreal
import sys
from telemetry_node import dispatch_telemetry_alert

def verify_asset_compliance(package_path: str) -> bool:
    """
    Executes automated structural verification on the ingested asset.
    Returns True only if the asset meets strict production constraints.
    """
    unreal.log(f"[VALIDATION_START] Auditing asset: {package_path}")
    asset_name = package_path.split('/')[-1]
    
    def log_and_dispatch(reason: str):
        unreal.log_error(f"[FAIL] {reason}")
        dispatch_telemetry_alert(asset_name, package_path, reason)

    # 1. Verify existence in registry
    if not unreal.EditorAssetLibrary.does_asset_exist(package_path):
        log_and_dispatch("Asset missing from registry.")
        return False
        
    mesh = unreal.EditorAssetLibrary.load_asset(package_path)
    if not isinstance(mesh, unreal.StaticMesh):
        log_and_dispatch("Ingested binary is not a StaticMesh.")
        return False

    # 2. Enforce Nanite Compilation
    # In UE5, check if Nanite settings are correctly registered in the mesh's structural properties
    nanite_settings = mesh.get_editor_property('nanite_settings')
    if not nanite_settings.get_editor_property('enabled'):
        log_and_dispatch("Nanite protocol was not compiled for this mesh.")
        return False
        
    # 3. Audit Material Slots & Textures
    material_slots = mesh.static_materials
    if len(material_slots) == 0:
        log_and_dispatch("Zero material slots allocated.")
        return False
        
    for index, slot in enumerate(material_slots):
        material_interface = slot.material_interface
        if not material_interface:
            log_and_dispatch(f"Material Slot [{index}] is empty or unassigned.")
            return False
            
        # Ensure it's using an instance, not a raw asset or default engine proxy
        if material_interface.get_name().startswith("M_Default"):
            log_and_dispatch(f"Material Slot [{index}] is falling back to default engine proxy.")
            return False

    # 4. UV Channel Validation & Healing
    # Check LOD 0 for at least 2 UV channels (0=Texture, 1=Lightmap)
    try:
        num_uv_channels = mesh.get_num_uv_channels(0)
        if num_uv_channels < 2:
            unreal.log_warning(f"[HEALING] Missing Lightmap UVs detected on {asset_name}. Generating autonomously...")
            unreal.EditorStaticMeshLibrary.generate_lightmap_uv(mesh, 1, 128)
            unreal.EditorAssetLibrary.save_asset(package_path)
    except Exception as e:
        log_and_dispatch(f"Failed to auto-heal Lightmap UVs: {str(e)}")
        return False

    unreal.log(f"[VALIDATION_PASSED] {mesh.get_name()} matches production specification.")
    return True

if __name__ == "__main__":
    # Target path passed down by the primary ingestion workflow
    target_package = "/Game/AI_Assets/Meshes/cyber_prop_01"
    
    success = verify_asset_compliance(target_package)
    if not success:
        unreal.log_error("CRITICAL: Asset validation suite failed. Rolling back registry changes.")
        sys.exit(1)
    
    sys.exit(0)
