import os
from pathlib import Path

root = Path("c:/Users/karthik/Desktop/Ai vs Expectation")
for p in root.glob("frontend/src/**/*"):
    if p.is_file() and p.suffix in [".js", ".jsx", ".css", ".html"]:
        try:
            content = p.read_text(encoding="utf-8")
            if "MentorChat" in content:
                print(f"MentorChat found in: {p.relative_to(root)}")
            if "AIMentor" in content:
                print(f"AIMentor found in: {p.relative_to(root)}")
        except Exception as e:
            pass
