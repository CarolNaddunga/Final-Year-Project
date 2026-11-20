"""Render the saved ATRDF confusion matrix as a browser-readable SVG."""
import json
from pathlib import Path

folder = Path(__file__).resolve().parents[1] / "results/atrdf_supplement"
result = json.loads((folder / "summary.json").read_text())
matrix = result["confusion_matrix"]
parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="370" viewBox="0 0 640 370"><title>RF-Current predictions on the ATRDF holdout</title><rect width="640" height="370" fill="white"/><g font-family="sans-serif" fill="#173044">']
def label(x, y, message, size=16):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}">{message}</text>')

label(28, 42, "RF-Current on ATRDF", 28)
label(28, 72, f'{result["heldout_records"]:,} held-out requests')
for j, name in enumerate(["Predicted benign", "Predicted attack"]):
    label(190 + 210*j, 118, name)
for i, name in enumerate(["Actual benign", "Actual attack"]):
    label(28, 174 + 80*i, name)
    for j, value in enumerate(matrix[i]):
        x, y = 182 + 210*j, 134 + 80*i
        color = "#ccebe1" if i == j else "#f9dec9"
        parts.append(f'<rect x="{x}" y="{y}" width="198" height="70" fill="{color}"/>')
        label(x + 20, y + 44, f"{value:,}", 27)
label(28, 337, f'Precision {result["precision"]:.1%}     Recall {result["recall"]:.1%}     F1 {result["f1"]:.1%}')
output = folder / "confusion_matrix.svg"
output.write_text("".join(parts) + "</g></svg>")
print(output)
