"""One line about what a map sync changed, compared with the last commit; the workflow uses it as commit message."""
import json
import pathlib
import subprocess


def markers(read):
    files = [f for f in json.loads(read("data/manifest.json"))["files"] if f.startswith("map/") and f != "map/index.json"]
    return {p["id"]: p for f in files for l in json.loads(read(f"data/{f}"))["layers"] for p in l["points"] if "id" in p}


old = markers(lambda f: subprocess.run(["git", "show", f"HEAD:{f}"], capture_output=True, check=True).stdout)
new = markers(lambda f: pathlib.Path(f).read_bytes())
changed = sum(old[i] != new[i] for i in old.keys() & new.keys())
before = json.loads(subprocess.run(["git", "show", "HEAD:data/glitches.json"], capture_output=True, check=True).stdout)["glitches"]
after = json.loads(pathlib.Path("data/glitches.json").read_text(encoding="utf-8"))["glitches"]
reports = len({r["id"] for r in after} - {r["id"] for r in before})
prior = {r["id"]: r for r in before}
updated = sum(r["id"] in prior and prior[r["id"]] != r for r in after)
print(f"data: {reports} new reports, {updated} updated, {len(new.keys() - old.keys())} new markers, {len(old.keys() - new.keys())} gone, {changed} corrected")
