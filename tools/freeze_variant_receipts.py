"""Keep historical/teammate experiment receipts bound to their original inputs (#i134).

Only rewrites source paths after proving baseline git bytes match the recorded hash.
Numbers, steps, timestamps and hashes are preserved. Current-plan producers must rerun.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

import calllog

ROOT = Path(__file__).resolve().parents[1]
FOLDER = Path("data/variants/seattle-before-zero-built-up")
HISTORICAL = ("tools/residual_exposure.py:", "tools/flair_sites.py:", "response_agent/landslide.py:",
              "response_agent/quake.py ", "response_agent/drill.py:")


def main():
    manifest = json.loads((ROOT / FOLDER / "manifest.json").read_text())
    references = [manifest["git_commit"]]
    intermediate = ROOT / "data/variants/seattle-i176-intermediate/manifest.json"
    if intermediate.exists():
        references.append(json.loads(intermediate.read_text())["commit"])
    sample_source = "data/styles/seattle-compact_sponge.geojson"
    with tarfile.open(ROOT / FOLDER / "plan.tar.gz") as archive:
        baseline_style = archive.extractfile(sample_source).read()
    target = ROOT / FOLDER / "frozen-inputs" / sample_source
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.read_bytes() != baseline_style:
        raise ValueError("Historical server sample source must remain immutable")
    target.write_bytes(baseline_style)
    count, frozen = 0, set()
    for record in calllog.load_records(ROOT):
        if record.get("kind") != "own" or not record.get("step", "").startswith(HISTORICAL):
            continue
        changed = False
        for source in record.get("sources", []):
            path = source["path"]
            if (ROOT / path).is_file() and calllog.sha256_of(ROOT / path) == source["sha256"]:
                continue
            original, reference = None, None
            for candidate in references:
                result = subprocess.run(["git", "show", f"{candidate}:{path}"], cwd=ROOT, capture_output=True)
                if result.returncode == 0 and hashlib.sha256(result.stdout).hexdigest() == source["sha256"]:
                    original, reference = result.stdout, candidate
                    break
            if original is None:
                raise ValueError(f"Cannot freeze unverified historical source: {record['id']}: {path}")
            preserved = (FOLDER / "frozen-inputs" / path if reference == references[0] else
                         FOLDER / "frozen-inputs" / source["sha256"][:16] / path)
            target = ROOT / preserved
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and target.read_bytes() != original:
                raise ValueError(f"Never overwrite another variant input: {target}")
            target.write_bytes(original)
            source["path"] = str(preserved)
            frozen.add(str(preserved))
            changed = True
        if changed:
            record["variant_status"] = "historical before #i134; original numbers, source bytes and hashes preserved; not the revised shown plan"
            (ROOT / "data/calls" / f"{record['id']}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
            count += 1
    print(f"Frozen {len(frozen)} verified input files for {count} historical receipts; no number changed")
    analysis_path = ROOT / "data/residual-exposure/seattle/analysis.json"
    analysis = json.loads(analysis_path.read_text())
    active = "data/rehousing/seattle-plan-compact_sponge.tif"
    if analysis["baseline_sha256"] != calllog.sha256_of(ROOT / active):
        frozen_baseline = str(FOLDER / "frozen-inputs" / active)
        if analysis["baseline_sha256"] != calllog.sha256_of(ROOT / frozen_baseline):
            raise ValueError("Residual experiments match neither the active nor the preserved historical baseline")
        analysis["baseline_plan"] = frozen_baseline
        analysis["baseline_status"] = "historical before #i134; not the active shown plan"
        analysis_path.write_text(json.dumps(analysis, indent=2) + "\n")


if __name__ == "__main__":
    main()
