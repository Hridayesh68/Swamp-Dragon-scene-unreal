"""
Diagnose and fix white/missing-texture issues on Wraithwood_Trunks_3_Stylized_Dead_Tree
and inspect PCG_SwampFoliage Static Mesh Spawner entries.

Requires: "Python Editor Script Plugin" enabled in Unreal Engine 5.
Run in UE5 Editor: Tools -> Execute Python Script (or Output Log -> py).
"""

import unreal

WRAITHWOOD_DIR = "/Game/Fab/Wraithwood_Trunks_3_Stylized_Dead_Tree"
PCG_GRAPH_PATH = "/Game/ThirdPerson/PCG_SwampFoliage"

DEFAULT_TINTS = {
    "Smooth_Bark": unreal.LinearColor(0.16, 0.12, 0.09, 1.0),
    "Rough_Bark": unreal.LinearColor(0.12, 0.09, 0.07, 1.0),
    "Green_Stems": unreal.LinearColor(0.14, 0.22, 0.11, 1.0),
}

DEFAULT_PLACEHOLDER_PATHS = {
    "/Game/Fab/Textures/Standard/T_DefaultColor",
    "/Game/Fab/Textures/Standard/T_DefaultNormal",
    "/Game/Fab/Textures/Standard/T_DefaultMasks",
    "/Game/Fab/Textures/Standard/T_DefaultDisplacement",
}


def is_pure_white(color):
    return (
        abs(color.r - 1.0) < 1e-3
        and abs(color.g - 1.0) < 1e-3
        and abs(color.b - 1.0) < 1e-3
    )


def find_matching_texture(tex_map, mat_name, kind_tokens):
    mat_norm = mat_name.lower().replace("_", "")
    for tex_name, tex_obj in tex_map.items():
        t_norm = tex_name.lower().replace("_", "")
        if mat_norm in t_norm and any(tok in tex_name.lower() for tok in kind_tokens):
            return tex_obj
    return None


def inspect_and_fix_materials(mat_instances, textures):
    tex_map = {t.get_name(): t for t in textures}
    lib = unreal.MaterialEditingLibrary

    for mi in mat_instances:
        mi_name = mi.get_name()
        parent = mi.get_editor_property("parent")
        parent_path = parent.get_path_name() if parent else "None"
        unreal.log(f"[Wraithwood] MaterialInstance: {mi_name} | Parent: {parent_path}")

        scalar_names = lib.get_scalar_parameter_names(mi)
        vector_names = lib.get_vector_parameter_names(mi)
        texture_names = lib.get_texture_parameter_names(mi)
        unreal.log(
            f"  Params -> Scalar: {list(scalar_names)} | Vector: {list(vector_names)} | Texture: {list(texture_names)}"
        )

        changed = False

        for param_name in texture_names:
            cur_tex = lib.get_material_instance_texture_parameter_value(mi, param_name)
            cur_pkg = cur_tex.get_outer().get_name() if cur_tex else "None"
            is_missing = cur_tex is None or cur_pkg in DEFAULT_PLACEHOLDER_PATHS

            p_lower = str(param_name).lower()
            if is_missing:
                unreal.log(f"  [MISSING/DEFAULT] Texture '{param_name}' = {cur_pkg}")
                candidate = None
                if "normal" in p_lower:
                    candidate = find_matching_texture(tex_map, mi_name, ["normal", "_n"])
                elif "basecolor" in p_lower or "albedo" in p_lower or "diffuse" in p_lower:
                    candidate = find_matching_texture(tex_map, mi_name, ["albedo", "basecolor", "diffuse", "_b"])
                elif "roughness" in p_lower or "orm" in p_lower or "mask" in p_lower:
                    candidate = find_matching_texture(tex_map, mi_name, ["orm", "roughness", "mask"])

                if candidate and candidate != cur_tex:
                    lib.set_material_instance_texture_parameter_value(mi, param_name, candidate)
                    unreal.log(f"  [FIXED] Assigned '{param_name}' -> {candidate.get_path_name()}")
                    changed = True

        target_tint = DEFAULT_TINTS.get(mi_name)
        for v_name in vector_names:
            v_lower = str(v_name).lower()
            if "basecolor" in v_lower or "diffuse" in v_lower:
                cur_col = lib.get_material_instance_vector_parameter_value(mi, v_name)
                if is_pure_white(cur_col):
                    unreal.log(f"  [WHITE TINT] '{v_name}' = (1, 1, 1, {cur_col.a:.2f})")
                    if target_tint:
                        lib.set_material_instance_vector_parameter_value(mi, v_name, target_tint)
                        unreal.log(
                            f"  [FIXED] Set '{v_name}' -> ({target_tint.r:.2f}, {target_tint.g:.2f}, {target_tint.b:.2f}, 1.0)"
                        )
                        changed = True

        if changed:
            lib.update_material_instance(mi)
            unreal.EditorAssetLibrary.save_loaded_asset(mi)
            unreal.log(f"  [SAVED] {mi.get_path_name()}")


def inspect_and_fix_meshes(static_meshes, mat_instances):
    mi_map = {m.get_name(): m for m in mat_instances}
    for mesh in static_meshes:
        mesh_name = mesh.get_name()
        static_mats = mesh.get_editor_property("static_materials")
        changed = False
        for idx, sm in enumerate(static_mats):
            slot_name = str(sm.material_slot_name)
            cur_mat = sm.material_interface
            is_default = cur_mat is None or "WorldGridMaterial" in cur_mat.get_name()
            if is_default or cur_mat.get_name() != slot_name:
                target = mi_map.get(slot_name)
                if target and cur_mat != target:
                    mesh.set_material(idx, target)
                    unreal.log(f"[FIXED MESH] {mesh_name} slot[{idx}] '{slot_name}' -> {target.get_path_name()}")
                    changed = True
            else:
                unreal.log(f"[OK MESH] {mesh_name} slot[{idx}] '{slot_name}' -> {cur_mat.get_name()}")

        if changed:
            unreal.EditorAssetLibrary.save_loaded_asset(mesh)
            unreal.log(f"  [SAVED] {mesh.get_path_name()}")


def inspect_pcg():
    graph = unreal.EditorAssetLibrary.load_asset(PCG_GRAPH_PATH)
    if not graph:
        unreal.log_warning(f"[PCG] Graph not found: {PCG_GRAPH_PATH}")
        return

    unreal.log(f"[PCG] Inspecting graph: {graph.get_path_name()}")
    for node in graph.nodes:
        settings = node.get_settings()
        if isinstance(settings, unreal.PCGStaticMeshSpawnerSettings):
            selector = settings.get_editor_property("mesh_selector_parameters")
            if hasattr(selector, "mesh_entries"):
                meshes = [
                    e.descriptor.static_mesh.get_path_name()
                    for e in selector.mesh_entries
                    if e.descriptor and e.descriptor.static_mesh
                ]
                unreal.log(f"  Spawner '{node.node_title}': {meshes}")

    world = unreal.EditorLevelLibrary.get_editor_world()
    if world:
        for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.PCGVolume):
            unreal.log(f"[PCG] Level PCGVolume: {actor.get_actor_label()}")


def run():
    unreal.log("=== Wraithwood Material & PCG Diagnostic Start ===")
    asset_paths = unreal.EditorAssetLibrary.list_assets(WRAITHWOOD_DIR, recursive=True)

    static_meshes, mat_instances, textures = [], [], []
    for path in asset_paths:
        obj = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(obj, unreal.StaticMesh):
            static_meshes.append(obj)
        elif isinstance(obj, unreal.MaterialInstanceConstant):
            mat_instances.append(obj)
        elif isinstance(obj, unreal.Texture2D):
            textures.append(obj)

    unreal.log(
        f"[SCAN] Found {len(static_meshes)} StaticMeshes, {len(mat_instances)} MaterialInstances, {len(textures)} Textures."
    )
    inspect_and_fix_materials(mat_instances, textures)
    inspect_and_fix_meshes(static_meshes, mat_instances)
    inspect_pcg()
    unreal.log("=== Wraithwood Material & PCG Diagnostic Complete ===")


if __name__ == "__main__":
    run()
