from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# Ganti token ini dengan token asli dari BotFather
TOKEN = "8245074790:AAHj8TPMiuoaUUwneDv5loUaKqUS2QBcUJ8"

searching_users = set()
active_chats = {}
verified_users = set()

def is_verified(user_id):
    return user_id in verified_users

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    username = user.username if user.username else user.first_name
    print(f"🔔 User baru: {username} (ID: {user.id})")

    keyboard = [[InlineKeyboardButton("✅ Verifikasi & Mulai", callback_data="verify")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"Halo {username}! 👋\n"
        "Untuk menggunakan Anonymous Chat, kamu harus verifikasi dulu.",
        reply_markup=reply_markup
    )

async def verify_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    verified_users.add(user_id)
    await query.answer("Verifikasi berhasil ✅")
    await query.edit_message_text("✅ Kamu sudah terverifikasi! Sekarang kamu bisa mulai dengan /search.")

async def search_partner(user_id, context):
    if searching_users:
        partner_id = searching_users.pop()
        active_chats[user_id] = partner_id
        active_chats[partner_id] = user_id
        await context.bot.send_message(partner_id, "🎉 Partner ditemukan! /next untuk ganti, /stop untuk keluar.")
        await context.bot.send_message(user_id, "🎉 Partner ditemukan! /next untuk ganti, /stop untuk keluar.")
    else:
        searching_users.add(user_id)
        await context.bot.send_message(user_id, "🔍 Mencari partner...")

async def search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_verified(update.effective_user.id):
        await update.message.reply_text("⚠️ Kamu belum verifikasi. Ketik /start.")
        return
    user_id = update.effective_user.id
    if user_id in active_chats:
        await update.message.reply_text("⚠️ Kamu sedang chat. Gunakan /next.")
        return
    await search_partner(user_id, context)

async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_verified(update.effective_user.id):
        await update.message.reply_text("⚠️ Kamu belum verifikasi. Ketik /start.")
        return
    user_id = update.effective_user.id
    if user_id in active_chats:
        partner_id = active_chats.pop(user_id)
        active_chats.pop(partner_id, None)
        await context.bot.send_message(partner_id, "🚪 Partner keluar.")
        await update.message.reply_text("🚪 Kamu keluar dari chat.")
    elif user_id in searching_users:
        searching_users.remove(user_id)
        await update.message.reply_text("ℹ️ Kamu tidak sedang chat.")

async def next_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_verified(update.effective_user.id):
        await update.message.reply_text("⚠️ Kamu belum verifikasi. Ketik /start.")
        return
    user_id = update.effective_user.id
    if user_id in active_chats:
        partner_id = active_chats.pop(user_id)
        active_chats.pop(partner_id, None)
        await context.bot.send_message(partner_id, "🔄 Partner mencari orang baru...")
        await search_partner(partner_id, context)
    if user_id in searching_users:
        searching_users.remove(user_id)
    await search_partner(user_id, context)

async def relay_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id in active_chats:
        partner_id = active_chats[user_id]
        if update.message.text:
            await context.bot.send_message(partner_id, update.message.text)
        elif update.message.photo:
            await context.bot.send_photo(partner_id, update.message.photo[-1].file_id, caption=update.message.caption)
        elif update.message.sticker:
            await context.bot.send_sticker(partner_id, update.message.sticker.file_id)
        elif update.message.document:
            await context.bot.send_document(partner_id, update.message.document.file_id, caption=update.message.caption)
        elif update.message.audio:
            await context.bot.send_audio(partner_id, update.message.audio.file_id, caption=update.message.caption)
        elif update.message.voice:
            await context.bot.send_voice(partner_id, update.message.voice.file_id)

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("search", search))
app.add_handler(CommandHandler("stop", stop))
app.add_handler(CommandHandler("next", next_cmd))
app.add_handler(CallbackQueryHandler(verify_user, pattern="verify"))
app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, relay_message))

print("🤖 Bot berjalan...")
app.run_polling()
