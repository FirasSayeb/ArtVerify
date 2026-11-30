
import os
import random
import shutil
from pathlib import Path

random.seed(42)

SOURCE = Path("datasets")
DESTINATION = Path("art_dataset_split")

if DESTINATION.exists():
    raise FileExistsError(
        f"{DESTINATION} already exists. Rename or remove it before running."
    )

classes = ["fake", "real"]

for split in ["train", "validation", "test"]:
    for label in classes:
        (DESTINATION / split / label).mkdir(
            parents=True,
            exist_ok=True
        )

extensions = {".jpg", ".jpeg", ".png", ".webp"}

# Split the original training images
for label in classes:
    folder = SOURCE / "training_set" / label

    images = [
        p for p in folder.iterdir()
        if p.suffix.lower() in extensions
    ]

    random.shuffle(images)

    validation_count = round(len(images) * 0.15)

    validation_images = images[:validation_count]
    training_images = images[validation_count:]

    for image in training_images:
        shutil.copy2(
            image,
            DESTINATION / "train" / label / image.name
        )

    for image in validation_images:
        shutil.copy2(
            image,
            DESTINATION / "validation" / label / image.name
        )

    print(f"\n{label.upper()}")
    print("Training:", len(training_images))
    print("Validation:", len(validation_images))

# Copy the original test images without changing them
for label in classes:
    folder = SOURCE / "test_set" / label

    images = [
        p for p in folder.iterdir()
        if p.suffix.lower() in extensions
    ]

    for image in images:
        shutil.copy2(
            image,
            DESTINATION / "test" / label / image.name
        )

    print(f"Test {label}: {len(images)}")

print("\n========== FINAL DATASET ==========")

for split in ["train", "validation", "test"]:
    total = sum(
        len([
            p for p in (DESTINATION / split / label).iterdir()
            if p.is_file()
        ])
        for label in classes
    )

    print(f"{split}: {total}")

print("\nDataset preparation completed!")
