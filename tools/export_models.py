"""Exports the game's own Blender models as GLB files for the website (three.js).

    blender -b --factory-startup -P export_models.py -- <lastglyph dir> <hero_fighter.py> <out dir>

Uses lastglyph/tools/blender/build_sprites.py (the game's ships, enemies and coin) and the
store art's hero fighter. Modifiers (mirror, bevel) are applied; neon parts keep their glow
as glTF emission.
"""
import os
import sys

args = sys.argv[sys.argv.index("--") + 1:]
KS, HERO, OUT = args[0], args[1], args[2]
sys.path.insert(0, os.path.join(KS, "tools", "blender"))

import bpy  # noqa: E402

import build_sprites as bs  # noqa: E402

os.makedirs(OUT, exist_ok=True)

# the hero fighter's builder, without running its render
hero_src = open(HERO, encoding="utf-8").read().rsplit("\nmain()", 1)[0]
hero_ns = {"__name__": "hero_fighter", "__file__": HERO}
saved_argv = sys.argv
sys.argv = ["blender", "--", KS, os.path.join(OUT, "_scratch")]
exec(compile(hero_src, HERO, "exec"), hero_ns)
sys.argv = saved_argv

MODELS = {
    "hero": hero_ns["build_hero"],
    "ship": bs.build_ship,
    "drifter": bs.build_drifter,
    "runner": bs.build_runner,
    "carrier": bs.build_carrier,
    "mini": bs.build_mini,
    "boss": bs.build_boss,
    "ghost": bs.build_ghost,
    "shield": bs.build_shield,
    "coin": bs.build_coin,
}


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)


for name, build in MODELS.items():
    clear()
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    build(coll)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in coll.objects:
        ob.select_set(True)
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_cameras=False, export_lights=False, export_extras=True)
    for ob in coll.objects:
        if ob.get("glow_only"):
            print("  glow_only", name, ob.name, tuple(round(d, 2) for d in ob.dimensions))
    print("exported", name, os.path.getsize(path))
print("done")
