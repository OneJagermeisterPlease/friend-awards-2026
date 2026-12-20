import random

from .bot_notices import enqueue
from .models_bonus import WelcomeReceipt

GREETINGS = (
    "Здарова, {name}! Я Еж Еблан, и я тебя ждал, сука, как ёжик ждёт тумана. Проходи, голосуй, не разъёбывай пьедестал",
    "Опа, {name} подъехал! Еж Еблан одобряет. Фейсконтроль пройден, иголки убраны, можешь заходить, охуенный ты наш",
    "{name}, бля, наконец-то! Без тебя тут было скучно, как в норе без интернета. Заходи и расставляй топ-3, только честно, я всё вижу, у меня глаза-бусинки",
    "Добро пожаловать, {name}! Ты в списке избранных, а это тебе не хуй собачий. Еж Еблан лично проверил твой паспорт и твою жопу. Всё чисто, проходи",
    "Ну привет, {name}. Еж Еблан тут главный, но сегодня твой день. Голосуй с умом, а то ночью приду и наколю",
    "{name} в здании! Еж Еблан достал праздничные иголки. Номинации ждут, претенденты потеют, погнали нахуй.",
)
ADMIN_GREETINGS = (
    "Админ {name} на базе! Еж Еблан встаёт по стойке смирно и прячет косяки под иголки. Командуй, начальник, ебланы под контролем.",
)


def choose_greeting(first_name, username, admin=False):
    name = (first_name or "").strip() or f"@{(username or '').lstrip('@')}"
    return random.choice(ADMIN_GREETINGS if admin else GREETINGS).format(name=name)


def greet(db, user, name, username, admin):
    text = choose_greeting(name, username, admin)
    user.login_greeting = text
    if db.get(WelcomeReceipt, user.id) is None:
        enqueue(db, user.subject, text, "welcome")
        db.add(WelcomeReceipt(user_id=user.id))
