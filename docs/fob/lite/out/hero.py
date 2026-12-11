# Run: blender -b -P hero.py   (Blender 3.6+ / 4.x). Writes OUT as a 1920x1080 Cycles render.
import bpy, math, os
from mathutils import Vector

OUT = '/home/user/junkr-obd/docs/fob/lite/out/hero-raw.png'
PARTS = [('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/fob_bottom.stl', (0.78, 0.78, 0.8), 0.55, 0.0), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/fob_top.stl', (0.78, 0.78, 0.8), 0.55, 0.0), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/cap1.stl', (0.78, 0.78, 0.8), 0.55, 0.0), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/cap2.stl', (0.78, 0.78, 0.8), 0.55, 0.0), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/cap3.stl', (0.78, 0.78, 0.8), 0.55, 0.0), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/perfboard.stl', (0.36, 0.38, 0.42), 0.35, 0.6), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/xiao.stl', (0.36, 0.38, 0.42), 0.35, 0.6), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/wires.stl', (0.36, 0.38, 0.42), 0.35, 0.6), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/foam.stl', (0.36, 0.38, 0.42), 0.35, 0.6), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/switches.stl', (0.36, 0.38, 0.42), 0.35, 0.6), ('/home/user/junkr-obd/docs/fob/lite/out/hero-meshes/lipo.stl', (0.36, 0.38, 0.42), 0.35, 0.6)]          # [(stl path, (r, g, b), roughness, metallic)]
SAMPLES = 96

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.film_transparent = False
sc.view_settings.view_transform = "Filmic" if "Filmic" in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items.keys() else "Standard"

lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for path, rgb, rough, metal in PARTS:
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=path)
    else:
        bpy.ops.import_mesh.stl(filepath=path)
    ob = bpy.context.selected_objects[0]
    mat = bpy.data.materials.new(os.path.basename(path)); mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    for c in ob.bound_box:
        w = ob.matrix_world @ Vector(c)
        lo = Vector(min(a, b_) for a, b_ in zip(lo, w)); hi = Vector(max(a, b_) for a, b_ in zip(hi, w))

centre = (lo + hi) / 2; size = (hi - lo).length
# ground that only catches the shadow
bpy.ops.mesh.primitive_plane_add(size=size * 8, location=(centre.x, centre.y, lo.z - 0.2))
gr = bpy.context.object; gr.is_shadow_catcher = True
# world and key / fill / rim lights
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.93, 0.94, 0.96, 1); world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
def area(loc, energy, sz):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.size = sz
    d = centre - l.location; l.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
area(centre + Vector((size * 1.2, -size * 1.4, size * 1.4)), 2.2e5 * (size / 300) ** 2, size * 0.9)
area(centre + Vector((-size * 1.6, -size * 0.6, size * 0.7)), 0.8e5 * (size / 300) ** 2, size * 1.1)
area(centre + Vector((-size * 0.3, size * 1.6, size * 0.9)), 1.2e5 * (size / 300) ** 2, size * 0.8)
# camera: 3/4 view, 16:9, the box fits with margin
bpy.ops.object.camera_add(location=centre + Vector((size * 1.05, -size * 1.25, size * 0.75))); cam = bpy.context.object
cam.data.lens = 70
cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
dist = (cam.location - centre).length
cam.data.lens = 36 * dist / (size * 1.25)   # sensor 36 mm: frame the bounding diagonal with margin
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
