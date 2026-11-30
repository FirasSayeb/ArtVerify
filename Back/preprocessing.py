
import os
import numpy as np
from PIL import Image
from collections import defaultdict

DATASET = "datasets/training_set"

for label in ["fake", "real"]:
    folder = os.path.join(DATASET, label)

    brightness = []
    contrast = []
    saturation = []
    ratios = []

    for filename in os.listdir(folder):
        path = os.path.join(folder, filename)

        try:
            img = Image.open(path).convert("RGB")
            img = img.resize((224, 224))

            arr = np.array(img).astype(np.float32) / 255.0

            brightness.append(arr.mean())
            contrast.append(arr.std())

            hsv = np.array(img.convert("HSV")).astype(np.float32)
            saturation.append(hsv[:, :, 1].mean() / 255.0)

            width, height = Image.open(path).size
            ratios.append(width / height)

        except Exception:
            continue

    print(f"\n========== {label.upper()} ==========")
    print("Images analyzed:", len(brightness))
    print(f"Average brightness: {np.mean(brightness):.4f}")
    print(f"Average contrast:   {np.mean(contrast):.4f}")
    print(f"Average saturation: {np.mean(saturation):.4f}")
    print(f"Average aspect ratio: {np.mean(ratios):.4f}")

print("\nComparison completed.")
