from io import BytesIO
from types import SimpleNamespace

import numpy as np

from rocks_classifier.models import predict


def test_photo_handler_explains_when_model_is_unavailable():
    from rocks_classifier import bot

    replies = []
    update = SimpleNamespace(message=SimpleNamespace(reply_text=replies.append))
    context = SimpleNamespace(bot_data={"model": None})

    bot.handle_photo(update, context)

    assert "مدل تشخیص سنگ در دسترس نیست" in replies[0]


def test_model_download_uses_fallback_without_wandb_credentials(monkeypatch, tmp_path):
    module_path = tmp_path / "package" / "models" / "predict.py"
    monkeypatch.setattr(predict, "__file__", str(module_path))
    monkeypatch.delenv("WANDB_API_KEY", raising=False)
    downloads = []

    def download_fallback(path):
        downloads.append(path)

    def fail_if_wandb_used():
        raise AssertionError("W&B should not be used without its API key.")

    monkeypatch.setattr(predict, "_download_fallback_model", download_fallback)
    monkeypatch.setattr(predict.wandb, "Api", fail_if_wandb_used)

    predict.get_run_data()

    assert downloads == [tmp_path / "model.h5"]


def test_fallback_model_download_writes_model_file(monkeypatch, tmp_path):
    monkeypatch.setattr(
        predict.urllib.request,
        "urlopen",
        lambda url, timeout: BytesIO(b"\x89HDF\r\n\x1a\nmodel-data"),
    )
    model_path = tmp_path / "model.h5"

    predict._download_fallback_model(model_path)

    assert model_path.read_bytes() == b"\x89HDF\r\n\x1a\nmodel-data"
    assert not (tmp_path / "model.h5.download").exists()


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
