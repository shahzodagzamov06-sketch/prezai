"""
PrezAI - Ko'p tilli AI Prezentatsiya Generatori
Flask + Anthropic API
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from anthropic import Anthropic
import json, os, hashlib, uuid
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "prezai-secret-2024-change-this")

client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))

# ── Oddiy foydalanuvchi "ma'lumotlar bazasi" (JSON fayl) ──
USERS_FILE = "users.json"

def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE) as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ── Tillar ──
TRANSLATIONS = {
    "uz": {
        "site_name": "PrezAI",
        "tagline": "AI bilan professional prezentatsiya",
        "login": "Kirish",
        "register": "Ro'yxatdan o'tish",
        "logout": "Chiqish",
        "username": "Foydalanuvchi nomi",
        "password": "Parol",
        "email": "Email",
        "topic": "Mavzu",
        "slides": "Slaydlar soni",
        "language": "Til",
        "generate": "Yaratish",
        "generating": "Yaratilmoqda...",
        "download": "Yuklab olish",
        "history": "Tarix",
        "my_presentations": "Mening prezentatsiyalarim",
        "hero_title": "AI bilan chiroyli prezentatsiya yarating",
        "hero_sub": "O'zbek, Rus va Ingliz tillarida. Barcha soha va mavzular bo'yicha.",
        "get_started": "Boshlash",
        "slide_count": "Nechta slayd?",
        "tone": "Uslub",
        "tone_professional": "Professional",
        "tone_creative": "Ijodiy",
        "tone_academic": "Akademik",
        "tone_simple": "Oddiy",
        "error_fill": "Barcha maydonlarni to'ldiring",
        "error_login": "Noto'g'ri ma'lumotlar",
        "error_exists": "Bu foydalanuvchi allaqachon mavjud",
        "success_register": "Muvaffaqiyatli ro'yxatdan o'tdingiz!",
        "dashboard": "Bosh sahifa",
        "new_presentation": "Yangi prezentatsiya",
        "no_presentations": "Hali prezentatsiya yo'q",
        "created_at": "Yaratilgan",
        "view": "Ko'rish",
        "delete": "O'chirish",
        "fields_required": "Barcha maydonlar to'ldirilishi kerak",
        "char_min": "Mavzu kamida 3 ta belgi bo'lishi kerak",
    },
    "ru": {
        "site_name": "PrezAI",
        "tagline": "Профессиональные презентации с AI",
        "login": "Войти",
        "register": "Регистрация",
        "logout": "Выйти",
        "username": "Имя пользователя",
        "password": "Пароль",
        "email": "Email",
        "topic": "Тема",
        "slides": "Количество слайдов",
        "language": "Язык",
        "generate": "Создать",
        "generating": "Создаётся...",
        "download": "Скачать",
        "history": "История",
        "my_presentations": "Мои презентации",
        "hero_title": "Создавайте красивые презентации с AI",
        "hero_sub": "На узбекском, русском и английском. По любой теме и отрасли.",
        "get_started": "Начать",
        "slide_count": "Сколько слайдов?",
        "tone": "Стиль",
        "tone_professional": "Профессиональный",
        "tone_creative": "Творческий",
        "tone_academic": "Академический",
        "tone_simple": "Простой",
        "error_fill": "Заполните все поля",
        "error_login": "Неверные данные",
        "error_exists": "Пользователь уже существует",
        "success_register": "Успешно зарегистрированы!",
        "dashboard": "Главная",
        "new_presentation": "Новая презентация",
        "no_presentations": "Презентаций пока нет",
        "created_at": "Создано",
        "view": "Просмотр",
        "delete": "Удалить",
        "fields_required": "Все поля обязательны",
        "char_min": "Тема должна содержать минимум 3 символа",
    },
    "en": {
        "site_name": "PrezAI",
        "tagline": "Professional presentations with AI",
        "login": "Login",
        "register": "Register",
        "logout": "Logout",
        "username": "Username",
        "password": "Password",
        "email": "Email",
        "topic": "Topic",
        "slides": "Number of slides",
        "language": "Language",
        "generate": "Generate",
        "generating": "Generating...",
        "download": "Download",
        "history": "History",
        "my_presentations": "My Presentations",
        "hero_title": "Create beautiful presentations with AI",
        "hero_sub": "In Uzbek, Russian and English. For any topic and industry.",
        "get_started": "Get Started",
        "slide_count": "How many slides?",
        "tone": "Tone",
        "tone_professional": "Professional",
        "tone_creative": "Creative",
        "tone_academic": "Academic",
        "tone_simple": "Simple",
        "error_fill": "Fill in all fields",
        "error_login": "Invalid credentials",
        "error_exists": "User already exists",
        "success_register": "Successfully registered!",
        "dashboard": "Dashboard",
        "new_presentation": "New Presentation",
        "no_presentations": "No presentations yet",
        "created_at": "Created",
        "view": "View",
        "delete": "Delete",
        "fields_required": "All fields are required",
        "char_min": "Topic must be at least 3 characters",
    }
}

def t(key):
    lang = session.get("lang", "uz")
    return TRANSLATIONS.get(lang, TRANSLATIONS["uz"]).get(key, key)

def get_lang():
    return session.get("lang", "uz")

# ────────────────────────────────────────────
# ROUTES
# ────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html", t=t, lang=get_lang(), logged_in="user" in session)

@app.route("/set-lang/<lang>")
def set_lang(lang):
    if lang in ["uz", "ru", "en"]:
        session["lang"] = lang
    return redirect(request.referrer or "/")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        data = request.get_json()
        username = data.get("username", "").strip()
        password = data.get("password", "").strip()
        email = data.get("email", "").strip()

        if not all([username, password, email]):
            return jsonify({"error": t("fields_required")}), 400

        users = load_users()
        if username in users:
            return jsonify({"error": t("error_exists")}), 400

        users[username] = {
            "password": hash_password(password),
            "email": email,
            "created": datetime.now().isoformat(),
            "presentations": []
        }
        save_users(users)
        session["user"] = username
        return jsonify({"success": True})

    return render_template("auth.html", mode="register", t=t, lang=get_lang())

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        data = request.get_json()
        username = data.get("username", "").strip()
        password = data.get("password", "").strip()

        if not all([username, password]):
            return jsonify({"error": t("fields_required")}), 400

        users = load_users()
        user = users.get(username)
        if not user or user["password"] != hash_password(password):
            return jsonify({"error": t("error_login")}), 401

        session["user"] = username
        return jsonify({"success": True})

    return render_template("auth.html", mode="login", t=t, lang=get_lang())

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")
    users = load_users()
    user_data = users.get(session["user"], {})
    presentations = user_data.get("presentations", [])
    presentations = sorted(presentations, key=lambda x: x.get("created", ""), reverse=True)
    return render_template("dashboard.html", t=t, lang=get_lang(),
                           username=session["user"], presentations=presentations)

@app.route("/generate", methods=["GET", "POST"])
def generate():
    if "user" not in session:
        return redirect("/login")

    if request.method == "GET":
        return render_template("generate.html", t=t, lang=get_lang(), username=session["user"])

    data = request.get_json()
    topic = data.get("topic", "").strip()
    slide_count = int(data.get("slides", 8))
    lang = data.get("lang", "uz")
    tone = data.get("tone", "professional")

    if not topic or len(topic) < 3:
        return jsonify({"error": t("char_min")}), 400

    slide_count = max(3, min(slide_count, 20))

    lang_names = {"uz": "O'zbek", "ru": "Rus", "en": "Ingliz"}
    tone_names = {"professional": "professional", "creative": "ijodiy/creative",
                  "academic": "akademik/academic", "simple": "oddiy/simple"}

    prompt = f"""Siz professional prezentatsiya mutaxassisisiniz. Quyidagi prezentatsiyani yarating:

Mavzu: {topic}
Slaydlar soni: {slide_count}
Til: {lang_names.get(lang, "O'zbek")} tili
Uslub: {tone_names.get(tone, "professional")}

Faqat JSON formatida qaytaring, boshqa hech narsa yozmang:

{{
  "title": "Prezentatsiya sarlavhasi",
  "subtitle": "Qisqa tavsif",
  "slides": [
    {{
      "slide_number": 1,
      "title": "Slayd sarlavhasi",
      "content": ["Nuqta 1", "Nuqta 2", "Nuqta 3"],
      "speaker_notes": "Spiker uchun izoh",
      "slide_type": "intro"
    }}
  ],
  "conclusion": "Xulosa va qo'shimcha eslatma"
}}

slide_type qiymatlari: intro, content, data, quote, conclusion
Har bir slaydda 3-5 ta aniq, foydali nuqta bo'lsin.
Barcha matn {lang_names.get(lang, "O'zbek")} tilida bo'lsin."""

    try:
        response = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}]
        )
        raw = response.content[0].text.strip()

        # JSON tozalash
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0].strip()

        presentation_data = json.loads(raw)

        # Saqlash
        pres_id = str(uuid.uuid4())[:8]
        users = load_users()
        pres_entry = {
            "id": pres_id,
            "topic": topic,
            "title": presentation_data.get("title", topic),
            "slides": slide_count,
            "lang": lang,
            "tone": tone,
            "created": datetime.now().isoformat(),
            "data": presentation_data
        }
        users[session["user"]]["presentations"].append(pres_entry)
        save_users(users)

        return jsonify({"success": True, "id": pres_id, "data": presentation_data})

    except json.JSONDecodeError:
        return jsonify({"error": "AI javobini tahlil qilishda xato. Qayta urinib ko'ring."}), 500
    except Exception as e:
        return jsonify({"error": f"Xato: {str(e)}"}), 500

@app.route("/presentation/<pres_id>")
def view_presentation(pres_id):
    if "user" not in session:
        return redirect("/login")
    users = load_users()
    presentations = users.get(session["user"], {}).get("presentations", [])
    pres = next((p for p in presentations if p["id"] == pres_id), None)
    if not pres:
        return redirect("/dashboard")
    return render_template("presentation.html", t=t, lang=get_lang(),
                           pres=pres, data=pres["data"])

@app.route("/delete/<pres_id>", methods=["POST"])
def delete_presentation(pres_id):
    if "user" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    users = load_users()
    user = session["user"]
    users[user]["presentations"] = [
        p for p in users[user].get("presentations", []) if p["id"] != pres_id
    ]
    save_users(users)
    return jsonify({"success": True})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
