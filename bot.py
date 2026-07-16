import os
import logging
import asyncio
import asyncpg
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
PORT = int(os.getenv("PORT", 8443))
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID") 

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# --- THE GOOGLE FORM QUESTIONS ---
QUESTIONS = [
    "👤 *1. What is your Full Contact Name?*",
    "🏢 *2. What is your Business Name?* (Type 'None' if personal)",
    "📞 *3. What is your Phone Number?*",
    "🎨 *4. What is the preferred Theme for colors for the website?*",
    "🖼️ *5. Do you want your logo displayed on the site?* (Yes / No / Maybe)",
    "🌐 *6. Do you want your company's full name on the domain? Or do you prefer a shorter name for ease of access?*",
    "⏳ *7. How long can you give us for the website development?*",
    "🤝 *8. How long do you think you'll be in business with us?*",
    "📄 *9. How many pages do you want it to be?*",
    "📋 *10. List of these pages?* (e.g., Home, About, Services)",
    "✉️ *11. Do you prefer to email us the contents needed or a paper copy?* (Email / Paper / Other)"
]

# --- DATABASE SETUP ---
async def init_db():
    try:
        conn = await asyncpg.connect(DATABASE_URL)
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS clients (
                telegram_id BIGINT PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await conn.close()
    except:
        pass

async def log_user(user):
    try:
        conn = await asyncpg.connect(DATABASE_URL)
        await conn.execute('''
            INSERT INTO clients (telegram_id, first_name, username) 
            VALUES ($1, $2, $3) 
            ON CONFLICT (telegram_id) DO UPDATE 
            SET first_name = EXCLUDED.first_name, username = EXCLUDED.username
        ''', user.id, user.first_name, user.username)
        await conn.close()
    except:
        pass

# --- BOT HANDLERS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await log_user(user)
    context.user_data.clear()
    
    keyboard = [
        [InlineKeyboardButton("🕸️ Our Services & Pricing", callback_data="services")],
        [InlineKeyboardButton("❓ Detailed Package Info", callback_data="inquire")],
        [InlineKeyboardButton("📞 Contact & Support", callback_data="contact")],
    ]
    welcome_text = (
        f"Hello {user.first_name}! Welcome to *SpiderWeb Digital Development*.\n\n"
        "We build high-performance, full-stack web applications and SaaS tools. "
        "How can we scale your business today?"
    )
    await update.message.reply_text(text=welcome_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def handle_button_clicks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user = update.effective_user
    await query.answer()
    
    packages = {
        "buy_starter": {"price": 11450, "title": "Starter Web App"},
        "buy_premium": {"price": 18200, "title": "Premium Web App"},
        "buy_business": {"price": 21575, "title": "Business ERP"}
    }
    
    if query.data == "services":
        services_text = (
            "🕸️ *SpiderWeb Web Development Packages*\n\n"
            "• *Starter (11,450 ETB):* Single-page responsive web app.\n"
            "• *Premium (18,200 ETB):* Custom 4-page site with local SEO.\n"
            "• *Business (21,575 ETB):* Full-stack internal company dashboard.\n\n"
            "Select a package below to start your order:"
        )
        keyboard = [
            [InlineKeyboardButton("🛒 Starter (11,450 ETB)", callback_data="buy_starter")],
            [InlineKeyboardButton("🛒 Premium (18,200 ETB)", callback_data="buy_premium")],
            [InlineKeyboardButton("🛒 Business (21,575 ETB)", callback_data="buy_business")],
            [InlineKeyboardButton("❓ Detailed Package Info", callback_data="inquire")],
            [InlineKeyboardButton("🔙 Back", callback_data="main_menu")]
        ]
        await query.edit_message_text(text=services_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        
    elif query.data in packages:
        selected = packages[query.data]
        total_price = selected["price"]
        down_payment = round(total_price * 0.30, 2)
        
        context.user_data["pending_order"] = selected["title"]
        context.user_data["down_payment"] = down_payment
        context.user_data["total_price"] = total_price
        
        context.user_data["status"] = "ANSWERING_QUESTIONS"
        context.user_data["question_index"] = 0
        context.user_data["answers"] = []
        
        await query.edit_message_text(
            text=f"Great choice selecting the *{selected['title']}*!\n\n"
                 "To set up your project, please answer a few quick questions.\n\n"
                 f"{QUESTIONS[0]}",
            parse_mode="Markdown"
        )
        
    elif query.data == "inquire":
        inquiry_text = (
            "❓ *Detailed Package Descriptions*\n\n"
            "Here is exactly what is included in each of our tiers:\n\n"
            "🌱 *1. Starter Web App (11,450 ETB)*\n"
            "Best for: Portfolios, personal brands, or a basic business landing page.\n"
            "• Single-page layout (smooth scrolling)\n"
            "• Mobile & Desktop responsive design\n"
            "• Standard contact form integration\n\n"
            "🚀 *2. Premium Web App (18,200 ETB)*\n"
            "Best for: Growing businesses and service agencies.\n"
            "• Up to 4 custom pages (e.g., Home, About, Services, Contact)\n"
            "• Local SEO optimization to help you rank on Google\n"
            "• Social media integration\n\n"
            "💼 *3. Business ERP (21,575 ETB)*\n"
            "Best for: Internal operations, inventory, and management.\n"
            "• Full-stack backend database architecture\n"
            "• Custom employee/admin secure login dashboard\n"
            "• Data tracking and operations reporting\n\n"
            "Ready to begin? Tap a package below to start the onboarding process:"
        )
        
        keyboard = [
            [InlineKeyboardButton("🛒 Buy Starter", callback_data="buy_starter"), InlineKeyboardButton("🛒 Buy Premium", callback_data="buy_premium")],
            [InlineKeyboardButton("🛒 Buy Business ERP", callback_data="buy_business")],
            [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(text=inquiry_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        
    elif query.data == "contact":
        contact_text = (
            "📞 *Get in Touch with SpiderWeb*\n\n"
            "📱 *Phone:* +251969064030\n"
            "🌐 *Website:* [spiderweb.lol](https://spiderweb.lol)\n"
            "📧 *Email:* info@spiderweb.lol\n\n"
            "TIN: 0099484830"
        )
        keyboard = [[InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")]]
        await query.edit_message_text(text=contact_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown", disable_web_page_preview=True)
        
    elif query.data == "main_menu":
        keyboard = [
            [InlineKeyboardButton("🕸️ Our Services & Pricing", callback_data="services")],
            [InlineKeyboardButton("❓ Detailed Package Info", callback_data="inquire")],
            [InlineKeyboardButton("📞 Contact & Support", callback_data="contact")],
        ]
        await query.edit_message_text(
            text=f"Hello {user.first_name}! Welcome to *SpiderWeb Digital Development*.\n\nWe build high-performance, full-stack web applications and SaaS tools. How can we scale your business today?",
            reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
        )

# --- DYNAMIC QUESTIONNAIRE LOOP ---
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    status = context.user_data.get("status")
    
    if status == "ANSWERING_QUESTIONS":
        current_index = context.user_data["question_index"]
        context.user_data["answers"].append(update.message.text)
        
        next_index = current_index + 1
        context.user_data["question_index"] = next_index
        
        if next_index < len(QUESTIONS):
            await update.message.reply_text(text=QUESTIONS[next_index], parse_mode="Markdown")
        else:
            context.user_data["status"] = "WAITING_FOR_RECEIPT"
            
            pending_order = context.user_data["pending_order"]
            total_price = context.user_data["total_price"]
            down_payment = context.user_data["down_payment"]
            
            payment_text = (
                f"✅ **All project details saved!**\n\n"
                f"🧾 *Order Summary: {pending_order}*\n"
                f"• Total Price: {total_price:,.2f} ETB\n"
                f"• *30% Down Payment Required:* `{down_payment:,.2f} ETB`\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "📌 *Payment Options:*\n\n"
                "🏦 *CBE (Commercial Bank of Ethiopia):*\n"
                "• Account: `1000715180506`\n"
                "• Name: **Amanueal Getahun Hailu**\n\n"
                "📱 *Telebirr:*\n"
                "• Phone: `0969064030`\n"
                "• Name: **Amanueal Getahun Hailu**\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                "⚠️ *Final Step:* Transfer the deposit and **upload the screenshot / photo of the receipt right here**."
            )
            await update.message.reply_text(text=payment_text, parse_mode="Markdown")

# --- RECEIPT PHOTO & INSTANT ADMIN NOTIFICATION ---
async def handle_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    
    if context.user_data.get("status") != "WAITING_FOR_RECEIPT":
        await update.message.reply_text("Please select a package from the menu and complete the details before sending a receipt.")
        return

    photo_file = await update.message.photo[-1].get_file()
    os.makedirs("receipts", exist_ok=True)
    safe_username = user.username or user.first_name
    file_name = f"receipts/{safe_username}_{context.user_data['pending_order']}.jpg"
    await photo_file.download_to_drive(file_name)

    pending_order = context.user_data.get("pending_order", "N/A")
    down_payment = context.user_data.get("down_payment", 0)
    answers = context.user_data.get("answers", [])
    
    client_name = answers[0] if len(answers) > 0 else "N/A"
    client_phone = answers[2] if len(answers) > 2 else "N/A"

    if ADMIN_CHAT_ID:
        formatted_answers = ""
        for i, answer in enumerate(answers):
            clean_question = QUESTIONS[i].replace("*", "")
            formatted_answers += f"{clean_question}\n👉 _{answer}_\n\n"

        admin_alert = (
            f"🚨 *NEW SPIDERWEB ORDER!* 🚨\n\n"
            f"📦 *Package:* {pending_order}\n"
            f"💰 *Deposit Expected:* {down_payment:,.2f} ETB\n\n"
            f"📝 *CLIENT INTAKE FORM:*\n"
            f"{formatted_answers}\n"
            f"*(Receipt image attached below)*"
        )
        try:
            photo_id = update.message.photo[-1].file_id
            await context.bot.send_photo(
                chat_id=ADMIN_CHAT_ID, 
                photo=photo_id, 
                caption=admin_alert, 
                parse_mode="Markdown"
            )
        except Exception as e:
            logger.error(f"Failed to send admin alert: {e}")

    await update.message.reply_text(
        f"✅ *Receipt Received!*\n\n"
        f"Thank you, {client_name}. We have logged your {pending_order} down payment.\n\n"
        f"Our team has been instantly notified. We will verify the transfer and contact you at **{client_phone}** shortly to begin building your project!",
        parse_mode="Markdown"
    )

    context.user_data.clear()

# --- STARTUP ROUTINE ---
if __name__ == '__main__':
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_button_clicks))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.PHOTO, handle_receipt))
    
    if WEBHOOK_URL:
        logger.info(f"Starting Webhook on port {PORT}...")
        
        # Clean up the URL just in case a slash was added by accident
        clean_url = WEBHOOK_URL.rstrip('/')
        
        app.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            secret_token="SPIDERWEB_SECRET",
            webhook_url=f"{clean_url}/webhook",
            drop_pending_updates=True
        )
    else:
        logger.info("Starting local polling...")
        asyncio.run(init_db())
        app.run_polling()
