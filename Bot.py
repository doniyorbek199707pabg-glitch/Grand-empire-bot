import os
import json
from datetime import datetime, timedelta, timezone
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, ChatPermissions
from telegram.ext import (
    ApplicationBuilder, CommandHandler,
    MessageHandler, ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = 8277692976
DATA_FILE = "allowed_users.json"

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        data = {}

    data.setdefault("allowed", [])
    data.setdefault("locked", True)
    data.setdefault("users", [])
    return data

data = load_data()

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

def is_owner(user):
    return user and user.id == OWNER_ID

def admin_keyboard():
    return ReplyKeyboardMarkup([
        [KeyboardButton("👥 Foydalanuvchilar"),
         KeyboardButton("📊 Statistika")],
        [KeyboardButton("➕ Ruxsat berish"),
         KeyboardButton("➖ Ruxsatni bekor qilish")],
        [KeyboardButton("🔒 Himoyani yoqish"),
         KeyboardButton("🔓 Himoyani o‘chirish")]
    ], resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if user.id not in data["users"]:
        data["users"].append(user.id)
        save_data()

    if is_owner(user):
        await update.message.reply_text(
            "👑 Grand Empire boshqaruv paneli!",
            reply_markup=admin_keyboard()
        )
    else:
        await update.message.reply_text(
            "👑 Grand Empire Bot ishga tushdi!"
        )

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Sizning ID: {update.effective_user.id}"
    )

async def allow_user(user_id, update):
    if user_id not in data["allowed"]:
        data["allowed"].append(user_id)
        save_data()
    await update.message.reply_text("✅ Ruxsat berildi!")

async def deny_user(user_id, update):
    if user_id in data["allowed"]:
        data["allowed"].remove(user_id)
        save_data()
    await update.message.reply_text("❌ Ruxsat bekor qilindi!")

async def allow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user):
        return

    user = update.message.reply_to_message
    if user:
        user_id = user.from_user.id
    elif context.args and context.args[0].isdigit():
        user_id = int(context.args[0])
    else:
        await update.message.reply_text("Foydalanuvchi ID sini yozing.")
        return

    await allow_user(user_id, update)

async def deny(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user):
        return

    user = update.message.reply_to_message
    if user:
        user_id = user.from_user.id
    elif context.args and context.args[0].isdigit():
        user_id = int(context.args[0])
    else:
        await update.message.reply_text("Foydalanuvchi ID sini yozing.")
        return

    await deny_user(user_id, update)

async def list_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user):
        return

    users = data["allowed"]
    result = "\n".join(map(str, users)) if users else "Ro‘yxat bo‘sh."
    await update.message.reply_text("👥 Ruxsat berilganlar:\n" + result)

async def lock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user):
        return
    data["locked"] = True
    save_data()
    await update.message.reply_text("🔒 Himoya yoqildi!")

async def unlock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user):
        return
    data["locked"] = False
    save_data()
    await update.message.reply_text("🔓 Himoya o‘chirildi!")

async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user):
        return

    message = update.message
    text = message.text

    if context.user_data.get("action") in ("allow", "deny"):
        if not text.isdigit():
            await message.reply_text("Faqat raqamli Telegram ID yuboring.")
            return

        user_id = int(text)
        action = context.user_data.pop("action")

        if action == "allow":
            await allow_user(user_id, update)
        else:
            await deny_user(user_id, update)
        return

    if text == "👥 Foydalanuvchilar":
        await list_users(update, context)

    elif text == "📊 Statistika":
        await message.reply_text(
            f"📊 Grand Empire statistikasi\n\n"
            f"👤 Botga kirganlar: {len(data['users'])}\n"
            f"✅ Ruxsat berilganlar: {len(data['allowed'])}\n"
            f"🔒 Himoya: {'Yoqilgan' if data['locked'] else 'O‘chirilgan'}"
        )

    elif text == "➕ Ruxsat berish":
        context.user_data["action"] = "allow"
        await message.reply_text("Ruxsat beriladigan foydalanuvchi ID sini yuboring.")

    elif text == "➖ Ruxsatni bekor qilish":
        context.user_data["action"] = "deny"
        await message.reply_text("Ruxsati bekor qilinadigan ID ni yuboring.")

    elif text == "🔒 Himoyani yoqish":
        await lock(update, context)

    elif text == "🔓 Himoyani o‘chirish":
        await unlock(update, context)


async def moderate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    user = update.effective_user

    if not message or not user:
        return

    print(
        f"MODERATE: chat={message.chat_id}, "
        f"user={user.id}, "
        f"sticker={bool(message.sticker)}, "
        f"gif={bool(message.animation)}"
    )

    if not data["locked"]:
        print("HIMOYA O'CHIRILGAN")
        return

    if is_owner(user) or user.id in data["allowed"]:
        print(f"ISTISNO: user={user.id}")
        return

    restricted = (
        message.sticker is not None
        or message.animation is not None
    )

    streaks = context.chat_data.setdefault(
        "sticker_streaks", {}
    )

    if not restricted:
        streaks.pop(user.id, None)
        return

    streaks[user.id] = streaks.get(user.id, 0) + 1

    count = streaks[user.id]
    print(f"STIKER SANOG'I: user={user.id}, count={count}")

    if count < 5:
        return

    streaks.pop(user.id, None)

    try:
        await message.delete()
        print(f"STIKER O'CHIRILDI: message={message.message_id}")
    except Exception as e:
        print(f"STIKER O'CHIRISH XATOSI: {e}")

    try:
        until = datetime.now(timezone.utc) + timedelta(minutes=20)

        await context.bot.restrict_chat_member(
            chat_id=message.chat_id,
            user_id=user.id,
            permissions=ChatPermissions(
                can_send_messages=False,
                can_send_audios=False,
                can_send_documents=False,
                can_send_photos=False,
                can_send_videos=False,
                can_send_video_notes=False,
                can_send_voice_notes=False,
                can_send_polls=False,
                can_send_other_messages=False,
                can_add_web_page_previews=False
            ),
            until_date=until
        )

        print(f"CHEKLANDI: user={user.id}, 20 daqiqa")

    except Exception as e:
        print(f"CHEKLASH XATOSI: {e}")




def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN topilmadi!")

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("allow", allow))
    app.add_handler(CommandHandler("deny", deny))
    app.add_handler(CommandHandler("list", list_users))
    app.add_handler(CommandHandler("lock", lock))
    app.add_handler(CommandHandler("unlock", unlock))

    app.add_handler(MessageHandler(
        filters.ChatType.PRIVATE & filters.TEXT & ~filters.COMMAND,
        menu_handler
    ))

    app.add_handler(MessageHandler(
        filters.ChatType.GROUPS & ~filters.COMMAND,
        moderate
    ))

    app.run_polling()

if __name__ == "__main__":
    main()
