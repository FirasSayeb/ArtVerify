
import os
import random
import shutil
from pathlib import Path

import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)

# ============================================================
# 1. CONFIGURATION
# ============================================================

SEED = 42

random.seed(SEED)
np.random.seed(SEED)
tf.random.set_seed(SEED)

DATASET_DIR = Path("art_dataset_split")

OUTPUT_DIR = Path("models/artverify_mobilenet_v2")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

BEST_MODEL_PATH = OUTPUT_DIR / "best_model.keras"
FINAL_MODEL_PATH = OUTPUT_DIR / "final_model.keras"

IMG_SIZE = 224
BATCH_SIZE = 32

PHASE1_EPOCHS = 10
PHASE2_EPOCHS = 10

INITIAL_LR = 0.0001
FINE_TUNE_LR = 0.00001

CLASSES = ["fake", "real"]

print("=" * 60)
print("ARTVERIFY - MOBILENETV2 TRAINING")
print("=" * 60)

print("TensorFlow:", tf.__version__)
print("GPUs:", tf.config.list_physical_devices("GPU"))


# ============================================================
# 2. VERIFY DATASET
# ============================================================

def get_image_paths(split):
    paths = []
    labels = []

    for label_index, class_name in enumerate(CLASSES):

        folder = DATASET_DIR / split / class_name

        if not folder.exists():
            raise FileNotFoundError(
                f"Missing dataset folder: {folder}"
            )

        files = [
            p for p in folder.iterdir()
            if p.suffix.lower() in [
                ".jpg", ".jpeg", ".png", ".webp"
            ]
        ]

        for file in files:
            paths.append(str(file))
            labels.append(label_index)

    return np.array(paths), np.array(
        labels, dtype=np.float32
    ).reshape(-1, 1)


train_paths, train_labels = get_image_paths("train")
val_paths, val_labels = get_image_paths("validation")
test_paths, test_labels = get_image_paths("test")

print("\n========== DATASET COUNTS ==========")

for name, labels in [
    ("Training", train_labels),
    ("Validation", val_labels),
    ("Testing", test_labels)
]:
    print(
        f"{name}: {len(labels)} "
        f"(Fake: {np.sum(labels == 0)}, "
        f"Real: {np.sum(labels == 1)})"
    )

if len(train_paths) == 0 or len(val_paths) == 0:
    raise ValueError("Training or validation dataset is empty.")

if len(test_paths) == 0:
    raise ValueError("Test dataset is empty.")


# ============================================================
# 3. IMAGE LOADING AND PREPROCESSING
# ============================================================

def load_image(path, label):

    image_data = tf.io.read_file(path)

    image = tf.io.decode_image(
        image_data,
        channels=3,
        expand_animations=False
    )

    image.set_shape([None, None, 3])

    # Preserve aspect ratio and pad to square.
    image = tf.image.resize_with_pad(
        image,
        IMG_SIZE,
        IMG_SIZE,
        antialias=True
    )

    image = tf.cast(image, tf.float32)

    return image, label


def create_dataset(paths, labels, training=False):

    dataset = tf.data.Dataset.from_tensor_slices(
        (paths, labels)
    )

    if training:
        dataset = dataset.shuffle(
            buffer_size=len(paths),
            seed=SEED,
            reshuffle_each_iteration=True
        )

    dataset = dataset.map(
        load_image,
        num_parallel_calls=tf.data.AUTOTUNE
    )

    dataset = dataset.batch(BATCH_SIZE)

    dataset = dataset.prefetch(
        tf.data.AUTOTUNE
    )

    return dataset


train_ds = create_dataset(
    train_paths, train_labels, training=True
)

val_ds = create_dataset(
    val_paths, val_labels
)

test_ds = create_dataset(
    test_paths, test_labels
)

print("\nImage preprocessing completed.")


# ============================================================
# 4. DATA AUGMENTATION
# ============================================================

data_augmentation = tf.keras.Sequential(
    [
        tf.keras.layers.RandomFlip("horizontal"),
        tf.keras.layers.RandomRotation(0.05),
        tf.keras.layers.RandomZoom(0.10),
        tf.keras.layers.RandomContrast(0.10)
    ],
    name="data_augmentation"
)


# ============================================================
# 5. BUILD MOBILENETV2 MODEL
# ============================================================

base_model = tf.keras.applications.MobileNetV2(
    input_shape=(IMG_SIZE, IMG_SIZE, 3),
    include_top=False,
    weights="imagenet"
)

base_model.trainable = False

inputs = tf.keras.Input(
    shape=(IMG_SIZE, IMG_SIZE, 3)
)

x = data_augmentation(inputs)

# MobileNetV2 preprocessing: [0, 255] -> [-1, 1]
x = tf.keras.layers.Rescaling(
    scale=1.0 / 127.5,
    offset=-1
)(x)

x = base_model(
    x,
    training=False
)

x = tf.keras.layers.GlobalAveragePooling2D()(x)

x = tf.keras.layers.Dropout(0.3)(x)

outputs = tf.keras.layers.Dense(
    1,
    activation="sigmoid",
    name="authenticity"
)(x)

model = tf.keras.Model(
    inputs=inputs,
    outputs=outputs,
    name="ArtVerify_MobileNetV2"
)

model.summary()


# ============================================================
# 6. COMPILE MODEL
# ============================================================

def compile_model(learning_rate):

    model.compile(
        optimizer=tf.keras.optimizers.Adam(
            learning_rate=learning_rate
        ),

        loss="binary_crossentropy",

        metrics=[
            tf.keras.metrics.BinaryAccuracy(
                name="accuracy"
            ),
            tf.keras.metrics.Precision(
                name="precision"
            ),
            tf.keras.metrics.Recall(
                name="recall"
            ),
            tf.keras.metrics.AUC(
                name="auc"
            )
        ]
    )


compile_model(INITIAL_LR)


# ============================================================
# 7. CALLBACKS
# ============================================================

def create_callbacks(checkpoint_path):

    return [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(checkpoint_path),
            monitor="val_loss",
            save_best_only=True,
            mode="min",
            verbose=1
        ),

        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=5,
            restore_best_weights=True,
            mode="min",
            verbose=1
        ),

        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.2,
            patience=2,
            min_lr=0.000001,
            verbose=1
        )
    ]


# ============================================================
# 8. PHASE 1 - FEATURE EXTRACTION
# ============================================================

print("\n" + "=" * 60)
print("PHASE 1 - TRAINING CLASSIFICATION HEAD")
print("=" * 60)

phase1_path = OUTPUT_DIR / "phase1_best.keras"

history1 = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=PHASE1_EPOCHS,
    callbacks=create_callbacks(phase1_path),
    verbose=1
)


# ============================================================
# 9. PHASE 2 - FINE-TUNING
# ============================================================

print("\n" + "=" * 60)
print("PHASE 2 - FINE-TUNING MOBILENETV2")
print("=" * 60)

base_model.trainable = True

# Unfreeze only the last 30 layers.
for layer in base_model.layers[:-30]:
    layer.trainable = False

# Keep Batch Normalization layers frozen.
for layer in base_model.layers:
    if isinstance(
        layer,
        tf.keras.layers.BatchNormalization
    ):
        layer.trainable = False

compile_model(FINE_TUNE_LR)

phase2_path = OUTPUT_DIR / "phase2_best.keras"

history2 = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=PHASE2_EPOCHS,
    callbacks=create_callbacks(phase2_path),
    verbose=1
)


# ============================================================
# 10. SELECT BEST CHECKPOINT
# ============================================================

phase1_best_loss = min(
    history1.history["val_loss"]
)

phase2_best_loss = min(
    history2.history["val_loss"]
)

if phase1_best_loss <= phase2_best_loss:
    selected_path = phase1_path
    selected_phase = "Phase 1"
else:
    selected_path = phase2_path
    selected_phase = "Phase 2"

shutil.copy2(
    selected_path,
    BEST_MODEL_PATH
)

print("\nSelected checkpoint:", selected_phase)
print("Best validation loss:", min(
    phase1_best_loss,
    phase2_best_loss
))

# Load the selected best checkpoint.
model = tf.keras.models.load_model(
    BEST_MODEL_PATH
)

# Save a separate final copy.
model.save(FINAL_MODEL_PATH)

# Remove temporary checkpoints.
for path in [phase1_path, phase2_path]:
    if path.exists():
        path.unlink()


# ============================================================
# 11. TRAINING HISTORY GRAPH
# ============================================================

def combine_history(key):

    phase1_values = history1.history[key]
    phase2_values = history2.history[key]

    return phase1_values + phase2_values


train_accuracy = combine_history("accuracy")
val_accuracy = combine_history("val_accuracy")

train_loss = combine_history("loss")
val_loss = combine_history("val_loss")

epochs_range = range(1, len(train_accuracy) + 1)

phase_boundary = len(history1.history["loss"])

plt.figure(figsize=(14, 5))

plt.subplot(1, 2, 1)

plt.plot(
    epochs_range,
    train_accuracy,
    label="Training Accuracy"
)

plt.plot(
    epochs_range,
    val_accuracy,
    label="Validation Accuracy"
)

plt.axvline(
    phase_boundary,
    linestyle="--",
    label="Fine-tuning starts"
)

plt.title("ArtVerify - Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend()
plt.grid(True)

plt.subplot(1, 2, 2)

plt.plot(
    epochs_range,
    train_loss,
    label="Training Loss"
)

plt.plot(
    epochs_range,
    val_loss,
    label="Validation Loss"
)

plt.axvline(
    phase_boundary,
    linestyle="--",
    label="Fine-tuning starts"
)

plt.title("ArtVerify - Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.legend()
plt.grid(True)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "training_history.png",
    dpi=300
)

plt.close()


# ============================================================
# 12. FINAL TEST EVALUATION
# ============================================================

print("\n" + "=" * 60)
print("FINAL TEST EVALUATION")
print("=" * 60)

test_results = model.evaluate(
    test_ds,
    verbose=1,
    return_dict=True
)

print("\n========== TEST METRICS ==========")

for metric, value in test_results.items():
    print(f"{metric}: {value:.4f}")


# ============================================================
# 13. PREDICTIONS
# ============================================================

predictions = model.predict(
    test_ds,
    verbose=1
)

predicted_labels = (
    predictions.ravel() >= 0.5
).astype(int)

true_labels = np.concatenate(
    [labels.numpy() for _, labels in test_ds]
).ravel().astype(int)


# ============================================================
# 14. CLASSIFICATION REPORT
# ============================================================

report = classification_report(
    true_labels,
    predicted_labels,
    labels=[0, 1],
    target_names=["Fake", "Real"],
    digits=4,
    zero_division=0
)

print("\n========== CLASSIFICATION REPORT ==========")
print(report)

with open(
    OUTPUT_DIR / "classification_report.txt",
    "w",
    encoding="utf-8"
) as file:
    file.write(report)


# ============================================================
# 15. CONFUSION MATRIX
# ============================================================

cm = confusion_matrix(
    true_labels,
    predicted_labels,
    labels=[0, 1]
)

print("\n========== CONFUSION MATRIX ==========")
print(cm)

disp = ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=["Fake", "Real"]
)

fig, ax = plt.subplots(figsize=(7, 6))

disp.plot(
    ax=ax,
    cmap="Blues",
    values_format="d"
)

plt.title("ArtVerify - Confusion Matrix")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "confusion_matrix.png",
    dpi=300
)

plt.close()


# ============================================================
# 16. ADDITIONAL METRICS
# ============================================================

accuracy = accuracy_score(
    true_labels,
    predicted_labels
)

precision = precision_score(
    true_labels,
    predicted_labels,
    zero_division=0
)

recall = recall_score(
    true_labels,
    predicted_labels,
    zero_division=0
)

f1 = f1_score(
    true_labels,
    predicted_labels,
    zero_division=0
)

results_text = f"""
ARTVERIFY - MOBILENETV2 RESULTS
================================

Architecture: MobileNetV2
Input size: {IMG_SIZE}x{IMG_SIZE}
Batch size: {BATCH_SIZE}

Training images: {len(train_paths)}
Validation images: {len(val_paths)}
Testing images: {len(test_paths)}

Selected checkpoint: {selected_phase}

TEST RESULTS
------------

Accuracy:  {accuracy:.4f}
Precision: {precision:.4f}
Recall:    {recall:.4f}
F1-score:  {f1:.4f}

Test Loss: {test_results['loss']:.4f}

CONFUSION MATRIX
----------------

{cm}

CLASSIFICATION REPORT
---------------------

{report}
"""

with open(
    OUTPUT_DIR / "training_results.txt",
    "w",
    encoding="utf-8"
) as file:
    file.write(results_text)

print(results_text)


# ============================================================
# 17. FINISHED
# ============================================================

print("\n" + "=" * 60)
print("ARTVERIFY TRAINING COMPLETED!")
print("=" * 60)

print("\nSaved files:")

for file in sorted(OUTPUT_DIR.iterdir()):
    if file.is_file():
        print(
            f"{file.name} - "
            f"{file.stat().st_size / (1024 * 1024):.2f} MB"
        )

print("\nOutput directory:")
print(OUTPUT_DIR.resolve())
