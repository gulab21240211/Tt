import logging
from datetime import datetime
import pytz
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from pymongo import MongoClient

# ================== CONFIG ==================
BOT_TOKEN = "8104828697:AAEmTy8D6uBdFBI6s9ltxeH2G-DlP8qhw3c"   # Replace with your bot token
MONGO_URI = "mongodb+srv://AkashOp1:212402akash@cluster0.l19zvcy.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"

# ================== LOGGER ==================
logging.basicConfig(format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

TIMEZONE = pytz.timezone("Asia/Kolkata")

# ================== DATABASE ==================
client = MongoClient(MONGO_URI)
db = client["telegram_bot"]           # database name
users_collection = db["users"]        # users collection
shared_collection = db["shared_data"] # shared data collection

# ================== KEYBOARD ==================
def get_keyboard():
    try:
        keyboard = [
            [
                KeyboardButton("👤 Share a User", request_user={"request_id": 1}),
                KeyboardButton("🤖 Share a Bot", request_user={"request_id": 2}),
            ],
            [
                KeyboardButton("👥 Share a Group", request_chat={"request_id": 3, "chat_is_channel": False}),
                KeyboardButton("📢 Share a Channel", request_chat={"request_id": 4, "chat_is_channel": True}),
            ],
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)
        return reply_markup
    except Exception as e:
        logger.error(f"Error creating keyboard: {e}")
        return None

# ================== HANDLERS ==================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        message = update.message
        chat_id = message.chat_id
        first_name = message.from_user.first_name or "User"
        user_id = message.from_user.id
        username = message.from_user.username
        current_time = datetime.now(TIMEZONE).strftime("%Y-%m-%d %H:%M:%S")

        # ---- Save User to DB ----
        users_collection.update_one(
            {"user_id": user_id},
            {"$set": {
                "chat_id": chat_id,
                "first_name": first_name,
                "username": username,
                "last_active": datetime.now(TIMEZONE)
            }},
            upsert=True
        )
        logger.info(f"User {user_id} saved/updated in DB")

        # ---- Welcome Text ----
        text = (
            f"🎯 Welcome <a href='tg://user?id={user_id}'>{first_name}</a>,\n"
            f"🆔 Your User ID: <code>{chat_id}</code>\n\n"
            "📝 About This Bot\n"
            "This bot helps you find IDs of:\n"
            "• Users\n"
            "• Bots\n"
            "• Groups\n"
            "• Channels\n\n"
            "⚡️ Bot Status\n"
            f"• Time: <code>{current_time}</code>\n"
            "• Status: <code>Active</code>\n\n"
            "💡 Select any button below to get ID"
        )

        keyboard = get_keyboard()
        if keyboard:
            await message.reply_text(text, parse_mode="HTML", reply_markup=keyboard)
        else:
            await message.reply_text("Error creating keyboard. Please try again later.", parse_mode="HTML")

    except Exception as e:
        logger.error(f"Error in start handler: {e}")
        await message.reply_text("An error occurred. Please try again.", parse_mode="HTML")

async def handle_shared(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        message = update.message
        chat_id = message.chat_id
        current_time = datetime.now(TIMEZONE).strftime("%H:%M:%S")

        if hasattr(message, "user_shared") and message.user_shared:
            shared_user_id = message.user_shared.user_id
            request_id = message.user_shared.request_id
            is_bot = "Yes" if request_id == 2 else "No"
            type_info = "🤖 𝗕𝗼𝘁 𝗜𝗻𝗳𝗼" if is_bot == "Yes" else "👤 𝗨𝘀𝗲𝗿 𝗜𝗻𝗳𝗼"

            # ---- Save to DB ----
            shared_collection.insert_one({
                "shared_type": "user",
                "shared_id": shared_user_id,
                "request_id": request_id,
                "is_bot": is_bot,
                "by_user": message.from_user.id,
                "timestamp": datetime.now(TIMEZONE)
            })
            logger.info(f"User_shared saved: {shared_user_id}")

            text = (
                f"{type_info}:\n\n"
                f"🆔 𝗜𝗗: <code>{shared_user_id}</code>\n"
                f"⚡️ 𝗥𝗲𝗾𝘂𝗲𝘀𝘁 𝗜𝗗: <code>{request_id}</code>\n"
                f"🤖 𝗜𝘀 𝗕𝗼𝘁: {is_bot}\n\n"
                f"📊 𝗔𝗱𝗱𝗶𝘁𝗶𝗼𝗻𝗮𝗹 𝗜𝗻𝗳𝗼:\n"
                f"⏰ 𝗙𝗲𝘁𝗰𝗵𝗲𝗱: <code>{current_time}</code>\n\n"
                "💡 𝗧𝗶𝗽: <code>Click on any text in this format to copy it!</code>\n"
                "👨‍💻 𝗕𝗼𝘁 𝗯𝘆: @MAD_HACKER_VEERU"
            )
            await message.reply_text(text, parse_mode="HTML")

        elif hasattr(message, "chat_shared") and message.chat_shared:
            shared_chat_id = message.chat_shared.chat_id
            request_id = message.chat_shared.request_id

            if request_id == 2:
                type_info = "🤖 𝗕𝗼𝘁 𝗜𝗻𝗳𝗼"
                is_bot = "Yes"
            elif request_id == 3:
                type_info = "👥 𝗚𝗿𝗼𝘂𝗽 𝗜𝗻𝗳𝗼"
                is_bot = "No"
            elif request_id == 4:
                type_info = "📢 𝗖𝗵𝗮𝗻𝗻𝗲𝗹 𝗜𝗻𝗳𝗼"
                is_bot = "No"
            else:
                type_info = "📦 𝗖𝗵𝗮𝘁 𝗜𝗻𝗳𝗼"
                is_bot = "Unknown"

            # ---- Save to DB ----
            shared_collection.insert_one({
                "shared_type": "chat",
                "shared_id": shared_chat_id,
                "request_id": request_id,
                "is_bot": is_bot,
                "by_user": message.from_user.id,
                "timestamp": datetime.now(TIMEZONE)
            })
            logger.info(f"Chat_shared saved: {shared_chat_id}")

            text = (
                f"{type_info}:\n\n"
                f"🆔 𝗜𝗗: <code>{shared_chat_id}</code>\n"
                f"⚡️ 𝗥𝗲𝗾𝘂𝗲𝘀𝘁 𝗜𝗗: <code>{request_id}</code>\n"
                f"🤖 𝗜𝘀 𝗕𝗼𝘁: {is_bot}\n\n"
                f"📊 𝗔𝗱𝗱𝗶𝘁𝗶𝗼𝗻𝗮𝗹 𝗜𝗻𝗳𝗼:\n"
                f"⏰ 𝗙𝗲𝘁𝗰𝗵𝗲𝗱: <code>{current_time}</code>\n\n"
                "💡 𝗧𝗶𝗽: <code>Click on any text in this format to copy it!</code>\n"
                "👨‍💻 𝗕𝗼𝘁 𝗯𝘆: @MAD_HACKER_VEERU"
            )
            await message.reply_text(text, parse_mode="HTML")

        else:
            await message.reply_text("No shared user or chat detected. Please use the buttons to share.", parse_mode="HTML")

    except Exception as e:
        logger.error(f"Error in handle_shared: {e}")
        await message.reply_text("Error processing shared data. Please try again.", parse_mode="HTML")

# ================== MAIN ==================
def main():
    logger.info("Bot is starting... 🥀")
    try:
        app = Application.builder().token(BOT_TOKEN).build()
        app.add_handler(CommandHandler("start", start))
        app.add_handler(MessageHandler(filters.ALL, handle_shared))
        app.run_polling()
    except Exception as e:
        logger.error(f"Error in polling: {e}")

if __name__ == "__main__":
    main()
