import os
from typing import TypedDict, cast

import cv2
import h5py
import numpy as np
from keras import Model
from keras.applications.mobilenet_v2 import preprocess_input
from keras.models import load_model
from numpy.typing import NDArray
from PIL import Image
from werkzeug.datastructures import FileStorage

IMG_SIZE = (224, 224)

# Urutan harus sama persis dengan CLASS_NAMES di notebook training,
# karena ini menentukan index -> label dari output softmax model.
CLASS_NAMES = [
    "daun_sehat",
    "bercak_daun",
    "budok_daun",
    "kuning_merah_daun",
    "mosaik_daun",
    "bukan_daun_nilam",
]
REJECT_CLASS = "bukan_daun_nilam"

MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ml", "model_final_dengan_CLAHE.h5")

class PredictionResult(TypedDict):
    label: str
    confidence: float
    is_leaf: bool
    probabilities: dict[str, float]


_model: Model | None = None


def _strip_unsupported_layer_keys(node: object) -> None:
    """Ripe .h5 disimpan oleh versi Keras yang menyertakan key config layer
    (mis. 'quantization_config') yang tidak dikenali oleh versi Keras
    terpasang saat ini. Key ini aman dibuang karena nilainya selalu None."""
    if isinstance(node, dict):
        node.pop("quantization_config", None)
        for value in node.values():
            _strip_unsupported_layer_keys(value)
    elif isinstance(node, list):
        for item in node:
            _strip_unsupported_layer_keys(item)


def _load_model_with_stripped_config(filepath: str) -> Model:
    """Replika keras.src.legacy.saving.legacy_h5_format.load_model_from_hdf5,
    dengan config layer dibersihkan dari key yang tidak dikenali versi Keras
    terpasang (lihat _strip_unsupported_layer_keys)."""
    from keras.src.legacy.saving import (
        json_utils,
        legacy_h5_format,
        saving_options,
        saving_utils,
    )
    from keras.src.saving import serialization_lib
    from keras.src.saving.saving_lib import safe_get_h5_group

    with h5py.File(filepath, "r") as f:
        model_config = f.attrs.get("model_config")
        if model_config is None:
            raise ValueError("Model H5 tidak memiliki konfigurasi model")
        if isinstance(model_config, bytes):
            model_config = model_config.decode("utf-8")
        if not isinstance(model_config, str):
            raise TypeError("Konfigurasi model H5 harus berupa teks")

        config_dict = json_utils.decode(model_config)
        _strip_unsupported_layer_keys(config_dict)

        with saving_options.keras_option_scope(use_legacy_config=True), \
                serialization_lib.SafeModeScope(True):
            model = cast(
                Model,
                saving_utils.model_from_config(config_dict, custom_objects={}),
            )
            legacy_h5_format.load_weights_from_hdf5_group(
                safe_get_h5_group(f, "model_weights"), model
            )
    return model


def get_model() -> Model:
    global _model
    model = _model
    if model is None:
        try:
            model = load_model(MODEL_PATH)
        except (TypeError, ValueError):
            model = _load_model_with_stripped_config(MODEL_PATH)
        _model = model
    return model


def apply_clahe(image: NDArray[np.generic]) -> NDArray[np.float32]:
    """Sama seperti apply_clahe() di notebook training: RGB -> LAB -> CLAHE pada channel L -> RGB."""
    image = image.astype(np.uint8)
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
    l, a, b = cv2.split(lab)

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_clahe = clahe.apply(l)

    lab_clahe = cv2.merge((l_clahe, a, b))
    return np.asarray(
        cv2.cvtColor(lab_clahe, cv2.COLOR_LAB2RGB), dtype=np.float32
    )


def preprocess_image(file_storage: FileStorage) -> NDArray[np.float32]:
    image = Image.open(file_storage.stream).convert("RGB").resize(IMG_SIZE)
    arr = apply_clahe(np.array(image))
    arr = np.asarray(preprocess_input(arr), dtype=np.float32)
    return np.asarray(np.expand_dims(arr, axis=0), dtype=np.float32)


def predict_image(file_storage: FileStorage) -> PredictionResult:
    batch = preprocess_image(file_storage)
    prediction = get_model().predict(
        batch,
        verbose=0,  # pyright: ignore[reportArgumentType] Keras menerima 0 saat runtime.
    )
    probs = np.asarray(prediction[0], dtype=np.float32)

    idx = int(np.argmax(probs))
    label = CLASS_NAMES[idx]

    return {
        "label": label,
        "confidence": float(probs[idx]),
        "is_leaf": label != REJECT_CLASS,
        "probabilities": {name: float(p) for name, p in zip(CLASS_NAMES, probs)},
    }
