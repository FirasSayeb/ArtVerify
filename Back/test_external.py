
import os
import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt

from pathlib import Path
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay,
    accuracy_score
)

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = BASE_DIR / "dataset_split"
MODEL_PATH = BASE_DIR / "models" / "artverify_mobilenetv2.keras"
OUTPUT_DIR = BASE_DIR / "models"

IMG_SIZE = (224, 224)
BATCH_SIZE = 32

CLASS_NAMES = ["ai_generated", "original"]

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 1. LOAD TEST DATASET
# ==========================================

print("\nLoading test dataset...")

raw_test_ds = tf.keras.utils.image_dataset_from_directory(
    DATASET_DIR / "test",
    labels="inferred",
    label_mode="binary",
    class_names=CLASS_NAMES,
    image_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    shuffle=False
)

# IMPORTANT:
# Save paths before preprocessing and prefetching.
all_paths = raw_test_ds.file_paths

print(f"Test images: {len(all_paths)}")


# ==========================================
# 2. PREPROCESS TEST DATA
# ==========================================

print("\nPreprocessing test images...")

preprocess = tf.keras.applications.mobilenet_v2.preprocess_input

test_ds = raw_test_ds.map(
    lambda images, labels: (preprocess(images), labels),
    num_parallel_calls=tf.data.AUTOTUNE
).prefetch(tf.data.AUTOTUNE)


# ==========================================
# 3. LOAD TRAINED MODEL
# ==========================================

print("\nLoading trained model...")

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

model = tf.keras.models.load_model(MODEL_PATH)

model.summary()


# ==========================================
# 4. GENERATE PREDICTIONS
# ==========================================

print("\nGenerating predictions...")

y_true = np.concatenate([
    labels.numpy().ravel()
    for _, labels in test_ds
]).astype(int)

y_prob = model.predict(test_ds, verbose=1).ravel()

# Sigmoid output:
# >= 0.5 = original (class 1)
# < 0.5 = ai_generated (class 0)

y_pred = (y_prob >= 0.5).astype(int)


# ==========================================
# 5. CLASSIFICATION REPORT
# ==========================================

print("\n========== CLASSIFICATION REPORT ==========")

report = classification_report(
    y_true,
    y_pred,
    labels=[0, 1],
    target_names=CLASS_NAMES,
    digits=4,
    zero_division=0
)

print(report)

accuracy = accuracy_score(y_true, y_pred)

print(f"\nOverall accuracy: {accuracy * 100:.2f}%")


# ==========================================
# 6. CONFUSION MATRIX
# ==========================================

print("\n========== CONFUSION MATRIX ==========")

cm = confusion_matrix(y_true, y_pred, labels=[0, 1])

print(cm)

disp = ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=CLASS_NAMES
)

fig, ax = plt.subplots(figsize=(7, 6))

disp.plot(
    cmap="Blues",
    values_format="d",
    ax=ax
)

plt.title("ArtVerify - Confusion Matrix")
plt.tight_layout()

cm_path = OUTPUT_DIR / "confusion_matrix.png"

plt.savefig(cm_path, dpi=300)
plt.show()
plt.close()

print(f"\nConfusion matrix saved to: {cm_path}")


# ==========================================
# 7. FIND MISCLASSIFIED IMAGES
# ==========================================

print("\n========== MISCLASSIFIED IMAGES ==========")

wrong_indices = np.where(y_true != y_pred)[0]

print(f"Total misclassified images: {len(wrong_indices)}")

if len(wrong_indices) == 0:
    print("No misclassified images!")
else:
    print("\nShowing up to 20 misclassified images:\n")

    for index in wrong_indices[:20]:

        image_path = all_paths[index]

        true_label = CLASS_NAMES[y_true[index]]
        predicted_label = CLASS_NAMES[y_pred[index]]

        confidence = (
            y_prob[index]
            if y_pred[index] == 1
            else 1 - y_prob[index]
        )

        print("------------------------------------------")
        print(f"Image: {os.path.basename(image_path)}")
        print(f"True label: {true_label}")
        print(f"Predicted label: {predicted_label}")
        print(f"Prediction confidence: {confidence * 100:.2f}%")
        print(f"Full path: {image_path}")


# ==========================================
# 8. SAVE MISCLASSIFICATION REPORT
# ==========================================

report_path = OUTPUT_DIR / "misclassified_images.txt"

with open(report_path, "w", encoding="utf-8") as file:

    file.write("ARTVERIFY - MISCLASSIFIED IMAGES\n")
    file.write("================================\n\n")

    file.write(f"Total test images: {len(y_true)}\n")
    file.write(f"Correct predictions: {np.sum(y_true == y_pred)}\n")
    file.write(f"Incorrect predictions: {len(wrong_indices)}\n")
    file.write(f"Accuracy: {accuracy * 100:.2f}%\n\n")

    for index in wrong_indices:

        file.write("------------------------------------------\n")
        file.write(f"Image: {all_paths[index]}\n")
        file.write(f"True label: {CLASS_NAMES[y_true[index]]}\n")
        file.write(f"Predicted label: {CLASS_NAMES[y_pred[index]]}\n")
        file.write(f"AI probability: {y_prob[index]:.6f}\n\n")

print(f"Misclassification report saved to: {report_path}")


# ==========================================
# 9. FINAL SUMMARY
# ==========================================

print("\n========== EVALUATION COMPLETED ==========")

print(f"Test images: {len(y_true)}")
print(f"Accuracy: {accuracy * 100:.2f}%")
print(f"Correct predictions: {np.sum(y_true == y_pred)}")
print(f"Incorrect predictions: {len(wrong_indices)}")

print("\nGenerated files:")
print(f"- {cm_path}")
print(f"- {report_path}")
