import os
import re
import secrets
import sqlite3
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

from games import MAX_BET, STARTING_BALANCE, play_dice, play_slots


ROOT = Path(__file__).parent
if os.environ.get("VERCEL"):
    DATABASE = "/tmp/bbcasino.sqlite3"
else:
    DATABASE = os.environ.get("DATABASE_PATH", str(ROOT / "instance" / "bbcasino.sqlite3"))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["DATABASE"] = DATABASE
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
CSRFProtect(app)

TRANSLATIONS = {
    "ru": {
        "language_label": "Язык", "games": "Игры", "history": "История", "profile": "Профиль",
        "login": "Войти", "logout": "Выйти", "register": "Создать аккаунт",
        "welcome": "Добро пожаловать в BBCasino", "motto": "Удача любит смелых.",
        "virtual_currency": "Виртуальная валюта",
        "about_title": "О проекте",
        "about_text": "BBCasino — учебный симулятор казино. Изучайте игровые механики, используя только виртуальные ₸.",
        "process_title": "Как это работает",
        "process_note": "Три простых шага — и можно начать игру.",
        "process_account": "Создайте аккаунт и получите стартовый баланс.",
        "process_play": "Выберите слоты или кубик и сделайте виртуальную ставку.",
        "process_result": "Смотрите новый баланс и историю операций.",
        "projects_note": "В симуляторе доступны два игровых режима.",
        "safety_title": "Безопасная учебная игра",
        "real_money": "Реальные деньги",
        "tagline": "Атмосфера казино. Играйте только на виртуальные тенге.",
        "no_real_money": "Без реальных денег, платежей и вывода средств.",
        "create_account": "Создать аккаунт", "starting_balance": "Стартовый баланс",
        "disclaimer": "Виртуальные ₸ не имеют денежной стоимости и не обмениваются на товары или услуги.",
        "login_title": "Вход в аккаунт", "register_title": "Регистрация",
        "username_label": "Имя пользователя", "password_label": "Пароль",
        "repeat_password": "Повторите пароль", "need_account": "Нет аккаунта?",
        "have_account": "Уже есть аккаунт?", "games_title": "Игровой зал",
        "greeting": "Добро пожаловать", "balance": "Ваш баланс",
        "refill": "Получить 5 000 ₸", "rules": "Правила", "slots": "Золотые слоты",
        "slots_description": "Три барабана. Соберите одинаковые символы, чтобы выиграть.",
        "slots_rules": "Два совпадения: ×1. Три: ×4. Три ⭐: ×5.",
        "dice": "Высокий / низкий", "dice_description": "Угадайте диапазон числа на кубике.",
        "dice_rules": "Низкий: 1–3. Высокий: 4–6. Верный ответ: ×2.",
        "wager": "Ставка, виртуальные ₸", "spin": "Крутить барабаны",
        "roll_low": "Низкий · 1–3", "roll_high": "Высокий · 4–6", "play": "Играть",
        "disclaimer_title": "Только учебная игра", "history_title": "История операций",
        "history_empty": "Операций пока нет.", "date": "Дата и время",
        "operation": "Операция", "change": "Изменение", "balance_after": "Баланс после",
        "starting_credit": "Стартовый баланс", "refill_credit": "Демо-пополнение",
        "game_round": "Игровой раунд", "stake_label": "Ставка",
        "profile_title": "Личный кабинет", "rounds_played": "Раундов сыграно",
        "rounds_won": "Раундов с выигрышем", "net_result": "Общий результат",
        "account_name": "Имя пользователя", "registered": "Дата регистрации",
        "data_notice": "Данные аккаунта хранятся в SQLite.", "footer": "Учебный симулятор · Только виртуальные ₸",
        "username_error": "Имя должно содержать 3–20 букв, цифр или знаков _ -.",
        "password_error": "Пароль должен содержать не менее 8 символов.",
        "password_mismatch": "Пароли не совпадают.", "username_taken": "Это имя уже занято.",
        "invalid_login": "Неверное имя пользователя или пароль.",
        "registered_message": "Аккаунт создан. Начислено 10 000 виртуальных ₸.",
        "login_message": "Вы вошли в аккаунт.", "logout_message": "Вы вышли из аккаунта.",
        "refill_message": "Начислено 5 000 виртуальных ₸.",
        "wager_error": "Ставка должна быть целым числом от 1 до {maximum}.",
        "balance_error": "На балансе недостаточно виртуальных ₸.",
        "choice_error": "Выберите низкий или высокий результат.",
        "round_win": "Вы выиграли", "round_near": "Есть совпадение",
        "round_loss": "Нет совпадений", "dice_win": "Вы угадали",
        "dice_loss": "Не угадали", "slots_result": "Слоты: {symbols}",
        "dice_result": "На кубике выпало {roll}",
        "result_message": "{outcome}. Возврат: {payout} ₸. Баланс изменился на {net} ₸.",
    },
    "kk": {
        "language_label": "Тіл", "games": "Ойындар", "history": "Тарих", "profile": "Профиль",
        "login": "Кіру", "logout": "Шығу", "register": "Тіркелу",
        "welcome": "BBCasino-ға қош келдіңіз", "motto": "Сәттілік батылдарды жақсы көреді.",
        "virtual_currency": "Виртуалды валюта",
        "about_title": "Жоба туралы",
        "about_text": "BBCasino — оқу казино симуляторы. Ойын механикасын тек виртуалды ₸ қолданып үйреніңіз.",
        "process_title": "Бұл қалай жұмыс істейді",
        "process_note": "Үш қарапайым қадам — ойынды бастауға дайынсыз.",
        "process_account": "Аккаунт ашып, бастапқы баланс алыңыз.",
        "process_play": "Слотты немесе сүйекті таңдап, виртуалды ставка жасаңыз.",
        "process_result": "Жаңа баланс пен операциялар тарихын көріңіз.",
        "projects_note": "Симуляторда екі ойын режимі бар.",
        "safety_title": "Қауіпсіз оқу ойыны",
        "real_money": "Нақты ақша",
        "tagline": "Казино атмосферасы. Тек виртуалды теңгемен ойнаңыз.",
        "no_real_money": "Нақты ақша, төлемдер және қаражатты шығару жоқ.",
        "create_account": "Аккаунт ашу", "starting_balance": "Бастапқы баланс",
        "disclaimer": "Виртуалды ₸ ақша құнына ие емес және тауарға айырбасталмайды.",
        "login_title": "Аккаунтқа кіру", "register_title": "Тіркелу",
        "username_label": "Пайдаланушы аты", "password_label": "Құпиясөз",
        "repeat_password": "Құпиясөзді қайталаңыз", "need_account": "Аккаунтыңыз жоқ па?",
        "have_account": "Аккаунтыңыз бар ма?", "games_title": "Ойын залы",
        "greeting": "Қош келдіңіз", "balance": "Балансыңыз",
        "refill": "5 000 ₸ алу", "rules": "Ережелер", "slots": "Алтын слоттар",
        "slots_description": "Үш барабан. Ұту үшін бірдей таңбаларды жинаңыз.",
        "slots_rules": "Екі сәйкестік: ×1. Үшеуі: ×4. Үш ⭐: ×5.",
        "dice": "Жоғары / төмен", "dice_description": "Сүйектегі сан аралығын табыңыз.",
        "dice_rules": "Төмен: 1–3. Жоғары: 4–6. Дұрыс жауап: ×2.",
        "wager": "Ставка, виртуалды ₸", "spin": "Барабандарды айналдыру",
        "roll_low": "Төмен · 1–3", "roll_high": "Жоғары · 4–6", "play": "Ойнау",
        "disclaimer_title": "Тек оқу ойыны", "history_title": "Операциялар тарихы",
        "history_empty": "Әзірше операциялар жоқ.", "date": "Күні мен уақыты",
        "operation": "Операция", "change": "Өзгеріс", "balance_after": "Операциядан кейінгі баланс",
        "starting_credit": "Бастапқы баланс", "refill_credit": "Демо толықтыру",
        "game_round": "Ойын раунды", "stake_label": "Ставка",
        "profile_title": "Жеке кабинет", "rounds_played": "Ойналған раундтар",
        "rounds_won": "Ұтысты раундтар", "net_result": "Жалпы нәтиже",
        "account_name": "Пайдаланушы аты", "registered": "Тіркелген күні",
        "data_notice": "Аккаунт деректері SQLite-та сақталады.", "footer": "Оқу симуляторы · Тек виртуалды ₸",
        "username_error": "Аты 3–20 әріптен, саннан немесе _ - таңбасынан тұруы керек.",
        "password_error": "Құпиясөз кемінде 8 таңбадан тұруы керек.",
        "password_mismatch": "Құпиясөздер сәйкес емес.", "username_taken": "Бұл ат бос емес.",
        "invalid_login": "Пайдаланушы аты немесе құпиясөз қате.",
        "registered_message": "Аккаунт ашылды. 10 000 виртуалды ₸ қосылды.",
        "login_message": "Аккаунтқа кірдіңіз.", "logout_message": "Аккаунттан шықтыңыз.",
        "refill_message": "5 000 виртуалды ₸ қосылды.",
        "wager_error": "Ставка 1 мен {maximum} аралығындағы бүтін сан болуы керек.",
        "balance_error": "Баланста виртуалды ₸ жеткіліксіз.",
        "choice_error": "Төмен немесе жоғары нәтижені таңдаңыз.",
        "round_win": "Ұттыңыз", "round_near": "Сәйкестік бар",
        "round_loss": "Сәйкестік жоқ", "dice_win": "Дұрыс таптыңыз",
        "dice_loss": "Таба алмадыңыз", "slots_result": "Слоттар: {symbols}",
        "dice_result": "Сүйекте {roll} саны түсті",
        "result_message": "{outcome}. Қайтарым: {payout} ₸. Баланс {net} ₸ өзгерді.",
    },
    "en": {
        "language_label": "Language", "games": "Games", "history": "History", "profile": "Profile",
        "login": "Sign in", "logout": "Sign out", "register": "Create account",
        "welcome": "Welcome to BBCasino", "motto": "Fortune favors the bold.",
        "virtual_currency": "Virtual currency",
        "about_title": "About the project",
        "about_text": "BBCasino is an educational casino simulator. Explore game mechanics using virtual ₸ only.",
        "process_title": "How it works",
        "process_note": "Three simple steps to start playing.",
        "process_account": "Create an account and receive a starting balance.",
        "process_play": "Choose slots or dice and place a virtual wager.",
        "process_result": "View your new balance and transaction history.",
        "projects_note": "The simulator includes two game modes.",
        "safety_title": "Safe educational game",
        "real_money": "Real money",
        "tagline": "Casino atmosphere. Play with virtual tenge only.",
        "no_real_money": "No real money, payments, or withdrawals.",
        "create_account": "Create account", "starting_balance": "Starting balance",
        "disclaimer": "Virtual ₸ have no monetary value and cannot be exchanged for goods or services.",
        "login_title": "Sign in", "register_title": "Create an account",
        "username_label": "Username", "password_label": "Password",
        "repeat_password": "Repeat password", "need_account": "New here?",
        "have_account": "Already have an account?", "games_title": "Game room",
        "greeting": "Welcome", "balance": "Your balance",
        "refill": "Claim 5,000 ₸", "rules": "Rules", "slots": "Golden Slots",
        "slots_description": "Three reels. Match symbols to win.",
        "slots_rules": "Two matches: ×1. Three: ×4. Three ⭐: ×5.",
        "dice": "High / Low", "dice_description": "Guess the dice range.",
        "dice_rules": "Low: 1–3. High: 4–6. Correct guess: ×2.",
        "wager": "Stake, virtual ₸", "spin": "Spin the reels",
        "roll_low": "Low · 1–3", "roll_high": "High · 4–6", "play": "Play",
        "disclaimer_title": "For learning only", "history_title": "Transaction history",
        "history_empty": "No transactions yet.", "date": "Date and time",
        "operation": "Operation", "change": "Change", "balance_after": "Balance after",
        "starting_credit": "Starting balance", "refill_credit": "Demo top-up",
        "game_round": "Game round", "stake_label": "Stake",
        "profile_title": "Your profile", "rounds_played": "Rounds played",
        "rounds_won": "Winning rounds", "net_result": "Net result",
        "account_name": "Username", "registered": "Registration date",
        "data_notice": "Account data is saved in SQLite.", "footer": "Educational simulator · Virtual ₸ only",
        "username_error": "Use 3–20 letters, digits, underscores, or hyphens.",
        "password_error": "Password must contain at least 8 characters.",
        "password_mismatch": "Passwords do not match.", "username_taken": "That username is taken.",
        "invalid_login": "Incorrect username or password.",
        "registered_message": "Account created. 10,000 virtual ₸ credited.",
        "login_message": "You are signed in.", "logout_message": "You are signed out.",
        "refill_message": "5,000 virtual ₸ added.",
        "wager_error": "Stake must be a whole number from 1 to {maximum}.",
        "balance_error": "Not enough virtual ₸ in your balance.",
        "choice_error": "Choose Low or High.",
        "round_win": "You won", "round_near": "A match",
        "round_loss": "No matches", "dice_win": "Correct guess",
        "dice_loss": "Wrong guess", "slots_result": "Slots: {symbols}",
        "dice_result": "The die landed on {roll}",
        "result_message": "{outcome}. Payout: {payout} ₸. Balance change: {net} ₸.",
    },
}


def translate(key, language=None, **values):
    language = language or session.get("language", "ru")
    text = TRANSLATIONS.get(language, TRANSLATIONS["ru"]).get(key, key)
    return text.format(**values) if values else text


@app.context_processor
def add_template_values():
    language = session.get("language", "ru")
    values = TRANSLATIONS[language].copy()
    values["current_language"] = language
    values["translations"] = TRANSLATIONS[language]
    return values


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def initialize_database():
    database = app.config["DATABASE"]
    Path(database).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database)
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            balance INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            kind TEXT NOT NULL,
            game_code TEXT,
            result_code TEXT,
            result_detail TEXT,
            stake INTEGER NOT NULL DEFAULT 0,
            amount INTEGER NOT NULL,
            balance_after INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    connection.close()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def login_required(view):
    @wraps(view)
    def check_login(*args, **kwargs):
        if not g.user:
            flash(translate("invalid_login"), "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return check_login


@app.before_request
def load_user():
    user_id = session.get("user_id")
    g.user = None
    if user_id:
        g.user = get_db().execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()


@app.teardown_appcontext
def close_database(_error=None):
    connection = g.pop("db", None)
    if connection:
        connection.close()


@app.get("/")
def index():
    if g.user:
        return redirect(url_for("games_page"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    username = request.form.get("username", "").strip()
    if request.method == "POST":
        password = request.form.get("password", "")
        repeated_password = request.form.get("repeat_password", "")

        if not re.fullmatch(r"[\w-]{3,20}", username):
            flash(translate("username_error"), "error")
        elif len(password) < 8:
            flash(translate("password_error"), "error")
        elif password != repeated_password:
            flash(translate("password_mismatch"), "error")
        else:
            created_at = now()
            try:
                cursor = get_db().execute(
                    "INSERT INTO users (username, password_hash, balance, created_at) VALUES (?, ?, ?, ?)",
                    (username, generate_password_hash(password), STARTING_BALANCE, created_at),
                )
                user_id = cursor.lastrowid
                get_db().execute(
                    """INSERT INTO transactions
                       (user_id, kind, amount, balance_after, created_at)
                       VALUES (?, 'starting', ?, ?, ?)""",
                    (user_id, STARTING_BALANCE, STARTING_BALANCE, created_at),
                )
                get_db().commit()
            except sqlite3.IntegrityError:
                get_db().rollback()
                flash(translate("username_taken"), "error")
            else:
                session.clear()
                session["user_id"] = user_id
                flash(translate("registered_message"), "success")
                return redirect(url_for("games_page"))

    return render_template("auth.html", mode="register", username=username)


@app.route("/login", methods=["GET", "POST"])
def login():
    username = request.form.get("username", "").strip()
    if request.method == "POST":
        user = get_db().execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        password = request.form.get("password", "")

        if not user or not check_password_hash(user["password_hash"], password):
            flash(translate("invalid_login"), "error")
        else:
            session.clear()
            session["user_id"] = user["id"]
            flash(translate("login_message"), "success")
            return redirect(url_for("games_page"))

    return render_template("auth.html", mode="login", username=username)


@app.post("/logout")
@login_required
def logout():
    language = session.get("language", "ru")
    session.clear()
    flash(translate("logout_message", language), "success")
    return redirect(url_for("index"))


@app.post("/language")
def change_language():
    language = request.form.get("language")
    if language not in TRANSLATIONS:
        abort(400)
    session["language"] = language

    next_page = request.form.get("next", "/")
    if not next_page.startswith("/") or next_page.startswith("//"):
        next_page = "/"
    return redirect(next_page)


@app.get("/games")
@login_required
def games_page():
    return render_template("games.html")


@app.post("/refill")
@login_required
def refill():
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    db.execute("UPDATE users SET balance = balance + 5000 WHERE id = ?", (g.user["id"],))
    balance = db.execute(
        "SELECT balance FROM users WHERE id = ?", (g.user["id"],)
    ).fetchone()["balance"]
    db.execute(
        """INSERT INTO transactions
           (user_id, kind, amount, balance_after, created_at)
           VALUES (?, 'refill', 5000, ?, ?)""",
        (g.user["id"], balance, now()),
    )
    db.commit()
    flash(translate("refill_message"), "success")
    return redirect(url_for("games_page"))


@app.post("/game/<game_code>")
@login_required
def play_game(game_code):
    if game_code not in {"slots", "dice"}:
        abort(404)

    raw_stake = request.form.get("stake", "")
    if not raw_stake.isdecimal() or not 1 <= int(raw_stake) <= MAX_BET:
        flash(translate("wager_error", maximum=MAX_BET), "error")
        return redirect(url_for("games_page"))
    stake = int(raw_stake)

    try:
        if game_code == "slots":
            result = play_slots()
            detail = translate("slots_result", symbols=result["detail"])
        else:
            result = play_dice(request.form.get("choice", ""))
            detail = translate("dice_result", roll=result["detail"])
    except ValueError:
        flash(translate("choice_error"), "error")
        return redirect(url_for("games_page"))

    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    balance = db.execute(
        "SELECT balance FROM users WHERE id = ?", (g.user["id"],)
    ).fetchone()["balance"]
    if stake > balance:
        db.rollback()
        flash(translate("balance_error"), "error")
        return redirect(url_for("games_page"))

    payout = stake * result["multiplier"]
    change = payout - stake
    balance += change
    db.execute("UPDATE users SET balance = ? WHERE id = ?", (balance, g.user["id"]))
    db.execute(
        """INSERT INTO transactions
           (user_id, kind, game_code, result_code, result_detail, stake,
            amount, balance_after, created_at)
           VALUES (?, 'game', ?, ?, ?, ?, ?, ?, ?)""",
        (
            g.user["id"], game_code, result["result_code"], result["detail"],
            stake, change, balance, now(),
        ),
    )
    db.commit()

    outcome = translate(result["result_code"])
    message = translate(
        "result_message",
        outcome=f"{detail} — {outcome}",
        payout=f"{payout:,}".replace(",", " "),
        net=f"{change:+,}".replace(",", " "),
    )
    flash(message, "success" if change >= 0 else "error")
    return redirect(url_for("games_page"))


@app.get("/history")
@login_required
def history():
    transactions = get_db().execute(
        "SELECT * FROM transactions WHERE user_id = ? ORDER BY id DESC LIMIT 100",
        (g.user["id"],),
    ).fetchall()
    return render_template("history.html", transactions=transactions)


@app.get("/profile")
@login_required
def profile():
    stats = get_db().execute(
        """SELECT COUNT(*) AS played,
                  COALESCE(SUM(amount > 0), 0) AS won,
                  COALESCE(SUM(amount), 0) AS net
           FROM transactions WHERE user_id = ? AND kind = 'game'""",
        (g.user["id"],),
    ).fetchone()
    return render_template("profile.html", stats=stats)


initialize_database()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
