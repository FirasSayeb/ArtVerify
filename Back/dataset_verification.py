
import os
import hashlib
from collections import Counter
from PIL import Image

DATASET_PATH = "datasets"

extensions = (".jpg", ".jpeg", ".png", ".webp")

def analyze_folder(folder):
    images = []
    resolutions = Counter()
    hashes = {}
    corrupted = []

    for root, _, files in os.walk(folder):
        for filename in files:
            if not filename.lower().endswith(extensions):
                continue

            path = os.path.join(root, filename)

            try:
                with Image.open(path) as img:
                    img.verify()

                with Image.open(path) as img:
                    resolutions[img.size] += 1

                with open(path, "rb") as f:
                    digest = hashlib.sha256(f.read()).hexdigest()

                hashes.setdefault(digest, []).append(path)
                images.append(path)

            except Exception:
                corrupted.append(path)

    return images, resolutions, hashes, corrupted


all_hashes = {}

for split in ["training_set", "test_set"]:
    print(f"\n========== {split.upper()} ==========")

    for label in ["fake", "real"]:
        folder = os.path.join(DATASET_PATH, split, label)

        images, resolutions, hashes, corrupted = analyze_folder(folder)

        all_hashes[(split, label)] = hashes

        print(f"\n{label.upper()}")
        print("Valid images:", len(images))
        print("Corrupted images:", len(corrupted))

        print("\nTop resolutions:")
        for resolution, count in resolutions.most_common(10):
            print(resolution, ":", count)

        duplicates = sum(
            len(paths) - 1
            for paths in hashes.values()
            if len(paths) > 1
        )

        print("Duplicate files:", duplicates)

        if corrupted:
            print("Corrupted examples:", corrupted[:5])


print("\n========== CROSS-SPLIT DUPLICATES ==========")

for label in ["fake", "real"]:
    train_hashes = set(all_hashes[("training_set", label)])
    test_hashes = set(all_hashes[("test_set", label)])

    common = train_hashes.intersection(test_hashes)

    print(f"{label.upper()}: {len(common)} matching images")

print("\nAnalysis completed.")
