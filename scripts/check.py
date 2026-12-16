"""Check tracked sources without running firmware or device operations."""
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.check_output(args, cwd=root)


def main():
    files = {root / name.decode() for name in run("git", "ls-files", "-z").split(b"\0") if name}
    for path in sorted(files):
        if path.suffix == ".py":
            compile(path.read_bytes(), str(path), "exec")
        elif path.suffix == ".sh":
            run("bash", "-n", str(path))
        elif path.name == "update-binary":
            run("sh", "-n", str(path))
        elif path.suffix == ".xml":
            ET.parse(path)
        elif path.suffix == ".md":
            for link in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                url = urlsplit(link)
                if url.scheme or not url.path:
                    continue
                target = (path.parent / unquote(url.path)).resolve()
                if target not in files and not any(f.is_relative_to(target) for f in files):
                    raise ValueError(f"{path}: missing target {link}")
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "qa",
                    "-p", "test_*.py"], cwd=root, check=True)
    print(f"Checked {len(files)} tracked paths")


if __name__ == "__main__":
    main()
