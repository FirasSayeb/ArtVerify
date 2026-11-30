
from pathlib import Path
import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt
import math

BASE_DIR = Path(__file__).resolve().parent
TEST_DIR = BASE_DIR / "dataset_split" / "test"
MODEL_PATH = BASE_DIR / "models" / "artverify_mobilenetv2.keras"
OUTPUT_DIR = BASE_DIR / "models"

CLASS_NAMES = ["ai_generated", "original"]
IMG_SIZE = (224, 224)

# Load test dataset
ds = tf.keras.utils.image_dataset_from_directory(
    TEST_DIR,
    labels="inferred",
    label_mode="binary",
    class_names=CLASS_NAMES,
    image_size=IMG_SIZE,
    batch_size=32,
    shuffle=False
)

paths = ds.file_paths

images = np.concatenate([
    x.numpy().astype(np.uint8) for x, y in ds
])

y_true = np.concatenate([
    y.numpy().ravel() for x, y in ds
]).astype(int)

# Preprocess
preprocess = tf.keras.applications.mobilenet_v2.preprocess_input

test_ds = ds.map(
    lambda x, y: (preprocess(x), y)
).prefetch(tf.data.AUTOTUNE)

# Load model
model = tf.keras.models.load_model(MODEL_PATH)

# Predict
probabilities = model.predict(test_ds, verbose=1).ravel()
predictions = (probabilities >= 0.5).astype(int)

# Find AI images predicted as original
wrong = np.where(
    (y_true == 0) & (predictions == 1)
)[0]

# Sort by confidence, highest first
wrong = sorted(
    wrong,
    key=lambda i: probabilities[i],
    reverse=True
)

# Keep the 10 most confident errors
selected = wrong[:10]

print("\nTOP 10 AI IMAGES MISCLASSIFIED AS ORIGINAL")

for i in selected:
    print(
        Path(paths[i]).name,
        f"| Original confidence: {probabilities[i] * 100:.2f}%"
    )

# Generate contact sheet
columns = 2
rows = math.ceil(len(selected) / columns)

fig, axes = plt.subplots(
    rows,
    columns,
    figsize=(12, rows * 5)
)

axes = np.array(axes).reshape(-1)

for pos, i in enumerate(selected):
    axes[pos].imshow(images[i])
    axes[pos].set_title(
        f"{Path(paths[i]).name}\n"
        f"Original confidence: {probabilities[i] * 100:.2f}%",
        fontsize=10
    )
    axes[pos].axis("off")

for pos in range(len(selected), len(axes)):
    axes[pos].axis("off")

plt.suptitle("ArtVerify - Top 10 AI Classification Errors")
plt.tight_layout()

output = OUTPUT_DIR / "top_10_ai_errors.png"

plt.savefig(output, dpi=150, bbox_inches="tight")
plt.show()
plt.close()

print(f"\nSaved to: {output}")
