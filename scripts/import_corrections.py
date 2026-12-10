import argparse
import hashlib
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, default=ROOT.parent / "human-correction")
    args = parser.parse_args()
    source_dir = args.source_dir.resolve()
    subprocess.run([sys.executable, str(source_dir / "validate.py")], cwd=source_dir, check=True)
    destinations = [ROOT / "data/submission/llm_corrected.jsonl", ROOT / "data/submission/agent_corrected.jsonl"]
    for destination in destinations:
        if destination.exists() and destination.read_text(encoding="utf-8").strip():
            raise FileExistsError(f"Refusing to replace nonempty corrections: {destination}")
    for method in ["llm", "agent"]:
        source = source_dir / f"{method}_corrected.jsonl"
        destination = ROOT / "data/submission" / f"{method}_corrected.jsonl"
        content = source.read_bytes()
        destination.write_bytes(content)
        print(f"Imported {method}: SHA-256 {hashlib.sha256(content).hexdigest()}")


if __name__ == "__main__":
    main()
