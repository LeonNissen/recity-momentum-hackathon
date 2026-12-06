"""Executed in a fresh bpy process per frame batch, never in Modal's worker thread."""
import hashlib
import json
import runpy
import subprocess
import sys
import time
from pathlib import Path

sys.path[:0] = ["/opt/film", "/opt/film/modal_render"]


def configure(scene, job):
    import bpy
    preferences = bpy.context.preferences.addons["cycles"].preferences
    devices = []
    for backend in ("OPTIX", "CUDA"):
        try:
            preferences.compute_device_type = backend
            preferences.get_devices()
            devices = [d for d in preferences.devices if d.type == backend]
            if devices:
                break
        except (TypeError, RuntimeError):
            continue
    if not devices:
        raise RuntimeError("No Cycles GPU available; refusing CPU fallback")
    for device in preferences.devices:
        device.use = device.type == backend
    scene.render.engine, scene.cycles.device = "CYCLES", "GPU"
    scene.cycles.samples = job["samples"]
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    # H100 OptiX tracing works, but its OptiX denoiser failed in the real fan-out
    # smoke. Use the already validated CPU OIDN path for denoising only
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_use_gpu = False
    scene.render.resolution_x, scene.render.resolution_y = job["width"], job["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = job["fps"]
    scene.render.fps_base = 1
    scene.render.threads_mode, scene.render.threads = "FIXED", 8
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    return {"backend": backend, "denoiser": scene.cycles.denoiser, "devices": [d.name for d in devices]}


def main():
    import bpy
    job = json.loads(Path(sys.argv[1]).read_text())
    start = time.monotonic()
    if job["blend"]:
        bpy.ops.wm.open_mainfile(filepath=job["blend"])
        scene = bpy.context.scene
    else:
        sys.path.insert(0, str(Path(job["script"]).parent))
        module = runpy.run_path(job["script"])
        if "build_scene" in module:
            scene = module["build_scene"](job)
        elif "build" in module and job["source"]:
            result = module["build"](Path(job["source"]), job["width"], job["samples"])
            scene = result[0] if isinstance(result, tuple) else result
        else:
            raise ValueError("Script needs build_scene(job), or build(source,width,samples) with --source")
    gpu = configure(scene, job)
    missing = [image.filepath for image in bpy.data.images if image.source == "FILE"
               and not image.packed_file and not Path(bpy.path.abspath(image.filepath)).is_file()]
    if missing:
        raise FileNotFoundError(f"Unpacked missing image assets: {missing}")
    build_seconds = time.monotonic() - start
    folder = Path("/vol/runs") / job["run_id"]
    (folder / "frames").mkdir(exist_ok=True)
    rows = []
    hardware = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], text=True).strip()
    receipt = {"batch": job["batch"], "blender": bpy.app.version_string, **gpu,
               "hardware": hardware, "build_seconds": build_seconds, "objects": len(scene.objects), "frames": rows,
               "shared_look": json.loads(scene.get("shared_look_receipt", "null")),
               "model_source_commit": scene.get("model_source_commit", "unrecorded")}
    for frame in job["frames"]:
        scene.frame_set(frame)
        target = folder / "frames" / f"{frame:06d}.png"
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite {target}")
        scene.render.filepath = str(target)
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        rows.append({"frame": frame, "seconds": time.monotonic() - started,
                     "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "bytes": target.stat().st_size})
        (folder / f"receipt-{job['batch']}.json").write_text(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
