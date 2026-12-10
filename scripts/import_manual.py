import argparse
import hashlib
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT.parent / "manual-annotation" / "manual.jsonl")
    parser.add_argument("--destination", type=Path, default=ROOT / "data" / "submission" / "manual.jsonl")
    args = parser.parse_args()
    source = args.source.resolve()
    destination = args.destination.resolve()
    if destination.exists() and destination.read_text(encoding="utf-8").strip():
        raise FileExistsError(f"Refusing to replace nonempty manual annotations: {destination}")
    subprocess.run([sys.executable, str(source.parent / "validate.py")], cwd=source.parent, check=True)
    content = source.read_bytes()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)
    print(f"Imported validated copy: {source} -> {destination}")
    print(f"SHA-256: {hashlib.sha256(content).hexdigest()}")


if __name__ == "__main__":
    main()
