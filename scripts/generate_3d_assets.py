"""
Generate precision-modeled industrial GLB 3D models and 4:3 studio product renders
for AGA Engineering using Blender 5.3.0 in background mode.
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static"))
MODELS_DIR = os.path.join(OUT_DIR, "models")
IMAGES_DIR = os.path.join(OUT_DIR, "images", "products")

os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(IMAGES_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_material(name, color, metallic=0.85, roughness=0.25):
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = (*color, 1.0)
    mat.metallic = metallic
    mat.roughness = roughness
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def get_materials():
    return {
        "ss316": create_material("SS316", (0.74, 0.77, 0.80), metallic=0.92, roughness=0.24),
        "ss_dark": create_material("SS_Dark", (0.48, 0.52, 0.57), metallic=0.88, roughness=0.32),
        "brass": create_material("Brass", (0.78, 0.60, 0.24), metallic=0.90, roughness=0.26),
        "handle_blue": create_material("HandleBlue", (0.04, 0.24, 0.50), metallic=0.15, roughness=0.38),
        "handle_red": create_material("HandleRed", (0.68, 0.12, 0.12), metallic=0.15, roughness=0.38),
        "handle_black": create_material("HandleBlack", (0.10, 0.12, 0.15), metallic=0.10, roughness=0.45),
        "ptfe": create_material("PTFE", (0.93, 0.94, 0.96), metallic=0.0, roughness=0.42),
        "viton": create_material("Viton", (0.12, 0.12, 0.13), metallic=0.0, roughness=0.55),
        "glass": create_material("DialWhite", (0.95, 0.96, 0.98), metallic=0.05, roughness=0.18),
    }


def add_cylinder(name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), segs=32, mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if bevel > 0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_box(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_hex_nut(name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    return add_cylinder(name, radius, depth, loc=loc, rot=rot, segs=6, mat=mat, bevel=radius * 0.04)


def add_torus(name, major_r, minor_r, loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major_r, minor_radius=minor_r, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    return obj


def build_double_ferrule_fitting(m):
    objs = []
    # Central hex body
    objs.append(add_hex_nut("BodyHex", 0.36, 0.34, (0, 0, 0), (0, math.pi / 2, 0), m["ss316"]))
    # Left & right threaded shanks + compression nuts
    for side in (-1, 1):
        objs.append(add_cylinder(f"Shank_{side}", 0.23, 0.42, (side * 0.34, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"], bevel=0.01))
        objs.append(add_hex_nut(f"CompNut_{side}", 0.34, 0.30, (side * 0.62, 0, 0), (0, math.pi / 2, 0), m["ss316"]))
        objs.append(add_cylinder(f"TubeStub_{side}", 0.16, 0.28, (side * 0.86, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"], bevel=0.01))
        objs.append(add_torus(f"FerruleRing_{side}", 0.17, 0.025, (side * 0.78, 0, 0), (0, math.pi / 2, 0), m["ss316"]))
    return objs


def build_single_ferrule_fitting(m):
    objs = []
    # Tee-style or straight fitting with distinct brass/SS ferrule collar
    objs.append(add_hex_nut("BodyHex", 0.34, 0.38, (0, 0, 0), (0, math.pi / 2, 0), m["ss316"]))
    objs.append(add_cylinder("MaleThread", 0.22, 0.45, (-0.38, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"], bevel=0.015))
    objs.append(add_cylinder("SocketCollar", 0.24, 0.36, (0.35, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"]))
    objs.append(add_hex_nut("Nut", 0.33, 0.28, (0.60, 0, 0), (0, math.pi / 2, 0), m["ss316"]))
    objs.append(add_cylinder("TubeEnd", 0.16, 0.26, (0.82, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"], bevel=0.01))
    return objs


def build_needle_valve(m):
    objs = []
    # Forged barstock body
    objs.append(add_box("ValveBody", (0.85, 0.54, 0.60), (0, 0, 0), mat=m["ss316"], bevel=0.025))
    # Inlet/outlet female hex ports
    for side in (-1, 1):
        objs.append(add_hex_nut(f"Port_{side}", 0.26, 0.26, (side * 0.54, 0, 0), (0, math.pi / 2, 0), m["ss_dark"]))
    # Bonnet & stem assembly
    objs.append(add_hex_nut("BonnetHex", 0.24, 0.30, (0, 0, 0.44), mat=m["ss316"]))
    objs.append(add_cylinder("PackingNut", 0.16, 0.24, (0, 0, 0.68), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_cylinder("Stem", 0.07, 0.34, (0, 0, 0.90), mat=m["ss316"]))
    # T-Bar handle
    objs.append(add_cylinder("TBarHub", 0.12, 0.18, (0, 0, 1.08), mat=m["handle_blue"], bevel=0.015))
    objs.append(add_cylinder("TBarHandle", 0.065, 0.95, (0, 0, 1.08), (0, math.pi / 2, 0), mat=m["ss316"], bevel=0.015))
    return objs


def build_ball_valve(m):
    objs = []
    # 3-piece bolted/barstock body
    objs.append(add_box("CenterBody", (0.72, 0.64, 0.64), (0, 0, 0), mat=m["ss316"], bevel=0.03))
    for side in (-1, 1):
        objs.append(add_hex_nut(f"EndCap_{side}", 0.33, 0.34, (side * 0.52, 0, 0), (0, math.pi / 2, 0), m["ss_dark"]))
        objs.append(add_cylinder(f"Bore_{side}", 0.18, 0.16, (side * 0.66, 0, 0), (0, math.pi / 2, 0), mat=m["ptfe"]))
    # Stem & lever handle
    objs.append(add_cylinder("StemCollar", 0.16, 0.22, (0, 0, 0.42), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_cylinder("Stem", 0.08, 0.22, (0, 0, 0.58), mat=m["ss316"]))
    objs.append(add_box("LeverArm", (0.95, 0.16, 0.07), (0.36, 0, 0.70), mat=m["handle_blue"], bevel=0.015))
    objs.append(add_box("LeverGrip", (0.58, 0.20, 0.10), (0.54, 0, 0.70), mat=m["handle_black"], bevel=0.02))
    return objs


def build_manifold_valve(m, ways=5):
    objs = []
    width = 1.65 if ways >= 5 else (1.25 if ways == 3 else 0.95)
    objs.append(add_box("ManifoldBlock", (width, 0.58, 0.68), (0, 0, 0), mat=m["ss316"], bevel=0.025))
    # Process ports on back/bottom
    objs.append(add_cylinder("Port1", 0.16, 0.24, (-width * 0.24, -0.38, 0), (math.pi / 2, 0, 0), mat=m["ss_dark"]))
    objs.append(add_cylinder("Port2", 0.16, 0.24, (width * 0.24, -0.38, 0), (math.pi / 2, 0, 0), mat=m["ss_dark"]))
    # Valve bonnets & T-bars along top/front
    offsets = [-0.62, -0.31, 0.0, 0.31, 0.62] if ways >= 5 else ([-0.40, 0.0, 0.40] if ways == 3 else [-0.26, 0.26])
    for idx, x in enumerate(offsets):
        color = m["handle_red"] if (ways >= 3 and idx == len(offsets) // 2) else m["handle_blue"]
        objs.append(add_hex_nut(f"Bonnet_{idx}", 0.12, 0.18, (x, 0, 0.42), mat=m["ss_dark"]))
        objs.append(add_cylinder(f"Stem_{idx}", 0.05, 0.24, (x, 0, 0.58), mat=m["ss316"]))
        objs.append(add_cylinder(f"Handle_{idx}", 0.04, 0.42, (x, 0, 0.70), (math.pi / 2, 0, 0), mat=color, bevel=0.01))
    return objs


def build_check_valve(m):
    objs = []
    objs.append(add_hex_nut("MainBody", 0.38, 0.86, (0, 0, 0), (0, math.pi / 2, 0), m["ss316"]))
    objs.append(add_cylinder("EndPortL", 0.25, 0.32, (-0.56, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_cylinder("EndPortR", 0.25, 0.32, (0.56, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_torus("SealBand", 0.26, 0.02, (0.38, 0, 0), (0, math.pi / 2, 0), m["viton"]))
    return objs


def build_monoflange(m):
    objs = []
    # ASME Flange disc
    objs.append(add_cylinder("FlangeDisc", 0.78, 0.28, (-0.36, 0, 0), (0, math.pi / 2, 0), mat=m["ss316"], bevel=0.02))
    # Bolt holes visual collars
    for i in range(4):
        ang = i * math.pi / 2 + math.pi / 4
        y, z = math.cos(ang) * 0.55, math.sin(ang) * 0.55
        objs.append(add_cylinder(f"BoltHole_{i}", 0.08, 0.30, (-0.36, y, z), (0, math.pi / 2, 0), mat=m["ss_dark"]))
    # Manifold block attached to flange
    objs.append(add_box("MonoBody", (0.72, 0.56, 0.56), (0.14, 0, 0), mat=m["ss316"], bevel=0.02))
    # Top & side valve handles
    objs.append(add_hex_nut("TopBonnet", 0.14, 0.20, (0.18, 0, 0.38), mat=m["ss_dark"]))
    objs.append(add_cylinder("TopStem", 0.055, 0.26, (0.18, 0, 0.56), mat=m["ss316"]))
    objs.append(add_cylinder("TopHandle", 0.045, 0.52, (0.18, 0, 0.68), (0, math.pi / 2, 0), mat=m["handle_blue"], bevel=0.01))
    objs.append(add_hex_nut("VentBonnet", 0.12, 0.18, (0.18, 0.36, 0), (math.pi / 2, 0, 0), mat=m["ss_dark"]))
    objs.append(add_cylinder("VentHandle", 0.04, 0.40, (0.18, 0.56, 0), (0, math.pi / 2, 0), mat=m["handle_red"], bevel=0.01))
    return objs


def build_relief_valve(m):
    objs = []
    # Vertical cylindrical body + angled outlet
    objs.append(add_hex_nut("LowerHex", 0.28, 0.36, (0, 0, -0.35), mat=m["ss316"]))
    objs.append(add_cylinder("Inlet", 0.18, 0.34, (0, 0, -0.66), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_cylinder("SpringHousing", 0.24, 0.72, (0, 0, 0.15), mat=m["ss316"], bevel=0.015))
    objs.append(add_cylinder("Cap", 0.26, 0.22, (0, 0, 0.62), mat=m["handle_red"], bevel=0.02))
    # Side outlet port
    objs.append(add_hex_nut("OutletPort", 0.22, 0.38, (0.34, 0, -0.25), (0, math.pi / 2, 0), m["ss_dark"]))
    return objs


def build_condensate_pot(m):
    objs = []
    # Horizontal pressure vessel
    objs.append(add_cylinder("MainChamber", 0.42, 1.30, (0, 0, 0), (0, math.pi / 2, 0), mat=m["ss316"], bevel=0.08))
    # End caps (spheres/cylinders)
    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, location=(side * 0.65, 0, 0))
        cap = bpy.context.active_object
        cap.scale = (0.45, 1.0, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        cap.data.materials.append(m["ss_dark"])
        objs.append(cap)
    # Top/side/bottom instrument nozzles
    objs.append(add_cylinder("NozzleTop", 0.12, 0.32, (0, 0, 0.52), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_cylinder("NozzleSide", 0.12, 0.32, (-0.28, 0.48, 0), (math.pi / 2, 0, 0), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_cylinder("NozzleBottom", 0.12, 0.32, (0.28, 0, -0.52), mat=m["ss_dark"], bevel=0.01))
    return objs


def build_syphon(m):
    objs = []
    # Coiled pigtail syphon using torus + straight legs
    objs.append(add_torus("Coil", 0.34, 0.065, (0, 0, 0.05), (math.pi / 2, 0, 0), m["ss316"]))
    objs.append(add_cylinder("LowerLeg", 0.065, 0.58, (-0.34, 0, -0.24), mat=m["ss316"]))
    objs.append(add_hex_nut("LowerHex", 0.16, 0.18, (-0.34, 0, -0.56), mat=m["ss_dark"]))
    objs.append(add_cylinder("UpperLeg", 0.065, 0.52, (0.34, 0, 0.32), mat=m["ss316"]))
    objs.append(add_hex_nut("UpperHex", 0.18, 0.20, (0.34, 0, 0.62), mat=m["ss_dark"]))
    return objs


def build_snubber(m):
    objs = []
    objs.append(add_hex_nut("SnubberHex", 0.36, 0.52, (0, 0, 0), (0, math.pi / 2, 0), m["ss316"]))
    objs.append(add_cylinder("MaleEnd", 0.20, 0.38, (-0.42, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_cylinder("FemaleEnd", 0.24, 0.34, (0.40, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_cylinder("SinterCore", 0.13, 0.06, (0.57, 0, 0), (0, math.pi / 2, 0), mat=m["brass"]))
    return objs


def build_push_in_fitting(m):
    objs = []
    # Elbow push-in fitting
    objs.append(add_cylinder("VertBody", 0.22, 0.56, (0, 0, 0), mat=m["ss316"], bevel=0.02))
    objs.append(add_hex_nut("ThreadHex", 0.25, 0.18, (0, 0, -0.26), mat=m["ss_dark"]))
    objs.append(add_cylinder("ThreadEnd", 0.17, 0.24, (0, 0, -0.45), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_torus("VitonSeal", 0.18, 0.022, (0, 0, -0.34), (0, 0, 0), m["viton"]))
    objs.append(add_cylinder("HorizArm", 0.21, 0.52, (0.28, 0, 0.14), (0, math.pi / 2, 0), mat=m["ss316"], bevel=0.02))
    objs.append(add_cylinder("ReleaseSleeve", 0.18, 0.14, (0.56, 0, 0.14), (0, math.pi / 2, 0), mat=m["handle_blue"], bevel=0.015))
    return objs


def build_air_header(m):
    objs = []
    objs.append(add_cylinder("HeaderPipe", 0.22, 1.80, (0, 0, 0), (0, math.pi / 2, 0), mat=m["ss316"], bevel=0.02))
    objs.append(add_cylinder("EndFlange", 0.42, 0.14, (-0.94, 0, 0), (0, math.pi / 2, 0), mat=m["ss_dark"], bevel=0.015))
    for i, x in enumerate([-0.60, -0.20, 0.20, 0.60]):
        objs.append(add_cylinder(f"Takeoff_{i}", 0.09, 0.34, (x, 0, 0.28), mat=m["ss_dark"]))
        objs.append(add_box(f"MiniValve_{i}", (0.16, 0.16, 0.16), (x, 0, 0.48), mat=m["ss316"], bevel=0.01))
        objs.append(add_box(f"MiniHandle_{i}", (0.26, 0.06, 0.04), (x + 0.08, 0, 0.60), mat=m["handle_blue"]))
    return objs


def build_pressure_gauge(m):
    objs = []
    objs.append(add_cylinder("GaugeCase", 0.62, 0.28, (0, 0, 0.25), (math.pi / 2, 0, 0), mat=m["ss316"], bevel=0.02))
    objs.append(add_cylinder("DialFace", 0.55, 0.04, (0, -0.13, 0.25), (math.pi / 2, 0, 0), mat=m["glass"]))
    objs.append(add_box("PointerNeedle", (0.03, 0.03, 0.38), (0.06, -0.16, 0.32), (0, 0.55, 0), mat=m["handle_red"]))
    objs.append(add_box("StemBlock", (0.22, 0.20, 0.30), (0, 0, -0.45), mat=m["ss_dark"], bevel=0.01))
    objs.append(add_hex_nut("StemHex", 0.20, 0.18, (0, 0, -0.62), mat=m["ss316"]))
    objs.append(add_cylinder("BottomThread", 0.13, 0.26, (0, 0, -0.80), mat=m["ss_dark"], bevel=0.01))
    return objs


MODELS = [
    ("double-ferrule-fitting", build_double_ferrule_fitting),
    ("single-ferrule-fitting", build_single_ferrule_fitting),
    ("needle-valve", build_needle_valve),
    ("ball-valve", build_ball_valve),
    ("manifold-valve-5way", lambda m: build_manifold_valve(m, 5)),
    ("manifold-valve-3way", lambda m: build_manifold_valve(m, 3)),
    ("manifold-valve-2way", lambda m: build_manifold_valve(m, 2)),
    ("check-valve", build_check_valve),
    ("monoflange-valve", build_monoflange),
    ("relief-valve", build_relief_valve),
    ("condensate-pot", build_condensate_pot),
    ("syphon", build_syphon),
    ("snubber", build_snubber),
    ("push-in-fitting", build_push_in_fitting),
    ("air-header", build_air_header),
    ("pressure-gauge", build_pressure_gauge),
]


def setup_studio_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "studio.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.957, 0.965, 0.973)
    scene.display.shading.show_specular_highlight = True
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.957, 0.965, 0.973, 1.0)  # #F4F6F8
        bg.inputs["Strength"].default_value = 1.0


def frame_camera(objs, offset_dir=Vector((2.2, -2.5, 1.45))):
    # Compute bounding box center & size
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for obj in objs:
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)
    center = (min_v + max_v) * 0.5
    radius = max((max_v - min_v).length * 0.5, 0.5)

    bpy.ops.object.camera_add(location=center + offset_dir * radius)
    cam = bpy.context.active_object
    direction = (center - cam.location).normalized()
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam, center, radius


def main():
    for slug, builder in MODELS:
        clear_scene()
        mats = get_materials()
        objs = builder(mats)

        # Export GLB (mesh objects only)
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        glb_path = os.path.join(MODELS_DIR, f"{slug}.glb")
        bpy.ops.export_scene.gltf(
            filepath=glb_path,
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_materials="EXPORT",
        )

        # Render 4:3 PNG primary studio image + alternate angle for gallery slides
        setup_studio_render()
        cam, center, radius = frame_camera(objs)
        png_path = os.path.join(IMAGES_DIR, f"{slug}.png")
        bpy.context.scene.render.filepath = png_path
        bpy.ops.render.render(write_still=True)

        cam.location = center + Vector((-2.1, -2.2, 1.9)) * radius
        cam.rotation_euler = (center - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
        alt_path = os.path.join(IMAGES_DIR, f"{slug}-alt.png")
        bpy.context.scene.render.filepath = alt_path
        bpy.ops.render.render(write_still=True)
        print(f"Generated {slug}: GLB={os.path.getsize(glb_path)}B, PNG={os.path.getsize(png_path)}B")


if __name__ == "__main__":
    main()
