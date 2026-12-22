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
print(f"data: map sync, {len(new.keys() - old.keys())} new markers, {len(old.keys() - new.keys())} gone, {changed} corrected")
