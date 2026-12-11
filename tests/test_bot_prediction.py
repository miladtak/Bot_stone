from types import SimpleNamespace

import numpy as np

from rocks_classifier.models import predict


def test_prediction_uses_loaded_model_and_returns_persian(monkeypatch):
    class Model:
        def predict(self, images, batch_size):
            assert images.shape == (1, 2, 2, 3)
            assert batch_size == 1
            return np.array([[0.05, 0.1, 0.7, 0.05, 0.03, 0.04, 0.03]])

    monkeypatch.setattr(
        predict, "preprocess_image", lambda file, image_size: np.zeros((2, 2, 3))
    )

    def fail_if_model_reloaded(config):
        raise AssertionError("The already-loaded model should be reused.")

    monkeypatch.setattr(predict, "load_model", fail_if_model_reloaded)

    result = predict.get_prediction(
        file=object(),
        cfg=SimpleNamespace(image_size=2),
        class_names=[
            "بازالت",
            "زغال‌سنگ",
            "گرانیت",
            "سنگ آهک",
            "مرمر",
            "کوارتزیت",
            "ماسه‌سنگ",
        ],
        model=Model(),
    )

    assert "گرانیت" in result
    assert "اطمینان" in result
