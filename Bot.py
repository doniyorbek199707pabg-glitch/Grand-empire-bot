import os
import json
from telegram import Update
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
            return json.load(f)
    except:
        return {"allowed": [], "locked": True}

data = load_data()

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

def is_owner(user):
    return user and user.id == OWNER_ID

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👑 Grand Empire Bot ishga tushdi!")

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Sizning ID: {update.effective_user.id}"
    )

async def allow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user):
        return

    user = update.message.reply_to_message.from_user if update.message.reply_to_message else None

    if user:
        user_id = user.id
    elif context.args and context.args[0].isdigit():
        user_id = int(context.args[0])
    else:
        await update.message.reply_text("Foydalanuvchiga javob berib /allow yozing.")
        return

    if user_id not in data["allowed"]:
        data["allowed"].append(user_id)
        save_data()

    await update.message.reply_text("✅ Ruxsat berildi!")

async def deny(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user):
        return

    user = update.message.reply_to_message.from_user if update.message.reply_to_message else None

    if user:
        user_id = user.id
    elif context.args and context.args[0].isdigit():
        user_id = int(context.args[0])
    else:
        await update.message.reply_text("Foydalanuvchiga javob berib /deny yozing.")
        return

    if user_id in data["allowed"]:
        data["allowed"].remove(user_id)
        save_data()

    await update.message.reply_text("❌ Ruxsat bekor qilindi!")

async def list_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user):
        return

    users = data["allowed"]
    text = "\n".join(map(str, users)) if users else "Ro‘yxat bo‘sh."
    await update.message.reply_text("👥 Ruxsat berilganlar:\n" + text)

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

async def moderate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    user = update.effective_user

    if not message or not user or not data["locked"]:
        return

    if is_owner(user) or user.id in data["allowed"]:
        return

    media = (
        message.photo or message.video or message.animation
        or message.document or message.sticker
        or message.audio or message.voice
        or message.video_note
    )

    if media:
        try:
            await message.delete()
        except Exception:
            pass

def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("allow", allow))
    app.add_handler(CommandHandler("deny", deny))
    app.add_handler(CommandHandler("list", list_users))
    app.add_handler(CommandHandler("lock", lock))
    app.add_handler(CommandHandler("unlock", unlock))

    app.add_handler(MessageHandler(
        filters.ChatType.GROUPS & ~filters.COMMAND,
        moderate
    ))

    app.run_polling()

if __name__ == "__main__":
    main()
