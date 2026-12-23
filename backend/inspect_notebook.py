import json
from pathlib import Path

notebook_path = Path("../InspectRank/1st-step.ipynb")

with open(notebook_path, "r", encoding="utf-8") as file:
    notebook = json.load(file)

for i, cell in enumerate(notebook["cells"]):

    if cell["cell_type"] != "code":
        continue

    if i <= 20 or i in [22, 25, 28, 31, 33, 38, 43, 48, 50]:
        print("\n" + "=" * 70)
        print("CELL:", i)
        print("=" * 70)
        print("".join(cell["source"]))