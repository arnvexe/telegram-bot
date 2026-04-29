# ================================
# IMPORTS
# ================================
import os
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, ContextTypes,
    MessageHandler, CallbackQueryHandler, filters
)

# ================================
# CONFIG
# ================================
ALLOWED_USERS = [7467550032]  # add more IDs here
TOKEN = "8627827257:AAHWwxzGOa6j0dXfvOsQAsxyV4prDPgrqmY"

# ================================
# START COMMAND
# ================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_USERS:
        await update.message.reply_text("❌ Access denied")
        return

    keyboard = [[InlineKeyboardButton("➕ Generate List", callback_data="start")]]

    await update.message.reply_text(
        "👋 Welcome!\n\nClick below to generate list",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ================================
# BUTTON HANDLER (FIXED FLOW)
# ================================
async def button_flow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data == "start":
        context.user_data.clear()
        context.user_data["step"] = "range"

        await query.edit_message_text(
            "✏️ Enter range:\n\nAB01-100\nExpedia酒店推廣TS 01-200"
        )

    elif data == "except_yes":
        context.user_data["step"] = "except_input"
        await query.message.chat.send_message(
            "✏️ Enter exceptions (space separated)\nExample:\nAB03 AB07"
        )

    elif data == "except_no":
        context.user_data["step"] = "ask_add"

        keyboard = [
            [InlineKeyboardButton("Yes", callback_data="add_yes"),
             InlineKeyboardButton("No", callback_data="add_no")]
        ]

        await query.message.chat.send_message(
            "❓ Add additional tags?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "add_yes":
        context.user_data["step"] = "add_input"
        await query.message.chat.send_message(
            "✏️ Enter additional tags (space separated)"
        )

    elif data == "add_no":
        await generate(update, context)

# ================================
# TEXT HANDLER
# ================================
async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id not in ALLOWED_USERS:
        await update.message.reply_text("❌ Access denied")
        return

    step = context.user_data.get("step")

    if step == "range":
        context.user_data["range"] = update.message.text.strip()
        context.user_data["step"] = "ask_except"

        keyboard = [
            [InlineKeyboardButton("Yes", callback_data="except_yes"),
             InlineKeyboardButton("No", callback_data="except_no")]
        ]

        await update.message.reply_text(
            "❓ Do you want exceptions?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif step == "except_input":
        context.user_data["except"] = update.message.text.split()
        context.user_data["step"] = "ask_add"

        keyboard = [
            [InlineKeyboardButton("Yes", callback_data="add_yes"),
             InlineKeyboardButton("No", callback_data="add_no")]
        ]

        await update.message.reply_text(
            "❓ Add additional tags?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif step == "add_input":
        context.user_data["add"] = update.message.text.split()
        await generate(update, context)

# ================================
# GENERATE FUNCTION (FIXED REGEX)
# ================================
async def generate(update, context):

    data = context.user_data

    range_line = data.get("range", "")
    except_list = data.get("except", [])
    add_list = data.get("add", [])

    # ✅ FIXED: supports ANY language + spaces
    match = re.match(r'^(.+?)(\d+\s*-\s*\d+)$', range_line)

    if not match:
        await update.effective_message.reply_text("❌ Invalid range format")
        return

    prefix = match.group(1).strip()
    numbers = match.group(2).replace(" ", "")

    start, end = map(int, numbers.split("-"))
    width = len(numbers.split("-")[0])

    def normalize(x):
        return re.sub(r'\s+', ' ', x.strip()).lower()

    tags = []
    for i in range(start, end + 1):
        num = str(i).zfill(width)
        tag = f"{prefix} {num}" if prefix else num
        tags.append(tag)

    # remove exceptions
    tags = [t for t in tags if normalize(t) not in map(normalize, except_list)]

    # add extra tags
    for tag in add_list:
        if normalize(tag) not in map(normalize, tags):
            tags.append(tag)

    # ================================
    # HTML OUTPUT (FIXED UI)
    # ================================
    html = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
body { font-family: Arial; padding: 20px; }
.tag { background:#2f2aad; color:white; padding:6px 10px; margin:3px; display:inline-flex; align-items:center;}
.separator { margin:0 6px; }
.close { cursor:pointer; font-weight:bold; }
</style>
<script>
function removeTag(el){ el.parentElement.remove(); }
</script>
</head>
<body>
"""

    for t in tags:
        html += f'''
<div class="tag">
{t}<span class="separator">|</span>
<span class="close" onclick="removeTag(this)">×</span>
</div>
'''

    html += "</body></html>"

    filename = "tags.html"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(html)

    await update.effective_message.reply_document(open(filename, "rb"))
    os.remove(filename)

    context.user_data.clear()

# ================================
# MAIN
# ================================
if __name__ == "__main__":

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_flow))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    print("Bot running...")

    app.run_polling()
