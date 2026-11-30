
import os
import csv
from collections import defaultdict
from PIL import Image
import imagehash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, "dataset")

SPLITS = ["train", "validation", "test"]
CLASSES = ["original", "ai_generated", "edited"]

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

# Store images by perceptual hash
hash_groups = defaultdict(list)

print("Starting duplicate analysis...")

for split in SPLITS:
    for category in CLASSES:

        folder = os.path.join(DATASET_DIR, split, category)

        if not os.path.isdir(folder):
            continue

        for filename in os.listdir(folder):

            if not filename.lower().endswith(IMAGE_EXTENSIONS):
                continue

            path = os.path.join(folder, filename)

            try:
                with Image.open(path) as img:
                    phash = imagehash.phash(img.convert("RGB"))

                hash_groups[str(phash)].append({
                    "split": split,
                    "category": category,
                    "filename": filename,
                    "path": path
                })

            except Exception as error:
                print(f"Error reading {path}: {error}")


# Export exact pHash matches
report_path = os.path.join(BASE_DIR, "duplicate_report.csv")

duplicate_groups = [
    images for images in hash_groups.values()
    if len(images) > 1
]

with open(report_path, "w", newline="", encoding="utf-8") as file:

    writer = csv.writer(file)

    writer.writerow([
        "Group",
        "Split",
        "Category",
        "Filename",
        "Path"
    ])

    for group_number, group in enumerate(duplicate_groups, start=1):

        for image in group:
            writer.writerow([
                group_number,
                image["split"],
                image["category"],
                image["filename"],
                image["path"]
            ])


print("\n========== RESULTS ==========")
print(f"Images scanned: {sum(map(len, hash_groups.values()))}")
print(f"Duplicate groups: {len(duplicate_groups)}")
print(f"Report saved to: {report_path}")
print("\nAnalysis completed!")
