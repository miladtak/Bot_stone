import logging
import os
from pathlib import Path

from omegaconf import OmegaConf
from telegram.ext import CommandHandler, Filters, MessageHandler, Updater

from .models.predict import get_prediction, get_run_data, load_model

logger = logging.getLogger(__name__)
CLASS_NAMES = [
    "بازالت",
    "زغال‌سنگ",
    "گرانیت",
    "سنگ آهک",
    "مرمر",
    "کوارتزیت",
    "ماسه‌سنگ",
]


def start(update, context):
    name = update.effective_user.first_name or "دوست"
    update.message.reply_text(
        f"سلام {name}! خوش آمدید.\n\n"
        "من ربات تشخیص نوع سنگ هستم. عکس یک سنگ را بفرستید تا نوع آن را تشخیص بدهم.\n"
        "سنگ‌های قابل تشخیص: " + "، ".join(CLASS_NAMES)
    )


def help(update, context):
    update.message.reply_text(
        "/start - شروع کار با ربات\n"
        "/help - نمایش راهنما\n"
        "/model - نمایش اطلاعات مدل\n\n"
        "برای تشخیص نوع سنگ، یک عکس واضح از آن ارسال کنید."
    )


def model_details(update, context):
    update.message.reply_text(
        "این مدل با استفاده از یادگیری ماشین، عکس سنگ را در یکی از هفت گروه زیر "
        "دسته‌بندی می‌کند. نتیجه تخمینی است و جای نظر کارشناس زمین‌شناسی را نمی‌گیرد.\n\n"
        + "، ".join(CLASS_NAMES)
    )


def handle_message(update, context):
    update.message.reply_text(
        "لطفاً عکس یک سنگ را بفرستید.\nبرای راهنمایی بیشتر /help را ارسال کنید."
    )


def handle_photo(update, context):
    model = context.bot_data["model"]
    if model is None:
        update.message.reply_text(
            "ربات آنلاین است، اما مدل تشخیص سنگ در دسترس نیست؛ "
            "فعلاً دستورهای /start و /help را می‌توانید آزمایش کنید."
        )
        return

    telegram_file = context.bot.get_file(update.message.photo[-1].file_id)
    config = context.bot_data["config"]
    update.message.reply_text(
        get_prediction(telegram_file, config, CLASS_NAMES, model=model)
    )


def handle_error(update, context):
    error = context.error
    logger.error(
        "خطا هنگام پردازش پیام تلگرام",
        exc_info=(type(error), error, error.__traceback__) if error else None,
    )
    if update and update.effective_message:
        update.effective_message.reply_text(
            "در پردازش درخواست مشکلی پیش آمد. لطفاً کمی بعد دوباره تلاش کنید."
        )


def deploy_bot():
    logging.basicConfig(level=logging.INFO)
    token = os.environ.get("TELEGRAM_TOKEN")
    if not token:
        raise RuntimeError(
            "متغیر محیطی TELEGRAM_TOKEN تنظیم نشده است؛ آن را در تنظیمات میزبان وارد کنید."
        )

    config_path = Path(__file__).resolve().parent / "configs" / "config.yaml"
    config = OmegaConf.load(config_path)
    model = None

    if os.environ.get("BOT_TEST_MODE") == "1":
        logger.warning("اجرای آزمایشی: مدل تشخیص سنگ بارگذاری نمی‌شود.")
    else:
        try:
            get_run_data()
            model = load_model(config)
        except Exception:
            logger.exception(
                "مدل تشخیص سنگ بارگذاری نشد؛ ربات با فرمان‌های متنی ادامه می‌دهد."
            )

    updater = Updater(token, use_context=True)
    dp = updater.dispatcher
    dp.bot_data["config"] = config
    dp.bot_data["model"] = model
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("help", help))
    dp.add_handler(CommandHandler("model", model_details))
    dp.add_handler(MessageHandler(Filters.text, handle_message))
    dp.add_handler(MessageHandler(Filters.photo, handle_photo))
    dp.add_error_handler(handle_error)

    identity = updater.bot.get_me()
    updater.start_polling()
    logger.warning("ربات تلگرام فعال شد: @%s", identity.username or identity.id)
    updater.idle()
