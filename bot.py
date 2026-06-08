import logging
import sqlite3
import os
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    filters, ContextTypes, ConversationHandler
)

# ==================== تنظیمات ====================
BOT_TOKEN = "8797685472:AAFEM4fJ3uB8v4Aa37PAqqfYgmV0FltIYGA"
ADMIN_ID = 8322710317
CARD_NUMBER = "6037-XXXX-XXXX-XXXX"   # ← شماره کارت خودت رو بذار
CARD_OWNER = "نام صاحب کارت"           # ← اسم صاحب کارت

# ==================== لاگ ====================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== دیتابیس ====================
def init_db():
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        full_name TEXT,
        wallet REAL DEFAULT 0,
        referral_by INTEGER,
        join_date TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        description TEXT,
        price INTEGER,
        config_text TEXT,
        active INTEGER DEFAULT 1
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        product_id INTEGER,
        amount INTEGER,
        status TEXT DEFAULT 'pending',
        date TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS receipts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount INTEGER,
        file_id TEXT,
        status TEXT DEFAULT 'pending',
        date TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        message TEXT,
        reply TEXT,
        status TEXT DEFAULT 'open',
        date TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS discount_codes (
        code TEXT PRIMARY KEY,
        percent INTEGER,
        used INTEGER DEFAULT 0,
        max_use INTEGER DEFAULT 1
    )''')

    # اگه محصول نمونه نداره اضافه کن
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO products (name, description, price, config_text) VALUES (?,?,?,?)",
                  ("🌍 سرور اقتصادی ۱ ماهه", "سرعت بالا | مولتی لوکیشن | ساب لینک", 50000,
                   "vless://example-config-here"))
        c.execute("INSERT INTO products (name, description, price, config_text) VALUES (?,?,?,?)",
                  ("⚡ سرور پرسرعت ۳ ماهه", "سرعت فوق العاده | نامحدود | ساب لینک", 120000,
                   "vless://example-config-here-3month"))

    conn.commit()
    conn.close()

def get_user(user_id):
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row

def register_user(user_id, username, full_name, referral_by=None):
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id, username, full_name, referral_by, join_date) VALUES (?,?,?,?,?)",
              (user_id, username, full_name, referral_by, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()

def get_wallet(user_id):
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT wallet FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else 0

def update_wallet(user_id, amount):
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("UPDATE users SET wallet = wallet + ? WHERE user_id=?", (amount, user_id))
    conn.commit()
    conn.close()

def get_products():
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE active=1")
    rows = c.fetchall()
    conn.close()
    return rows

def get_referral_count(user_id):
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users WHERE referral_by=?", (user_id,))
    count = c.fetchone()[0]
    conn.close()
    return count

# ==================== کیبوردها ====================
def main_keyboard():
    return ReplyKeyboardMarkup([
        ["🛒 خرید اشتراک", "📁 کانفیگ های من"],
        ["💳 ارسال رسید - شارژ کیف پول"],
        ["👤 مشخصات کاربری", "👥 زیر مجموعه گیری"],
        ["🎫 تیکت های من"],
        ["🎁 نکنه کد تخفیف داری؟"],
    ], resize_keyboard=True)

# ==================== استارت ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    args = context.args
    referral_by = None
    if args:
        try:
            referral_by = int(args[0])
            if referral_by == user.id:
                referral_by = None
        except:
            pass

    existing = get_user(user.id)
    if not existing:
        register_user(user.id, user.username, user.full_name, referral_by)
        # پاداش معرف
        if referral_by:
            update_wallet(referral_by, 5000)
            try:
                await context.bot.send_message(referral_by,
                    f"🎉 یه نفر با لینک شما ثبت‌نام کرد!\n💰 ۵,۰۰۰ تومان به کیف پولت اضافه شد.")
            except:
                pass
    else:
        register_user(user.id, user.username, user.full_name)

    text = (
        f"🚀 سلام {user.first_name} عزیز، خوش اومدی!\n\n"
        "🛡 ضمانت عودت وجه\n"
        "⚡ ضمانت اتصال\n"
        "❓ پشتیبانی فعال\n"
        "⭐ ارسال آنی\n"
        "🔗 ساب لینک\n"
        "🌍 مولتی لوکیشن\n"
        "📈 کاملا اتوماتیک و فوری\n"
        "✨ بدون ضریب\n\n"
        "از منوی زیر انتخاب کن 👇"
    )
    await update.message.reply_text(text, reply_markup=main_keyboard())

# ==================== خرید اشتراک ====================
async def buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    products = get_products()
    if not products:
        await update.message.reply_text("❌ محصولی موجود نیست.")
        return

    buttons = []
    for p in products:
        pid, name, desc, price, config, active = p
        buttons.append([InlineKeyboardButton(
            f"{name} | {price:,} تومان",
            callback_data=f"buy_{pid}"
        )])

    await update.message.reply_text(
        "🛒 *محصولات موجود:*\n\nیکی رو انتخاب کن 👇",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

async def buy_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    pid = int(query.data.split("_")[1])

    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id=?", (pid,))
    p = c.fetchone()
    conn.close()

    if not p:
        await query.edit_message_text("❌ محصول پیدا نشد.")
        return

    pid, name, desc, price, config, active = p
    wallet = get_wallet(query.from_user.id)

    text = (
        f"📦 *{name}*\n"
        f"📝 {desc}\n"
        f"💰 قیمت: {price:,} تومان\n"
        f"👛 کیف پول شما: {wallet:,.0f} تومان\n\n"
    )

    buttons = []
    if wallet >= price:
        buttons.append([InlineKeyboardButton("✅ پرداخت از کیف پول", callback_data=f"paywallet_{pid}")])
    else:
        needed = price - wallet
        text += f"⚠️ موجودی کافی نیست. {needed:,} تومان کمبود داری.\n"
        buttons.append([InlineKeyboardButton("💳 شارژ کیف پول", callback_data="goto_charge")])

    buttons.append([InlineKeyboardButton("🔙 بازگشت", callback_data="back_shop")])
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

async def pay_wallet_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    pid = int(query.data.split("_")[1])
    user_id = query.from_user.id

    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id=?", (pid,))
    p = c.fetchone()
    conn.close()

    if not p:
        await query.edit_message_text("❌ محصول پیدا نشد.")
        return

    pid, name, desc, price, config, active = p
    wallet = get_wallet(user_id)

    if wallet < price:
        await query.edit_message_text("❌ موجودی کافی نیست!")
        return

    update_wallet(user_id, -price)

    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("INSERT INTO orders (user_id, product_id, amount, status, date) VALUES (?,?,?,?,?)",
              (user_id, pid, price, 'completed', datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()

    await query.edit_message_text(
        f"✅ *خرید موفق!*\n\n"
        f"📦 {name}\n"
        f"💰 {price:,} تومان از کیف پولت کم شد\n\n"
        f"🔗 *کانفیگ شما:*\n`{config}`",
        parse_mode="Markdown"
    )

    # اطلاع به ادمین
    try:
        user = query.from_user
        await context.bot.send_message(ADMIN_ID,
            f"🛒 *خرید جدید!*\n"
            f"👤 کاربر: {user.full_name} (`{user_id}`)\n"
            f"📦 محصول: {name}\n"
            f"💰 مبلغ: {price:,} تومان\n"
            f"💳 روش: کیف پول",
            parse_mode="Markdown"
        )
    except:
        pass

async def back_shop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    products = get_products()
    buttons = []
    for p in products:
        pid, name, desc, price, config, active = p
        buttons.append([InlineKeyboardButton(f"{name} | {price:,} تومان", callback_data=f"buy_{pid}")])
    await query.edit_message_text("🛒 *محصولات موجود:*\n\nیکی رو انتخاب کن 👇",
        parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

# ==================== کانفیگ های من ====================
async def my_configs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("""SELECT o.id, p.name, p.config_text, o.date 
                 FROM orders o JOIN products p ON o.product_id=p.id 
                 WHERE o.user_id=? AND o.status='completed' ORDER BY o.id DESC LIMIT 10""",
              (user_id,))
    orders = c.fetchall()
    conn.close()

    if not orders:
        await update.message.reply_text("📭 هنوز خریدی نداشتی!", reply_markup=main_keyboard())
        return

    text = "📁 *کانفیگ های شما:*\n\n"
    for oid, name, config, date in orders:
        text += f"📦 *{name}*\n📅 {date}\n🔗 `{config}`\n\n{'─'*20}\n\n"

    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

# ==================== ارسال رسید ====================
WAITING_RECEIPT_AMOUNT, WAITING_RECEIPT_PHOTO = range(2)

async def send_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"💳 *شارژ کیف پول*\n\n"
        f"شماره کارت:\n`{CARD_NUMBER}`\n"
        f"به نام: *{CARD_OWNER}*\n\n"
        f"مبلغ رو واریز کن و بعد مبلغ واریزی رو بفرست 👇",
        parse_mode="Markdown"
    )
    return WAITING_RECEIPT_AMOUNT

async def receipt_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    try:
        amount = int(text.replace(",", "").replace(".", ""))
        context.user_data["receipt_amount"] = amount
        await update.message.reply_text(
            f"✅ مبلغ {amount:,} تومان ثبت شد.\n\n📸 حالا عکس رسید رو بفرست:")
        return WAITING_RECEIPT_PHOTO
    except:
        await update.message.reply_text("❌ لطفاً فقط عدد بفرست (مثلاً 50000):")
        return WAITING_RECEIPT_AMOUNT

async def receipt_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    amount = context.user_data.get("receipt_amount", 0)

    if update.message.photo:
        file_id = update.message.photo[-1].file_id
    elif update.message.document:
        file_id = update.message.document.file_id
    else:
        await update.message.reply_text("❌ لطفاً عکس رسید بفرست.")
        return WAITING_RECEIPT_PHOTO

    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("INSERT INTO receipts (user_id, amount, file_id, status, date) VALUES (?,?,?,?,?)",
              (user.id, amount, file_id, 'pending', datetime.now().strftime("%Y-%m-%d %H:%M")))
    receipt_id = c.lastrowid
    conn.commit()
    conn.close()

    await update.message.reply_text(
        "✅ رسید شما ثبت شد!\n⏳ بعد از تأیید ادمین، کیف پولت شارژ میشه.",
        reply_markup=main_keyboard()
    )

    # ارسال به ادمین
    buttons = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ تأیید", callback_data=f"approve_receipt_{receipt_id}"),
         InlineKeyboardButton("❌ رد", callback_data=f"reject_receipt_{receipt_id}")]
    ])
    caption = (f"💳 *رسید جدید*\n"
               f"👤 کاربر: {user.full_name} (`{user.id}`)\n"
               f"💰 مبلغ: {amount:,} تومان\n"
               f"🆔 شناسه رسید: {receipt_id}")
    await context.bot.send_photo(ADMIN_ID, file_id, caption=caption,
                                  parse_mode="Markdown", reply_markup=buttons)
    return ConversationHandler.END

async def approve_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.from_user.id != ADMIN_ID:
        return

    rid = int(query.data.split("_")[2])
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT user_id, amount FROM receipts WHERE id=?", (rid,))
    row = c.fetchone()
    if row:
        uid, amount = row
        c.execute("UPDATE receipts SET status='approved' WHERE id=?", (rid,))
        conn.commit()
        update_wallet(uid, amount)
        await context.bot.send_message(uid,
            f"✅ *رسید شما تأیید شد!*\n💰 {amount:,} تومان به کیف پولت اضافه شد.",
            parse_mode="Markdown")
        await query.edit_message_caption(
            query.message.caption + "\n\n✅ *تأیید شد*", parse_mode="Markdown")
    conn.close()

async def reject_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.from_user.id != ADMIN_ID:
        return

    rid = int(query.data.split("_")[2])
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT user_id FROM receipts WHERE id=?", (rid,))
    row = c.fetchone()
    if row:
        uid = row[0]
        c.execute("UPDATE receipts SET status='rejected' WHERE id=?", (rid,))
        conn.commit()
        await context.bot.send_message(uid,
            "❌ *رسید شما رد شد.*\nاگر مشکلی هست با پشتیبانی در تماس باش.",
            parse_mode="Markdown")
        await query.edit_message_caption(
            query.message.caption + "\n\n❌ *رد شد*", parse_mode="Markdown")
    conn.close()

# ==================== مشخصات کاربری ====================
async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    wallet = get_wallet(user.id)
    ref_count = get_referral_count(user.id)
    bot_username = (await context.bot.get_me()).username
    ref_link = f"https://t.me/{bot_username}?start={user.id}"

    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders WHERE user_id=? AND status='completed'", (user.id,))
    order_count = c.fetchone()[0]
    c.execute("SELECT join_date FROM users WHERE user_id=?", (user.id,))
    row = c.fetchone()
    join_date = row[0] if row else "-"
    conn.close()

    text = (
        f"👤 *مشخصات کاربری*\n\n"
        f"🆔 آیدی: `{user.id}`\n"
        f"👤 نام: {user.full_name}\n"
        f"📅 تاریخ عضویت: {join_date}\n"
        f"💰 کیف پول: {wallet:,.0f} تومان\n"
        f"🛒 تعداد خریدها: {order_count}\n"
        f"👥 زیرمجموعه‌ها: {ref_count} نفر\n\n"
        f"🔗 لینک دعوت:\n`{ref_link}`"
    )
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

# ==================== زیر مجموعه گیری ====================
async def referral(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ref_count = get_referral_count(user.id)
    bot_username = (await context.bot.get_me()).username
    ref_link = f"https://t.me/{bot_username}?start={user.id}"

    text = (
        f"👥 *سیستم زیرمجموعه گیری*\n\n"
        f"🎁 به ازای هر نفری که با لینک تو ثبت‌نام کنه:\n"
        f"💰 *۵,۰۰۰ تومان* به کیف پولت اضافه میشه!\n\n"
        f"📊 زیرمجموعه‌های فعلی: *{ref_count} نفر*\n\n"
        f"🔗 لینک اختصاصی تو:\n`{ref_link}`\n\n"
        f"این لینک رو برای دوستات بفرست 👆"
    )
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

# ==================== تیکت ====================
WAITING_TICKET = range(1)

async def tickets(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT id, message, reply, status, date FROM tickets WHERE user_id=? ORDER BY id DESC LIMIT 5",
              (user_id,))
    tlist = c.fetchall()
    conn.close()

    buttons = InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ تیکت جدید", callback_data="new_ticket")]
    ])

    if not tlist:
        await update.message.reply_text(
            "🎫 *تیکت های من*\n\nهنوز تیکتی نداری.\nبرای ارتباط با پشتیبانی تیکت بفرست 👇",
            parse_mode="Markdown", reply_markup=buttons)
        return

    text = "🎫 *آخرین تیکت‌های شما:*\n\n"
    for tid, msg, reply, status, date in tlist:
        emoji = "🟢" if status == "closed" else "🔴"
        text += f"{emoji} *تیکت #{tid}*\n📅 {date}\n💬 {msg[:50]}...\n"
        if reply:
            text += f"✅ پاسخ: {reply[:50]}...\n"
        text += "\n"

    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=buttons)

async def new_ticket_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("✏️ پیام تیکتت رو بنویس:")
    return WAITING_TICKET

async def save_ticket(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    msg = update.message.text

    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("INSERT INTO tickets (user_id, message, status, date) VALUES (?,?,?,?)",
              (user.id, msg, 'open', datetime.now().strftime("%Y-%m-%d %H:%M")))
    tid = c.lastrowid
    conn.commit()
    conn.close()

    await update.message.reply_text(
        f"✅ تیکت #{tid} ثبت شد!\n⏳ پشتیبانی به زودی جواب میده.",
        reply_markup=main_keyboard()
    )

    buttons = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"💬 پاسخ به تیکت #{tid}", callback_data=f"reply_ticket_{tid}")]
    ])
    await context.bot.send_message(ADMIN_ID,
        f"🎫 *تیکت جدید #{tid}*\n"
        f"👤 کاربر: {user.full_name} (`{user.id}`)\n"
        f"💬 پیام:\n{msg}",
        parse_mode="Markdown", reply_markup=buttons)
    return ConversationHandler.END

# پاسخ ادمین به تیکت
WAITING_TICKET_REPLY = range(1)

async def reply_ticket_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.from_user.id != ADMIN_ID:
        return
    tid = int(query.data.split("_")[2])
    context.user_data["reply_ticket_id"] = tid
    await query.message.reply_text(f"✏️ پاسخ تیکت #{tid} رو بنویس:")
    return WAITING_TICKET_REPLY

async def send_ticket_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return ConversationHandler.END
    tid = context.user_data.get("reply_ticket_id")
    reply_text = update.message.text

    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT user_id FROM tickets WHERE id=?", (tid,))
    row = c.fetchone()
    if row:
        uid = row[0]
        c.execute("UPDATE tickets SET reply=?, status='closed' WHERE id=?", (reply_text, tid))
        conn.commit()
        await context.bot.send_message(uid,
            f"✅ *پاسخ تیکت #{tid}:*\n\n{reply_text}",
            parse_mode="Markdown")
        await update.message.reply_text(f"✅ پاسخ به تیکت #{tid} ارسال شد.")
    conn.close()
    return ConversationHandler.END

# ==================== کد تخفیف ====================
WAITING_DISCOUNT = range(1)

async def discount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🎁 کد تخفیفت رو وارد کن:")
    return WAITING_DISCOUNT

async def check_discount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    code = update.message.text.strip().upper()
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT percent, used, max_use FROM discount_codes WHERE code=?", (code,))
    row = c.fetchone()
    conn.close()

    if not row:
        await update.message.reply_text("❌ کد تخفیف معتبر نیست!", reply_markup=main_keyboard())
    elif row[1] >= row[2]:
        await update.message.reply_text("❌ این کد قبلاً استفاده شده!", reply_markup=main_keyboard())
    else:
        context.user_data["discount_code"] = code
        context.user_data["discount_percent"] = row[0]
        await update.message.reply_text(
            f"✅ کد تخفیف {row[0]}% اعمال شد!\n"
            f"برو خرید کن 🛒",
            reply_markup=main_keyboard()
        )
    return ConversationHandler.END

# ==================== دستورات ادمین ====================
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    users = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM orders WHERE status='completed'")
    orders = c.fetchone()[0]
    c.execute("SELECT SUM(amount) FROM orders WHERE status='completed'")
    revenue = c.fetchone()[0] or 0
    c.execute("SELECT COUNT(*) FROM receipts WHERE status='pending'")
    pending = c.fetchone()[0]
    conn.close()

    buttons = InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ افزودن محصول", callback_data="admin_add_product")],
        [InlineKeyboardButton("📋 لیست محصولات", callback_data="admin_list_products")],
        [InlineKeyboardButton("🎫 تیکت‌های باز", callback_data="admin_open_tickets")],
        [InlineKeyboardButton("🎁 ایجاد کد تخفیف", callback_data="admin_add_discount")],
        [InlineKeyboardButton("📢 ارسال پیام همگانی", callback_data="admin_broadcast")],
    ])

    await update.message.reply_text(
        f"🔐 *پنل ادمین*\n\n"
        f"👥 کاربران: {users}\n"
        f"🛒 کل خریدها: {orders}\n"
        f"💰 درآمد کل: {revenue:,} تومان\n"
        f"⏳ رسیدهای در انتظار: {pending}",
        parse_mode="Markdown", reply_markup=buttons
    )

# افزودن محصول
ADD_NAME, ADD_DESC, ADD_PRICE, ADD_CONFIG = range(4)

async def admin_add_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("📦 اسم محصول رو بنویس:")
    return ADD_NAME

async def add_product_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["p_name"] = update.message.text
    await update.message.reply_text("📝 توضیحات محصول:")
    return ADD_DESC

async def add_product_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["p_desc"] = update.message.text
    await update.message.reply_text("💰 قیمت (تومان، فقط عدد):")
    return ADD_PRICE

async def add_product_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["p_price"] = int(update.message.text.replace(",", ""))
        await update.message.reply_text("🔗 متن کانفیگ یا ساب لینک:")
        return ADD_CONFIG
    except:
        await update.message.reply_text("❌ فقط عدد بفرست:")
        return ADD_PRICE

async def add_product_config(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config = update.message.text
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("INSERT INTO products (name, description, price, config_text) VALUES (?,?,?,?)",
              (context.user_data["p_name"], context.user_data["p_desc"],
               context.user_data["p_price"], config))
    conn.commit()
    conn.close()
    await update.message.reply_text("✅ محصول اضافه شد!")
    return ConversationHandler.END

# ارسال پیام همگانی
BROADCAST_MSG = range(1)

async def admin_broadcast_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("📢 پیام همگانی رو بنویس:")
    return BROADCAST_MSG

async def send_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return ConversationHandler.END
    msg = update.message.text
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT user_id FROM users")
    users = c.fetchall()
    conn.close()

    sent, failed = 0, 0
    for (uid,) in users:
        try:
            await context.bot.send_message(uid, f"📢 *پیام از پشتیبانی:*\n\n{msg}", parse_mode="Markdown")
            sent += 1
        except:
            failed += 1

    await update.message.reply_text(f"✅ ارسال شد!\n✔️ موفق: {sent}\n❌ ناموفق: {failed}")
    return ConversationHandler.END

# کد تخفیف ادمین
DISCOUNT_CODE, DISCOUNT_PERCENT, DISCOUNT_MAX = range(3)

async def admin_add_discount_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("🎁 کد تخفیف رو بنویس (مثلاً: VIP20):")
    return DISCOUNT_CODE

async def discount_code_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["d_code"] = update.message.text.upper()
    await update.message.reply_text("💯 درصد تخفیف (مثلاً 20):")
    return DISCOUNT_PERCENT

async def discount_percent_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["d_percent"] = int(update.message.text)
        await update.message.reply_text("🔢 حداکثر تعداد استفاده:")
        return DISCOUNT_MAX
    except:
        await update.message.reply_text("❌ عدد بفرست:")
        return DISCOUNT_PERCENT

async def discount_max_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        max_use = int(update.message.text)
        conn = sqlite3.connect("bot.db")
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO discount_codes (code, percent, max_use) VALUES (?,?,?)",
                  (context.user_data["d_code"], context.user_data["d_percent"], max_use))
        conn.commit()
        conn.close()
        await update.message.reply_text(
            f"✅ کد تخفیف ساخته شد!\n"
            f"🎁 کد: `{context.user_data['d_code']}`\n"
            f"💯 تخفیف: {context.user_data['d_percent']}%\n"
            f"🔢 حداکثر استفاده: {max_use}",
            parse_mode="Markdown")
        return ConversationHandler.END
    except:
        await update.message.reply_text("❌ عدد بفرست:")
        return DISCOUNT_MAX

# ==================== هندلر پیام های عمومی ====================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🛒 خرید اشتراک":
        await buy(update, context)
    elif text == "📁 کانفیگ های من":
        await my_configs(update, context)
    elif text == "👤 مشخصات کاربری":
        await profile(update, context)
    elif text == "👥 زیر مجموعه گیری":
        await referral(update, context)
    elif text == "🎫 تیکت های من":
        await tickets(update, context)
    elif text == "↩️ برگرد به منوی اصلی" or text == "🏠 منوی اصلی":
        await update.message.reply_text("منوی اصلی 👇", reply_markup=main_keyboard())
    else:
        await update.message.reply_text("از منوی زیر انتخاب کن 👇", reply_markup=main_keyboard())

# ==================== MAIN ====================
def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    # کانورسیشن‌ها
    receipt_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("💳 ارسال رسید"), send_receipt)],
        states={
            WAITING_RECEIPT_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, receipt_amount)],
            WAITING_RECEIPT_PHOTO: [MessageHandler(filters.PHOTO | filters.Document.ALL, receipt_photo)],
        },
        fallbacks=[CommandHandler("start", start)]
    )

    ticket_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(new_ticket_callback, pattern="^new_ticket$")],
        states={0: [MessageHandler(filters.TEXT & ~filters.COMMAND, save_ticket)]},
        fallbacks=[CommandHandler("start", start)]
    )

    ticket_reply_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(reply_ticket_callback, pattern="^reply_ticket_")],
        states={0: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID), send_ticket_reply)]},
        fallbacks=[CommandHandler("start", start)]
    )

    discount_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("🎁 نکنه کد تخفیف"), discount)],
        states={0: [MessageHandler(filters.TEXT & ~filters.COMMAND, check_discount)]},
        fallbacks=[CommandHandler("start", start)]
    )

    add_product_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_add_product, pattern="^admin_add_product$")],
        states={
            ADD_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_name)],
            ADD_DESC: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_desc)],
            ADD_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_price)],
            ADD_CONFIG: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_config)],
        },
        fallbacks=[CommandHandler("start", start)]
    )

    broadcast_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_broadcast_cb, pattern="^admin_broadcast$")],
        states={0: [MessageHandler(filters.TEXT & ~filters.COMMAND, send_broadcast)]},
        fallbacks=[CommandHandler("start", start)]
    )

    discount_admin_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_add_discount_cb, pattern="^admin_add_discount$")],
        states={
            DISCOUNT_CODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, discount_code_input)],
            DISCOUNT_PERCENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, discount_percent_input)],
            DISCOUNT_MAX: [MessageHandler(filters.TEXT & ~filters.COMMAND, discount_max_input)],
        },
        fallbacks=[CommandHandler("start", start)]
    )

    # اضافه کردن همه هندلرها
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(receipt_conv)
    app.add_handler(ticket_conv)
    app.add_handler(ticket_reply_conv)
    app.add_handler(discount_conv)
    app.add_handler(add_product_conv)
    app.add_handler(broadcast_conv)
    app.add_handler(discount_admin_conv)
    app.add_handler(CallbackQueryHandler(buy_callback, pattern="^buy_"))
    app.add_handler(CallbackQueryHandler(pay_wallet_callback, pattern="^paywallet_"))
    app.add_handler(CallbackQueryHandler(back_shop_callback, pattern="^back_shop$"))
    app.add_handler(CallbackQueryHandler(approve_receipt, pattern="^approve_receipt_"))
    app.add_handler(CallbackQueryHandler(reject_receipt, pattern="^reject_receipt_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("✅ ربات شروع به کار کرد!")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
