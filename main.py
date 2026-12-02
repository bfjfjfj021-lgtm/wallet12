  
import os  
import logging  
  
from telegram import (  
    Update,  
    InlineKeyboardButton,  
    InlineKeyboardMarkup,  
)  
from telegram.ext import (  
    Application,  
    CommandHandler,  
    CallbackQueryHandler,  
    MessageHandler,  
    ContextTypes,  
    filters,  
)  
  
# ===== НАСТРОЙКИ =====  
import os

# Считываем переменные со СТАНДАРТНЫМИ именами
bot_token = os.getenv("BOT_TOKEN")
owner_id = os.getenv("OWNER_ID")
channel_id = os.getenv("CHANNEL_ID")
channel_url = os.getenv("CHANNEL_URL")

# Проверка на заполненность
if not all([bot_token, owner_id, channel_id, channel_url]):
    missing = 
    if not bot_token: missing.append("BOT_TOKEN")
    if not owner_id: missing.append("OWNER_ID")
    if not channel_id: missing.append("CHANNEL_ID")
    if not channel_url: missing.append("CHANNEL_URL")
    raise RuntimeError(f"Заполни переменные: {', '.join(missing)}")



logging.basicConfig(level=logging.INFO)  
logger = logging.getLogger(__name__)  
  
  
# ===== ПРОВЕРКА ПОДПИСКИ =====  
  
async def is_subscribed(user_id, context):  
    try:  
        member = await context.bot.get_chat_member(  
            chat_id=CHANNEL_ID,  
            user_id=user_id  
        )  
        return member.status in ("member", "administrator", "creator")  
    except Exception:  
        logger.exception("Ошибка проверки подписки")  
        return False  
  
  
# ===== СТАРТ =====  
  
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):  
    context.user_data.clear()  
  
    keyboard = [  
        [InlineKeyboardButton("Подписаться на канал", url=CHANNEL_URL)],  
        [InlineKeyboardButton("Проверить подписку", callback_data="check")]  
    ]  
  
    await update.message.reply_text(  
        "Привет! Для продолжения подпишись на наш канал.",  
        reply_markup=InlineKeyboardMarkup(keyboard)  
    )  
  
  
# ===== ПРОВЕРКА ПОДПИСКИ =====  
  
async def check_subscription(  
    update: Update,  
    context: ContextTypes.DEFAULT_TYPE  
):  
    query = update.callback_query  
    await query.answer()  
  
    if not await is_subscribed(query.from_user.id, context):  
        await query.message.reply_text(  
            "Подписка пока не обнаружена. Подпишись на канал и нажми «Проверить подписку» ещё раз."  
        )  
        return  
  
    context.user_data["step"] = "video"  
  
    await query.message.reply_text(  
        "🎉 Подписка подтверждена!\n\n"  
        "Для оформления заявки на вывод отправь:\n\n"  
        "1. Видео.\n"  
        "2. Свой актуальный Telegram username.\n"  
        "3. Выбери способ вывода: подарки или USD.\n\n"  
        "📹 Начни с отправки видео."  
    )  
  
  
# ===== ПРИЁМ ВИДЕО =====  
  
async def receive_video(  
    update: Update,  
    context: ContextTypes.DEFAULT_TYPE  
):  
    if context.user_data.get("step") != "video":  
        return  
  
    if not update.message.video:  
        await update.message.reply_text("Пожалуйста, отправь видео.")  
        return  
  
    context.user_data["video_id"] = update.message.video.file_id  
    context.user_data["step"] = "username"  
  
    await update.message.reply_text(  
        "Отлично! Теперь отправь свой актуальный Telegram username (например, @username)."  
    )  
  
  
# ===== ПРИЁМ USERNAME =====  
  
async def receive_username(  
    update: Update,  
    context: ContextTypes.DEFAULT_TYPE  
):  
    if context.user_data.get("step") != "username":  
        return  
  
    username = update.message.text.strip()  
  
    if not username.startswith("@") or len(username) < 2:  
        await update.message.reply_text(  
            "Отправь username в формате @username."  
        )  
        return  
  
    context.user_data["username"] = username  
    context.user_data["step"] = "choice"  
  
    keyboard = [  
        [InlineKeyboardButton("🎁 Подарки", callback_data="gift")],  
        [InlineKeyboardButton("💵 USD", callback_data="usd")]  
    ]  
  
    await update.message.reply_text(  
        "Выбери способ вывода:",  
        reply_markup=InlineKeyboardMarkup(keyboard)  
    )  
  
  
# ===== ВЫБОР СПОСОБА ВЫВОДА =====  
  
async def choose_withdrawal(  
    update: Update,  
    context: ContextTypes.DEFAULT_TYPE  
):  
    query = update.callback_query  
    await query.answer()  
  
    if context.user_data.get("step") != "choice":  
        return  
  
    if not await is_subscribed(query.from_user.id, context):  
        context.user_data.clear()  
        await query.message.reply_text(  
            "Не удалось подтвердить подписку. Начни заново командой /start."  
        )  
        return  
  
    method = "Подарки 🎁" if query.data == "gift" else "USD 💵"  
  
    video_id = context.user_data.get("video_id")  
    username = context.user_data.get("username")  
    user = query.from_user  
  
    if not video_id or not username:  
        await query.message.reply_text(  
            "Заявка заполнена не полностью. Начни заново командой /start."  
        )  
        context.user_data.clear()  
        return  
  
    caption = (  
        "📥 НОВАЯ ЗАЯВКА НА ВЫВОД\n\n"  
        f"Username: {username}\n"  
        f"Telegram ID: {user.id}\n"  
        f"Способ вывода: {method}\n"  
    )  
  
    try:  
        await context.bot.send_video(  
            chat_id=OWNER_ID,  
            video=video_id,  
            caption=caption  
        )  
  
        await query.message.reply_text(  
            "✅ Твоя заявка успешно отправлена!\n"  
            "Ожидай дальнейшей связи."  
        )  
  
    except Exception:  
        logger.exception("Не удалось отправить заявку")  
        await query.message.reply_text(  
            "Не удалось отправить заявку. Попробуй позже."  
        )  
  
    context.user_data.clear()  
  
  
# ===== ОТМЕНА =====  
  
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):  
    context.user_data.clear()  
    await update.message.reply_text(  
        "Заявка отменена. Чтобы начать заново, напиши /start."  
    )  
  
  
# ===== ЗАПУСК =====  
  
def main():  
    if not BOT_TOKEN or not OWNER_ID or not CHANNEL_ID or not CHANNEL_URL:  
        raise RuntimeError(  
            "Заполни переменные BOT_TOKEN, OWNER_ID, CHANNEL_ID и CHANNEL_URL."  
        )  
  
    app = Application.builder().token(BOT_TOKEN).build()  
  
    app.add_handler(CommandHandler("start", start))  
    app.add_handler(CommandHandler("cancel", cancel))  
    app.add_handler(CallbackQueryHandler(check_subscription, pattern="^check$"))  
    app.add_handler(CallbackQueryHandler(  
        choose_withdrawal,  
        pattern="^(gift|usd)$"  
    ))  
    app.add_handler(MessageHandler(filters.VIDEO, receive_video))  
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_username))  
  
    app.run_polling()  
  
  
if __name__ == "__main__":  
    main()  
