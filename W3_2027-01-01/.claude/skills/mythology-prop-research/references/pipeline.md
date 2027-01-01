# Build and animation specification

Learned from the bows, Divyastra and Itihasa sets. Read the collection README files for what each contains.

## Contents
1. Specification
2. Build scripts
3. Animation patterns
4. Checks that caught real problems

## 1. Specification

| Item | Value |
|---|---|
| Units | Built in metres, exported in centimetres, +Z up |
| Triangles, LOD0 | Hand prop 10-40k, set piece up to 60k. LOD1 about 45%, LOD2 about 16% |
| Textures | One 2048 set per prop: BaseColor, Normal (OpenGL plus a `_DX` copy), ORM (occlusion, roughness, metallic), Emissive |
| Names | `SM_` static, `SK_` rigged, `T_` texture, `A_<Prop>_<Clip>` animation, `UCX_` collision, `SOCKET_` socket |
| Clips | 30 fps, root bone at the origin, no scale on root |
| Showcase video | 1920x1080, 24 fps, silent H.264 |

Origin: the grip for held props, the centre of the base on the ground for placed props.

## 2. Build scripts

Each collection carries its own copy in `Source/scripts`, because the library finds its folders from its own location. Copy `divya_lib.py`, `game_ready.py` and `check_holes.py` from the newest collection, then write a new props file.

- `divya_lib.Builder`: `lathe`, `tube`, `blade`, `petals`, `gem`, `ring`, `dome`, `grid`. Set `b.group = "bone_name"` before adding a part and it follows that bone.
- Repeats made with `xforms` share texture space, so their surroundings must match or baked shadows land in the wrong place. Parts that move apart during animation should also be baked apart, or contact shadows stay painted on them.
- `game_ready.pack_uvs` and `bake`: GPU Cycles.
- Order: patterns, build, `check_holes`, pack, bake, LODs and collision, rig, clips, export, re-import test, showcase.
- From the Itihasa set: `build.py` (build, pack, bake), `rig.py` (skeletons, clips as functions of the frame, `JOINS` and `check_joins`), `assets.py` (soft weights, LODs, collision, sockets, FBX, glTF), `check_exports.py`, `throw_dice.py` (physics baked to bones), `film.py` (hall, effects, cameras; a stopped render carries on).
- From the Lanka decor set, the newest copy of everything: `sculpt.py` (organic shapes such as animals: blend balls and limbs, then mesh them), `Builder.autosplit` (cuts long thin UV strips, which raised one prop from 16% to 64% texture use), `soften` for cloth grids and umbrella gores, `test_skin.py`, `preview_clips.py`, and a `film.py` that builds its own palace hall. `build.py -- FILE.blend Name` redoes one prop.

Devanagari: Pillow here has no complex text shaping, so conjuncts break. Render lettering with `make_text.js` from the Itihasa set (macOS script runner, no compiler needed) and look at the image. The Swift compiler on this Mac does not match its SDK.

## 3. Animation patterns

- **Every prop gets an Idle** that loops and is calm enough to watch for a minute.
- **Clips join exactly.** Share named poses between clips, and check that the last frame of one equals the first frame of the next. For spinning parts also match the speed.
- **Mechanical opening:** start parts one after another (2-3 frames apart), overshoot 5-8%, settle. Everything moving at once looks like a slider.
- **Impact:** wind-up, 1-2 frame strike, overshoot, decaying wobble. `exp(-k t) * cos(w t)` is enough.
- **Hanging parts** (bells, rings, tassels) lag behind the body and swing at their own slightly different speeds.
- **Loops:** use whole numbers of cycles for every wave in the clip.
- **Physics:** simulate once, bake to bones, and keep the simulation out of the delivered file.
- Record frames for sound and effects cues in the README. Animators of effects need them.

## 4. Checks that caught real problems

- Render with back faces in magenta (`check_holes.py`) before baking. It found holes that normal renders hid.
- Look at each clip at start, middle and end, not only the rest pose. Parts that clear each other at rest may cross when open.
- Preview clips before baking: move the source mesh with the clip functions and render small grey frames. Twenty clips took half a minute and no bake was wasted.
- Re-import each FBX in a separate Blender without a window and compare size, triangle count, bones and clip length. Also compare place, turn and **scale** of the bones during each clip.
- An animation-only FBX takes its rest pose from the frame that is current during export. A clip that starts away from rest, above all with scale, then plays wrongly in some importers. `assets.clip_fbx` adds a temporary rest key before the clip.
- Measure small parts that pass each other in every frame (`check_dice.py`). A die went through a game piece in a clip that looked fine.
- Run `test_skin.py` before exporting. It moves the real meshes through every clip and reports parts behind the wall, below the floor or stretched. It found a sword hilt 1.7 cm inside the wall. `check_exports.py` found the root of a torch 1 cm inside it.
- Never pass a negative thickness to `blade`: it swaps front and back.
- Flame meshes: near-black base colour, all colour in the emissive texture. With an orange base, any light next to the flame bleaches it white.
- Two faces in the same place flicker and speckle. Give linings and frames an offset of about a centimetre.
- "Shadow buffer full" in the render log means missing or flickering shadows. Set `shadow_maximum_resolution` to about .003 on every light and `shadow_pool_size` to 1024 before a long render.
- State in the README what was not tested, such as the import into Unreal.
- The Mac has 8 GB of memory. Run one render at a time.
