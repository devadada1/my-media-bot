import telebot
from telebot import types
import sqlite3

TOKEN = "7692425888:AAGfKg6Yk3isvd0FXcSB4ytdL1x2DanNwHs"
bot = telebot.TeleBot(TOKEN)

# डेटाबेस टेबल सेटअप
def init_db():
    conn = sqlite3.connect('lifetime_media_save_bot.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (chat_id INTEGER PRIMARY KEY, username TEXT, password TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS media (chat_id INTEGER, code TEXT, media_type TEXT, file_id TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS sessions (chat_id INTEGER PRIMARY KEY, username TEXT)''')
    conn.commit()
    conn.close()

init_db()

USER_STATES = {}

# सिर्फ दो मुख्य बटनों वाला कीबोर्ड
def main_menu():
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    btn1 = types.KeyboardButton("📥 मीडिया सेव करें")
    btn2 = types.KeyboardButton("📤 मीडिया निकालें")
    markup.add(btn1, btn2)
    return markup

def get_logged_in_user(chat_id):
    conn = sqlite3.connect('lifetime_media_save_bot.db')
    cursor = conn.cursor()
    cursor.execute("SELECT username FROM sessions WHERE chat_id=?", (chat_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def is_user_registered(chat_id):
    conn = sqlite3.connect('lifetime_media_save_bot.db')
    cursor = conn.cursor()
    cursor.execute("SELECT username FROM users WHERE chat_id=?", (chat_id,))
    row = cursor.fetchone()
    conn.close()
    return True if row else False

# START COMMAND
@bot.message_handler(commands=['start'])
def send_welcome(message):
    chat_id = message.chat.id
    USER_STATES[chat_id] = {} # स्टेट क्लियर करें
    username = get_logged_in_user(chat_id)
    
    if username:
        bot.send_message(chat_id, f"👑 *BOT: LIFETIME MEDIA SAVE* 👑\n▬▬▬▬▬▬▬▬▬▬▬▬\n🔓 आप लॉगिन हैं!\n👤 यूज़र: `{username}`", parse_mode="Markdown", reply_markup=main_menu())
        return

    if is_user_registered(chat_id):
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔑 लॉगिन करें", callback_data="start_login"))
        bot.send_message(chat_id, "👑 *BOT: LIFETIME MEDIA SAVE* 👑\n▬▬▬▬▬▬▬▬▬▬▬▬\n🔥 आपका अकाउंट बना हुआ है। लॉगिन करें:", parse_mode="Markdown", reply_markup=markup)
    else:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📝 नया अकाउंट बनाएं (Register)", callback_data="start_register"))
        bot.send_message(chat_id, "👑 *BOT: LIFETIME MEDIA SAVE* 👑\n▬▬▬▬▬▬▬▬▬▬▬▬\n🔥 स्वागत है! आगे बढ़ने के लिए रजिस्टर करें:", parse_mode="Markdown", reply_markup=markup)

# CALLBACKS (LOGIN/REGISTER BUTTONS)
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    chat_id = call.message.chat.id
    if call.data == "start_register":
        USER_STATES[chat_id] = {'step': 'reg_username'}
        bot.edit_message_text("📝 *रजिस्ट्रेशन*\n\nअपना एक नया **Username** भेजें:", chat_id, call.message.message_id, parse_mode="Markdown")
    elif call.data == "start_login":
        USER_STATES[chat_id] = {'step': 'login_username'}
        bot.edit_message_text("🔑 *लॉगिन*\n\nअपना **Username** भेजें:", chat_id, call.message.message_id, parse_mode="Markdown")

# TEXT AND BUTTON LOGIC
@bot.message_handler(func=lambda message: True)
def handle_text_inputs(message):
    chat_id = message.chat.id
    text = message.text.strip()
    
    # रजिस्ट्रेशन और लॉगिन के इनपुट संभालना
    if chat_id in USER_STATES and 'step' in USER_STATES[chat_id] and USER_STATES[chat_id]['step'].startswith(('reg_', 'login_')):
        state = USER_STATES[chat_id]['step']

        if state == 'reg_username':
            USER_STATES[chat_id]['temp_user'] = text
            USER_STATES[chat_id]['step'] = 'reg_password'
            bot.send_message(chat_id, "🔒 अब अपना **Password** बनाकर भेजें:", parse_mode="Markdown")
        elif state == 'reg_password':
            USER_STATES[chat_id]['temp_pass'] = text
            USER_STATES[chat_id]['step'] = 'reg_confirm_pass'
            bot.send_message(chat_id, "🔄 पासवर्ड दोबारा लिखें (**Confirm Password**):", parse_mode="Markdown")
        elif state == 'reg_confirm_pass':
            if text == USER_STATES[chat_id]['temp_pass']:
                username = USER_STATES[chat_id]['temp_user']
                password = USER_STATES[chat_id]['temp_pass']
                conn = sqlite3.connect('lifetime_media_save_bot.db')
                cursor = conn.cursor()
                cursor.execute("INSERT OR REPLACE INTO users VALUES (?, ?, ?)", (chat_id, username, password))
                cursor.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?)", (chat_id, username))
                conn.commit()
                conn.close()
                bot.send_message(chat_id, f"🎉 *सफलतापूर्वक अकाउंट बन गया!*\n👤 यूज़र: `{username}`", parse_mode="Markdown", reply_markup=main_menu())
                USER_STATES[chat_id] = {}
            else:
                bot.send_message(chat_id, "❌ *पासवर्ड मैच नहीं हुआ!* दोबारा Confirm Password भेजें:")
        
        elif state == 'login_username':
            USER_STATES[chat_id]['temp_user'] = text
            USER_STATES[chat_id]['step'] = 'login_password'
            bot.send_message(chat_id, "🔑 अब अपना **Password** भेजें:", parse_mode="Markdown")
        elif state == 'login_password':
            username = USER_STATES[chat_id]['temp_user']
            password = text
            conn = sqlite3.connect('lifetime_media_save_bot.db')
            cursor = conn.cursor()
            cursor.execute("SELECT password FROM users WHERE chat_id=? AND username=?", (chat_id, username))
            row = cursor.fetchone()
            if row and str(row[0]) == str(password):
                cursor.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?)", (chat_id, username))
                conn.commit()
                bot.send_message(chat_id, f"🔓 *लॉगिन सफल!*\n👤 यूज़र: `{username}`", parse_mode="Markdown", reply_markup=main_menu())
                USER_STATES[chat_id] = {}
            else:
                bot.send_message(chat_id, "❌ *गलत पासवर्ड!* कृपया /start दबाकर दोबारा सही लॉगिन करें।")
                USER_STATES[chat_id] = {}
            conn.close()
        return

    # बिना लॉगिन वाले यूजर को रोकना
    username = get_logged_in_user(chat_id)
    if not username:
        bot.send_message(chat_id, "🔒 कृपया /start दबाकर पहले लॉगिन या रजिस्टर करें।")
        return

    # मुख्य बटन्स की कमांड चेक करना
    if text == "📥 मीडिया सेव करें":
        USER_STATES[chat_id] = {'step': 'waiting_for_media', 'temp_media': []}
        bot.send_message(chat_id, "📥 *मीडिया मोड चालू!* अब आप अपने फोटो/वीडियो भेजें। जब सब भेज लें, तो अंत में लॉक करने के लिए अपना **सीक्रेट कोड** लिखकर सेंड करें।")
        return
    
    elif text == "📤 मीडिया निकालें":
        USER_STATES[chat_id] = {'step': 'waiting_for_code_get'}
        bot.send_message(chat_id, "🔑 मीडिया निकालने के लिए अपना **सीक्रेट कोड** लिखकर भेजें:")
        return

    # मीडिया सेव करने के लिए कोड प्राप्त करना
    current_step = USER_STATES.get(chat_id, {}).get('step')
    
    if current_step == 'waiting_for_media':
        code = text
        media_list = USER_STATES[chat_id].get('temp_media', [])
        if media_list:
            conn = sqlite3.connect('lifetime_media_save_bot.db')
            cursor = conn.cursor()
            for m_type, fid in media_list:
                cursor.execute("INSERT INTO media VALUES (?, ?, ?, ?)", (chat_id, code, m_type, fid))
            conn.commit()
            conn.close()
            bot.send_message(chat_id, f"🎉 *आपका सारा मीडिया सुरक्षित लॉक हो गया!*\n🔑 कोड: `{code}`", parse_mode="Markdown", reply_markup=main_menu())
            USER_STATES[chat_id] = {} # यहाँ पर स्टेट बिल्कुल साफ़ कर दी!
        else:
            bot.send_message(chat_id, "⚠️ आपने कोई फोटो या वीडियो नहीं भेजा। पहले मीडिया भेजें!")

    # मीडिया बाहर निकालने के लिए कोड प्राप्त करना
    elif current_step == 'waiting_for_code_get':
        code = text
        conn = sqlite3.connect('lifetime_media_save_bot.db')
        cursor = conn.cursor()
        cursor.execute("SELECT media_type, file_id FROM media WHERE chat_id=? AND code=?", (chat_id, code))
        rows = cursor.fetchall()
        conn.close()
        
        if rows:
            bot.send_message(chat_id, "📤 *आपका सुरक्षित मीडिया निकाला जा रहा है...*")
            for m_type, fid in rows:
                try:
                    if m_type == 'photo': bot.send_photo(chat_id, fid)
                    elif m_type == 'video': bot.send_video(chat_id, fid)
                except Exception:
                    pass
            USER_STATES[chat_id] = {} # काम पूरा होने पर स्टेट साफ़
        else:
            bot.send_message(chat_id, "❌ इस कोड पर कोई मीडिया नहीं मिला। कृपया सही कोड दोबारा भेजें:")

# PHOTO & VIDEO DETECTOR
@bot.message_handler(content_types=['photo', 'video'])
def handle_media(message):
    chat_id = message.chat.id
    if chat_id in USER_STATES and USER_STATES[chat_id].get('step') == 'waiting_for_media':
        if message.content_type == 'photo': 
            USER_STATES[chat_id]['temp_media'].append(('photo', message.photo[-1].file_id))
        elif message.content_type == 'video': 
            USER_STATES[chat_id]['temp_media'].append(('video', message.video.file_id))
        bot.send_message(chat_id, "✅ *मीडिया लोड हुआ!* और फाइलें भेजें या लॉक करने के लिए अपना कोड लिखकर सेंड करें।")

bot.infinity_polling()
