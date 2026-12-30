"""Runs INSIDE Blender 5.2: lets blender_studio_mcp.py control this Blender session.

The MCP server starts Blender with this file loaded. To control a Blender window you opened
yourself, install this file as an add-on (Preferences > Add-ons > Install from Disk).

Requests arrive on a private Unix socket that only your macOS user can open (no network port).
A background thread receives them; the work runs on Blender's main thread, because bpy is not
thread-safe.
"""

bl_info = {
    "name": "Blender Studio MCP Bridge",
    "blender": (5, 2, 0),
    "category": "Development",
    "description": "Lets the blender-studio MCP server control this Blender session",
}

import contextlib
import io
import json
import linecache
import os
import queue
import socket
import tempfile
import threading
import traceback
from pathlib import Path

import bpy
from mathutils import Vector

SOCKET_PATH = Path(os.environ.get("BLENDER_STUDIO_SOCKET", Path.home() / ".blender_studio" / "bridge.sock"))
CODE_NAME = "<claude>"
MAX_STDOUT = 20_000
MAX_OBJECTS = 200

_jobs: "queue.Queue[_Job]" = queue.Queue()
_listener: socket.socket | None = None
_stop = threading.Event()


class _Job:
    def __init__(self, request):
        self.request = request
        self.response = {"ok": False, "error": "Blender closed before finishing."}
        self.done = threading.Event()


# ---------------------------------------------------------------- helpers


def _plain(value, depth=0):
    """Turn Blender values (vectors, matrices, data-blocks) into JSON-friendly ones."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return round(value, 5)
    if isinstance(value, bpy.types.ID):
        return f"{type(value).__name__}({value.name!r})"
    if depth < 6:
        if isinstance(value, dict):
            return {str(k): _plain(v, depth + 1) for k, v in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [_plain(v, depth + 1) for v in value]
        if not isinstance(value, bpy.types.bpy_struct) and hasattr(value, "__len__") and hasattr(value, "__getitem__"):
            with contextlib.suppress(Exception):
                return [_plain(v, depth + 1) for v in value]
    return repr(value)


@contextlib.contextmanager
def _ui_context():
    """Give operators a 3D viewport to work in, as if the mouse were over it."""
    window = next(iter(bpy.context.window_manager.windows), None)
    area = next((a for a in window.screen.areas if a.type == "VIEW_3D"), None) if window else None
    if area is None:
        with bpy.context.temp_override(window=window) if window else contextlib.nullcontext():
            yield
        return
    region = next(r for r in area.regions if r.type == "WINDOW")
    with bpy.context.temp_override(window=window, area=area, region=region):
        yield


@contextlib.contextmanager
def _restore(*pairs):
    """Put these (owner, attribute) settings back afterwards, in the order given."""
    saved = [(owner, attr, getattr(owner, attr)) for owner, attr in pairs]
    try:
        yield
    finally:
        for owner, attr, value in saved:
            with contextlib.suppress(Exception):
                setattr(owner, attr, value)


def _render_settings(scene):
    render, image = scene.render, scene.render.image_settings
    return _restore(
        (scene, "camera"), (render, "engine"), (render, "filepath"),
        (render, "resolution_x"), (render, "resolution_y"), (render, "resolution_percentage"),
        (image, "media_type"), (image, "file_format"),
        (scene.eevee, "taa_render_samples"), (scene.cycles, "samples"),
        (render.ffmpeg, "format"), (render.ffmpeg, "codec"),
    )


# ---------------------------------------------------------------- operations


def op_python(params):
    """Run any Python with full bpy access. The code sets `result` to return data."""
    code = params["code"]
    linecache.cache[CODE_NAME] = (len(code), None, code.splitlines(True), CODE_NAME)
    out = io.StringIO()
    error = None
    namespace = {"__name__": "__main__", "bpy": bpy}
    try:
        with _ui_context(), contextlib.redirect_stdout(out):
            exec(compile(code, CODE_NAME, "exec"), namespace)
            bpy.context.view_layer.update()
    except BaseException as exc:  # includes sys.exit(): code must not be able to end the bridge
        tb = traceback.TracebackException.from_exception(exc)
        own = [frame for frame in tb.stack if frame.filename == CODE_NAME]
        tb.stack = traceback.StackSummary.from_list(own)
        error = "".join(tb.format())
    if not bpy.app.background:
        with contextlib.suppress(Exception), _ui_context():
            bpy.ops.ed.undo_push(message=f"Claude: {params.get('label') or 'script'}")

    printed = out.getvalue()
    if len(printed) > MAX_STDOUT:
        printed = printed[:MAX_STDOUT] + f"\n[cut: {len(printed) - MAX_STDOUT} more characters]"
    if error:
        printed_note = f"\nPrinted before the error:\n{printed}" if printed else ""
        raise RuntimeError(f"{error}Steps before the failing line already changed the scene.{printed_note}")
    return {"result": _plain(namespace.get("result")), "stdout": printed}


def op_scene(params):
    """Describe the open file."""
    scene = bpy.context.scene
    needle = (params.get("name_contains") or "").lower()
    matches = [o for o in scene.objects if needle in o.name.lower()]
    objects = []
    for o in matches[:MAX_OBJECTS]:
        entry = {
            "name": o.name,
            "type": o.type,
            "location": _plain(o.matrix_world.translation),
            "dimensions": _plain(o.dimensions),
            "collections": [c.name for c in o.users_collection],
        }
        if o.parent:
            entry["parent"] = o.parent.name
        if o.modifiers:
            entry["modifiers"] = [f"{m.name} ({m.type})" for m in o.modifiers]
        materials = [s.material.name for s in o.material_slots if s.material]
        if materials:
            entry["materials"] = materials
        if o.animation_data and o.animation_data.action:
            entry["action"] = o.animation_data.action.name
        if o.hide_render or o.hide_get():
            entry["hidden"] = {"viewport": o.hide_get(), "render": o.hide_render}
        objects.append(entry)
    return {
        "blender_version": bpy.app.version_string,
        "window": "none (background)" if bpy.app.background else "open",
        "file": bpy.data.filepath or "(never saved)",
        "unsaved_changes": bpy.data.is_dirty,
        "scene": scene.name,
        "mode": bpy.context.mode,
        "engine": scene.render.engine,
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
        "frames": {"current": scene.frame_current, "start": scene.frame_start, "end": scene.frame_end, "fps": scene.render.fps},
        "camera": scene.camera.name if scene.camera else None,
        "world": scene.world.name if scene.world else None,
        "object_count": len(matches),
        "objects": objects,
        **({"note": f"Only the first {MAX_OBJECTS} are listed. Use name_contains."} if len(matches) > MAX_OBJECTS else {}),
    }


VIEW_DIRECTIONS = {  # the way the camera looks
    "perspective": (-1.0, 1.4, -0.7),
    "front": (0, 1, 0), "back": (0, -1, 0), "right": (-1, 0, 0), "left": (1, 0, 0), "top": (0, 0, -1),
}


def _outline(obj, depsgraph):
    """World-space points that show the object's real extent; bounding boxes leave empty space."""
    evaluated = obj.evaluated_get(depsgraph)
    if obj.type == "MESH" and len(evaluated.data.vertices):
        vertices = evaluated.data.vertices
        step = len(vertices) // 2000 + 1
        points = [vertices[i].co for i in range(0, len(vertices), step)]
    else:
        points = [Vector(c) for c in evaluated.bound_box]
    return [obj.matrix_world @ p for p in points]


def _frame_camera(scene, view, focus):
    """Create a temporary camera that fits the focus objects (default: everything visible)."""
    if focus:
        missing = [n for n in focus if n not in scene.objects]
        if missing:
            raise ValueError(f"No object named {missing}. Use get_scene to see the names.")
        targets = [scene.objects[n] for n in focus]
        targets += [child for t in targets for child in t.children_recursive]
    else:
        targets = [o for o in scene.objects if o.type not in {"LIGHT", "CAMERA", "SPEAKER", "LIGHT_PROBE"} and not o.hide_render]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    corners = [p for o in targets if o.type != "EMPTY" for p in _outline(o, depsgraph)]
    if not corners:
        raise ValueError("There is nothing to look at: the scene has no visible objects.")

    data = bpy.data.cameras.new("_look")
    camera = bpy.data.objects.new("_look", data)
    scene.collection.objects.link(camera)
    camera.rotation_euler = Vector(VIEW_DIRECTIONS[view]).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    bpy.context.view_layer.update()
    location, _ = camera.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), [v for c in corners for v in c])
    center = sum(corners, Vector()) / len(corners)
    camera.location = location - Vector(VIEW_DIRECTIONS[view]).normalized() * (location - center).length * 0.08
    reach = max((c - camera.location).length for c in corners)
    data.clip_start, data.clip_end = max(reach / 10_000, 0.001), reach * 20
    return camera


def op_look(params):
    """Render a quick picture without changing the scene."""
    scene = bpy.context.scene
    view, size = params.get("view", "perspective"), params.get("size", 768)
    path = tempfile.mktemp(prefix="look_", suffix=".png")
    temp_camera = None
    with _render_settings(scene), _restore((scene, "frame_current")):
        try:
            if params.get("frame") is not None:
                scene.frame_set(params["frame"])
            if view == "camera":
                if not scene.camera:
                    raise ValueError("The scene has no active camera. Use another view, or add a camera first.")
                aspect = scene.render.resolution_y / scene.render.resolution_x
            else:
                aspect = 0.75
            scene.render.resolution_x = size if aspect <= 1 else round(size / aspect)
            scene.render.resolution_y = round(size * aspect) if aspect <= 1 else size
            scene.render.resolution_percentage = 100
            if view != "camera":
                temp_camera = _frame_camera(scene, view, params.get("focus"))
            scene.render.engine = "BLENDER_WORKBENCH" if params.get("shading") == "solid" else "BLENDER_EEVEE"
            scene.eevee.taa_render_samples = 24
            scene.render.image_settings.media_type = "IMAGE"
            scene.render.image_settings.file_format = "PNG"
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
        finally:
            if temp_camera:
                data = temp_camera.data
                bpy.data.objects.remove(temp_camera)
                bpy.data.cameras.remove(data)
    if params.get("frame") is not None:
        scene.frame_set(scene.frame_current)
    lit = params.get("shading") == "solid" or any(o.type == "LIGHT" for o in scene.objects)
    return {"image_path": path, "note": None if lit else "The scene has no light objects, so it may look dark."}


def op_render(params):
    """Render the active camera to a file, as a still or as an MP4 of the frame range."""
    scene = bpy.context.scene
    if not scene.camera:
        raise ValueError("The scene has no active camera. Add one and set scene.camera first.")
    path = Path(params["filepath"]).expanduser()
    if not path.is_absolute():
        raise ValueError("filepath must be an absolute path.")
    animation = bool(params.get("animation"))
    path = path.with_suffix(".mp4" if animation else ".png")
    if path.exists() and not params.get("overwrite"):
        raise ValueError(f"{path} already exists. Choose another name, or set overwrite to true.")
    path.parent.mkdir(parents=True, exist_ok=True)

    with _render_settings(scene):
        render, image = scene.render, scene.render.image_settings
        if params.get("engine"):
            render.engine = {"eevee": "BLENDER_EEVEE", "cycles": "CYCLES"}[params["engine"]]
        if params.get("samples"):
            scene.eevee.taa_render_samples = scene.cycles.samples = params["samples"]
        render.resolution_x = params.get("width") or render.resolution_x
        render.resolution_y = params.get("height") or render.resolution_y
        render.resolution_percentage = 100
        image.media_type = "VIDEO" if animation else "IMAGE"
        image.file_format = "FFMPEG" if animation else "PNG"
        if animation:
            render.ffmpeg.format, render.ffmpeg.codec = "MPEG4", "H264"
        render.filepath = str(path)
        engine = render.engine
        bpy.ops.render.render(animation=animation, write_still=not animation)
    if not path.is_file():
        raise RuntimeError(f"Blender finished but {path} was not written.")
    return {"file": str(path), "engine": engine, "size_kb": path.stat().st_size // 1024}


def _describe_property(prop):
    info = {"type": prop.type}
    if prop.description:
        info["description"] = prop.description
    if prop.type == "ENUM":
        info["options"] = [i.identifier for i in prop.enum_items][:80]
    if prop.type in {"INT", "FLOAT", "BOOLEAN", "STRING", "ENUM"}:
        is_array = getattr(prop, "is_array", False)
        info["default"] = _plain(prop.default_array if is_array else prop.default)
    if prop.is_readonly:
        info["readonly"] = True
    return info


def _node_sockets(type_name):
    """Socket names exist only on a real node, so create one briefly and read them."""
    for tree_type in ("ShaderNodeTree", "GeometryNodeTree", "CompositorNodeTree"):
        tree = bpy.data.node_groups.new("_inspect", tree_type)
        try:
            node = tree.nodes.new(type_name)
            return {
                side: [
                    {"name": s.name, "type": s.type, **({"default": _plain(s.default_value)} if hasattr(s, "default_value") else {})}
                    for s in getattr(node, side)
                    if s.enabled
                ]
                for side in ("inputs", "outputs")
            }
        except RuntimeError:
            continue
        finally:
            bpy.data.node_groups.remove(tree)
    return None


def op_api(params):
    """Look up the real API of this Blender version, or search it."""
    query = params["query"].strip()
    name = query.removeprefix("bpy.types.").removeprefix("bpy.ops.").split("(")[0]

    module, _, operator = name.partition(".")
    if operator and operator in dir(getattr(bpy.ops, module, None)):
        rna = getattr(getattr(bpy.ops, module), operator).get_rna_type()
        return {
            "operator": f"bpy.ops.{name}",
            "description": rna.description,
            "parameters": {p.identifier: _describe_property(p) for p in rna.properties if p.identifier != "rna_type"},
        }

    cls = getattr(bpy.types, name, None)
    if cls is not None and hasattr(cls, "bl_rna"):
        rna = cls.bl_rna
        inherited = set(rna.base.properties.keys()) if rna.base else set()
        info = {
            "type": f"bpy.types.{name}",
            "description": rna.description,
            "base": rna.base.identifier if rna.base else None,
            "properties": {p.identifier: _describe_property(p) for p in rna.properties if p.identifier not in inherited},
            "functions": {f.identifier: [p.identifier for p in f.parameters] for f in rna.functions},
        }
        if issubclass(cls, bpy.types.Node):
            info["sockets"] = _node_sockets(name)
        return info

    words = query.lower().replace("_", " ").split()
    found = []
    for mod in dir(bpy.ops):
        for op in dir(getattr(bpy.ops, mod)):
            with contextlib.suppress(Exception):
                description = getattr(getattr(bpy.ops, mod), op).get_rna_type().description
                found.append((f"bpy.ops.{mod}.{op}", description))
    for type_name in dir(bpy.types):
        rna = getattr(getattr(bpy.types, type_name), "bl_rna", None)
        if rna:
            found.append((f"bpy.types.{type_name}", f"{rna.name}. {rna.description}"))

    def score(item):
        in_name = sum(w in item[0].lower() for w in words)
        in_text = sum(w in f"{item[0]} {item[1]}".lower().replace("_", " ") for w in words)
        return in_text, in_name, -len(item[0])

    hits = sorted((f for f in found if score(f)[0] == len(words)), key=score, reverse=True)
    if not hits:
        raise ValueError(f"Nothing in Blender {bpy.app.version_string} matches {query!r}. Try fewer or simpler words.")
    return {"matches": {n: d for n, d in hits[:30]}, "total": len(hits)}


def op_shutdown(_params):
    _stop.set()
    return {}


OPERATIONS = {"python": op_python, "scene": op_scene, "look": op_look, "render": op_render, "api": op_api, "shutdown": op_shutdown}


# ---------------------------------------------------------------- transport


def _run(job):
    try:
        job.response = {"ok": True, "data": OPERATIONS[job.request["op"]](job.request.get("params") or {})}
    except Exception as exc:
        job.response = {"ok": False, "error": str(exc) or repr(exc)}
    finally:
        job.done.set()


def _pump():
    """Blender calls this on its main thread every 50 ms."""
    with contextlib.suppress(queue.Empty):
        while True:
            _run(_jobs.get_nowait())
    return 0.05


def _handle(conn):
    with conn, contextlib.suppress(OSError, ValueError), conn.makefile("rwb") as stream:
        line = stream.readline()
        if not line:
            return
        job = _Job(json.loads(line))
        _jobs.put(job)
        job.done.wait()
        stream.write(json.dumps(job.response).encode() + b"\n")


def _accept(listener):
    while True:
        try:
            conn, _ = listener.accept()
        except OSError:  # the listener was closed
            return
        threading.Thread(target=_handle, args=(conn,), daemon=True).start()


def register():
    global _listener
    SOCKET_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if SOCKET_PATH.exists():
        with socket.socket(socket.AF_UNIX) as probe:
            try:
                probe.connect(str(SOCKET_PATH))
            except OSError:
                SOCKET_PATH.unlink()  # left behind by a Blender that has closed
            else:
                print("Blender Studio bridge: another Blender window is already connected.")
                return
    _listener = socket.socket(socket.AF_UNIX)
    _listener.bind(str(SOCKET_PATH))
    os.chmod(SOCKET_PATH, 0o600)
    _listener.listen()
    threading.Thread(target=_accept, args=(_listener,), daemon=True).start()
    if not bpy.app.background:
        bpy.app.timers.register(_pump, persistent=True)
    print(f"Blender Studio bridge: ready on {SOCKET_PATH}")


def unregister():
    global _listener
    if _listener:
        _listener.close()
        _listener = None
        SOCKET_PATH.unlink(missing_ok=True)
    if bpy.app.timers.is_registered(_pump):
        bpy.app.timers.unregister(_pump)


if __name__ == "__main__":
    register()
    if bpy.app.background and _listener:  # timers do not run without a window, so loop here
        while not _stop.is_set():
            with contextlib.suppress(queue.Empty):
                _run(_jobs.get(timeout=0.2))
        unregister()
