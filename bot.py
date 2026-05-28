import asyncio
import logging
from datetime import datetime, timedelta
from pathlib import Path
import random

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
import aiosqlite

TOKEN = "8941579224:AAFb9If-vJqYPxwzDrO8jCIfvfVibGWQMFs"
DB_PATH = Path(__file__).parent / "godmode.db"

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

WEEKDAYS_RU = {
    0: "понедельник", 1: "вторник", 2: "среда",
    3: "четверг", 4: "пятница", 5: "суббота", 6: "воскресенье",
}
MONTHS_RU = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря",
}

def today_str():
    now = datetime.now()
    return f"Сейчас: <b>{now.day} {MONTHS_RU[now.month]}, {WEEKDAYS_RU[now.weekday()]}</b>"

def started_at_str(started_at):
    if not started_at:
        return ""
    try:
        dt = datetime.fromisoformat(started_at)
        return f"Начало: <b>{dt.day} {MONTHS_RU[dt.month]} {dt.year}</b>"
    except Exception:
        return ""

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 1. БАЗОВЫЙ ТРЕНИНГ "GOD MODE" (30 дней)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CORE_TRAINING = {
    1:  {"title": "Осознание", "text": "Ты живёшь на автопилоте. Алгоритмы решают, что ты видишь. Реклама решает, что ты хочешь. Окружение решает, кем ты стать. \n\nСегодня просто наблюдай. Не меняй ничего. Просто запиши: сколько времени ты провёл в телефоне, сколько раз отвлёкся, что ел, во сколько лёг."},
    2:  {"title": "Энергия — причина всего", "text": "Всё в твоей жизни — следствие твоей энергии. Деньги, здоровье, отношения — всё завязано на энергии. \n\nЗадание: выпей 2 литра воды, сделай 10-минутную зарядку, не ешь после 19:00. Завтра оцени разницу."},
    3:  {"title": "Фокус внимания", "text": "Ты — это то, на чём ты держишь фокус. \n\nСегодня: 2 часа deep work без телефона. Поставь таймер. Убери телефон в другую комнату. Если отвлёкся — вернись."},
    4:  {"title": "Утренний ритуал", "text": "Первые 30 минут после пробуждения задают тон всему дню. \n\nСоздай свой утренний ритуал:\n1. Стакан воды\n2. Зарядка 5-10 мин\n3. Душ (холодный в конце)\n4. Запись целей на день\n5. 10 минут чтения/медитации"},
    5:  {"title": "Система подавления", "text": "Матрица — это система подавления. Тебя держат в страхе, новостях, соцсетях. \n\nЗадание: Полный digital detox на 4 часа. Никаких новостей, соцсетей, ютуба. Только ты и тишина."},
    6:  {"title": "Режим дня", "text": "Твой режим — твой фундамент. Без режима нет энергии. Без энергии нет результатов. \n\nЗадание: Ложись спать до 23:00. Встань до 6:30. Ешь в одно и то же время."},
    7:  {"title": "Ментальные модели", "text": "Большинство живёт в серой, пессимистичной, скептической картине мира. Если ты постоянно думаешь о негативе — как в твоей жизни появится что-то позитивное?\n\nЗадание: Запиши 3 вещи, за которые ты благодарен. Каждый день."},
    8:  {"title": "Дисциплина > Мотивация", "text": "Мотивация — это топливо. Дисциплина — это двигатель. Когда топливо кончится, двигатель должен работать дальше. \n\nСегодня сделай то, что откладывал дольше всего."},
    9:  {"title": "Глубокий фокус", "text": "В 2026 году посмотреть фильм целиком не отвлекаясь — пик фокуса. \n\nЗадание: 4 часа глубокой работы без единого отвлечения. +30 минут прогулки без телефона."},
    10: {"title": "Окружение", "text": "Ты — среднее арифметическое 5 людей, с которыми проводишь больше всего времени. \n\nЗадание: Перепиши свой круг общения. Кто тянет тебя вниз? А кто вверх? Сделай выводы."},
    11: {"title": "Здоровье и тело", "text": "Здоровое тело — основа высокого уровня энергии. Без энергии ты не сможешь ничего. \n\nСегодня: тренировка 30 минут. 2 литра воды. Никакого сахара. Лёг спать до 22:30."},
    12: {"title": "Дофаминовый детокс", "text": "Дофамин — валюта внимания. Соцсети, рилсы, тикток — сжигают твой дофамин. \n\nЗадание: 24 часа без соцсетей, ютуб-шортс, тиктока, игр. Замени на книгу, прогулку, спорт."},
    13: {"title": "Привычки", "text": "Ты не можешь изменить жизнь за один день. Но ты можешь изменить одну привычку. Одна привычка = маленькая победа. 30 маленьких побед = новая жизнь. \n\nВыбери 1 привычку и делай её 30 дней."},
    14: {"title": "Прокрастинация", "text": "Прокрастинация — это не лень. Это перегрузка. \n\nПравило 5 секунд: как только решил что-то сделать — считай 5-4-3-2-1 и делай. Не дай мозгу передумать."},
    15: {"title": "Финансовая осознанность", "text": "Деньги — это энергия. Если ты не управляешь деньгами — они управляют тобой. \n\nСегодня: запиши ВСЕ свои расходы за последнюю неделю. Подсчитай. Ты удивишься."},
    16: {"title": "Новые навыки", "text": "Твой текущий уровень дохода — следствие твоих текущих навыков. Хочешь больше — учись. \n\n1 час в день на новый навык. Через 90 дней ты станешь экспертом."},
    17: {"title": "Страх и действие", "text": "Страх — это индикатор роста. Если тебе страшно — ты на правильном пути. \n\nСделай сегодня что-то, чего боишься. Маленький шаг."},
    18: {"title": "Тестостероновый буст", "text": "Тестостерон — гормон победителей. \n\nНатуральные способы повысить:\n• Силовые тренировки\n• Холодный душ\n• Достаток сна\n• Минимум сахара\n• Победа каждый день (маленькая)"},
    19: {"title": "Deep Work", "text": "Deep Work = способность работать без отвлечений на пределе когнитивных способностей. \n\n2 блока deep work в день:\n• 7:00-11:00\n• 13:00-16:30\n\nМежду ними — обед, прогулка, сон."},
    20: {"title": "Самодисциплина", "text": "Дисциплина — это выбор. Каждый день ты выбираешь: сделать или не сделать. \n\nСегодня: 7-дневный спринт дисциплины. День 1: встать на час раньше, холодный душ, самая сложная задача — первой."},
    21: {"title": "Биохакинг", "text": "Оптимизируй своё тело и мозг.\n\nБазовый протокол:\n• D3 + K2 + магний\n• Омега-3\n• Цинк\n• Тренировки 4-6 раз/нед\n• Сон 7-8 часов\n• Интервальное голодание 16/8"},
    22: {"title": "Цели и планирование", "text": "Без целей ты как корабль без руля. \n\nЗадание: Запиши цели: \n• На месяц\n• На год\n• На 5 лет\n• На жизнь\n\nРазбей на маленькие шаги."},
    23: {"title": "Коммуникация", "text": "Твоя способность коммуницировать определяет 80% твоего успеха. \n\nСегодня: Напиши 1 человеку, который может изменить твою жизнь. Предложи ценность."},
    24: {"title": "Диджитал детокс", "text": "30 дней диджитал детокса. \n\nПравила:\n• Удали все ненужные приложения\n• Выключи уведомления (кроме звонков)\n• 1 час без экрана перед сном\n• Проверяй соцсети 2 раза в день по 10 минут"},
    25: {"title": "Иммунитет к мнению других", "text": "Большинство людей будут осуждать тебя, потому что сами боятся действовать. \n\nИгнорируй. Твой путь — твой путь. Никто не придёт и не спасёт тебя."},
    26: {"title": "Активный отдых", "text": "Не стимулирующий отдых: после 2 часов работы — 30-минутная прогулка. Смени локацию. Горячий зелёный чай. \n\nОтдыхай активно — не листая ленту."},
    27: {"title": "Ментальная устойчивость", "text": "Жизнь будет бить. Каждый день. Вопрос не в том, упадёшь ли ты. Вопрос — как быстро встанешь. \n\nСтойкость = способность продолжать, когда всё идёт не по плану."},
    28: {"title": "Создание ценности", "text": "Деньги — это мера ценности, которую ты создаёшь. \n\nНе думай «как заработать». Думай «какую ценность я могу создать?». \n\nНайди проблему — реши её — получи деньги."},
    29: {"title": "Доведение до конца", "text": "90% бросают на полпути. \n\nБудь тем 10%, кто доводит до конца. Сегодня закончи то, что начал. Любой ценой."},
    30: {"title": "Активация GOD MODE", "text": "Поздравляю. Ты прошёл базовый тренинг GOD MODE. 30 дней. 30 шагов. \n\nТеперь ты знаешь: \n• Твоя энергия — причина, всё остальное — следствие\n• Фокус внимания — твой главный ресурс\n• Дисциплина — твой двигатель\n\nНО ЭТО ТОЛЬКО НАЧАЛО.\nЭтот режим нужно поддерживать каждый день. \nАктивируй GOD MODE в своей жизни. Стань исключением из правил."},
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 2. 12 ЧЕЛЛЕНДЖЕЙ (по одному на каждый месяц в году)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MONTHLY_CHALLENGES = {
    "jan": {"name": "Диджитал детокс", "emoji": "📵", "days": 30, "habit": "Начни использовать технологии во благо себе"},
    "feb": {"name": "Режим дня", "emoji": "⏰", "days": 30, "habit": "Построй привычку держать режим дня"},
    "mar": {"name": "Фокус", "emoji": "🎯", "days": 30, "habit": "Построй привычку фокусироваться"},
    "apr": {"name": "Тренировки", "emoji": "💪", "days": 30, "habit": "Построй привычку тренироваться каждый день"},
    "may": {"name": "Дисциплина 7 дней", "emoji": "🔥", "days": 7, "habit": "Железная дисциплина за 7 дней"},
    "jun": {"name": "Дисциплина 21 день", "emoji": "⚡", "days": 21, "habit": "Дисциплина за 21 день"},
    "jul": {"name": "Deep Work", "emoji": "🧠", "days": 30, "habit": "Максимальная продуктивность"},
    "aug": {"name": "Здоровье", "emoji": "💪", "days": 30, "habit": "Прокачка тела и энергии"},
    "sep": {"name": "Менталитет", "emoji": "🧘", "days": 30, "habit": "Выигрышные ментальные модели"},
    "oct": {"name": "MONEY MODE", "emoji": "💰", "days": 30, "habit": "Зарабатывай деньги онлайн"},
    "nov": {"name": "Тестостероновый буст", "emoji": "🦁", "days": 30, "habit": "Натуральный подъём тестостерона"},
    "dec": {"name": "Лучшая версия себя", "emoji": "👑", "days": 30, "habit": "30 дней чемпиона"},
}

CHALLENGE_TASKS_BY_TYPE = {
    "digital_detox": [
        "Удали соцсети с телефона на сегодня", "Выключи уведомления полностью", "1 час без экрана перед сном",
        "Не заходи в соцсети до 12:00", "Проверяй телефон только 2 раза в день", "Замени 1 час в телефоне на книгу",
        "Удали 3 ненужных приложения", "Проведи 2 часа без телефона", "Не бери телефон в туалет",
        "Сделай день без ютуба", "Проверил телефон — отложи на 30 мин", "Не используй телефон за час до сна",
        "Диджитал детокс: 4 часа без экранов", "Не открывай Instagram/TikTok сегодня", "Слушай музыку вместо рилсов",
        "Поставь лимит на экранное время 2ч", "Не прикасайся к телефону 3 часа", "Замени скроллинг на дыхательную практику",
        "Выключи звук на всех уведомлениях", "Телефон в другой комнате во время работы", "Не смотри экраны после 20:00",
        "Читай книгу 30 минут вместо телефона", "Не бери телефон в спальню", "Используй телефон только для звонков",
        "30 минут тишины без гаджетов", "Не проверяй телефон первые 2 часа после пробуждения", "Сделай день без новостей",
        "Удали приложение которое съедает твоё время", "Замени рилсы на подкаст", "ФИНАЛ: 30-й день детокса. Напиши выводы",
    ],
    "routine": [
        "Проснись до 7:00", "Стакан воды сразу после пробуждения", "Зарядка 10 минут",
        "Запиши план на день до 8:00", "Позавтракай белком", "Ляг спать до 23:00",
        "Не ешь после 20:00", "Проведи 15 минут на свежем воздухе", "Убери постель сразу после вставания",
        "Проснись до 6:30", "Сделай холодный душ 1 минуту", "Планируй вечером следующий день",
        "Никакого телефона в постели", "Проснись без кнопки snooze", "Вставай в одно и то же время",
        "Проветри комнату перед сном", "Не смотри экраны за час до сна", "Завтракай в одно и то же время",
        "20-минутная прогулка утром", "Поставь 3 цели на день", "Выпей кофе/чай без телефона",
        "Сделай растяжку 10 минут", "Проснись до 6:00", "Заправил кровать — выпей воды — сделай зарядку",
        "Никаких соцсетей первый час", "15 минут медитации утром", "Проверь свой график сна: 7-8 часов",
        "Ляг спать до 22:30", "Почитай перед сном 20 минут", "ФИНАЛ: Оцени свой режим. Что изменилось?",
    ],
    "focus": [
        "90 минут работы без отвлечений", "Используй технику Помодоро 25/5", "Убери телефон во время работы",
        "Запиши 3 главные задачи дня", "Закрой все вкладки кроме рабочих", "Медитируй 10 минут",
        "Веди дневник фокуса", "Работай 2 часа без перерыва", "Отключи уведомления на 4 часа",
        "Сделай одну задачу за раз", "Не переключайся между задачами", "Проверь почту только 2 раза",
        "Deep work: 3 часа утром", "Не открывай YouTube во время работы", "Работай без музыки/наушников",
        "Правило 2 минут: делай сразу", "Не отвлекайся на телефон 2 часа", "Сфокусируйся на одной задаче до конца",
        "Выключи все оповещения на ПК", "30 минут чтения без отвлечений", "Работай 4 часа в глубоком фокусе",
        "Используй шумоподавляющие наушники", "Не отвлекайся на уведомления 3 часа", "Практикуй осознанность 15 минут",
        "Каждые 2 часа — 5 минут перерыва (без экрана)", "Записывай каждое отвлечение и его причину", "Сделай 10 глубоких вдохов перед началом работы",
        "Проверь: сколько раз отвлёкся за день", "Доведи начатую задачу до конца", "ФИНАЛ: Сравни продуктивность с днём 1",
    ],
    "workout": [
        "20 приседаний", "10 отжиманий", "15 минут растяжки",
        "Пробеги 1 км", "Планка 1 минута", "30 подъёмов корпуса",
        "Прогулка 30 минут", "Прогулка 30 минут", "25 бёрпи",
        "Планка 1.5 минуты", "20 отжиманий", "Силовая тренировка 20 мин",
        "Пробеги 2 км", "Растяжка 20 минут", "40 приседаний",
        "Скакалка 100 раз", "30 отжиманий", "Тренировка с весом тела 30 мин",
        "Планка 2 минуты", "Пробеги 3 км", "Бёрпи 30 раз",
        "Йога/растяжка 30 минут", "Силовая тренировка 40 мин", "Предплечья 30 сек + отжимания 20",
        "Заплыв/вело/активный отдых 40 мин", "Интервальная тренировка 15 мин", "Пробеги 5 км",
        "Максимум отжиманий за 1 минуту", "ФИНАЛ: 100 приседаний + 50 отжиманий + планка 3 мин",
    ],
    "money": [
        "Запиши свои доходы и расходы", "Создай бюджет на месяц", "Найди 1 источник дополнительного дохода",
        "Прочитай 1 главу книги по финансам", "Продай ненужную вещь", "Изучи фриланс-биржи",
        "Напиши список своих навыков", "Создай портфолио", "Составь список потенциальных клиентов",
        "Напиши 5 людям с предложением", "Изучи 3 способа заработка онлайн", "Создай простой продукт/услугу",
        "Запусти рекламу своего продукта", "Сделай 10 холодных контактов", "Проведи переговоры с 1 клиентом",
        "Заработай первые 1000₽ онлайн", "Оптимизируй расходы: откажись от ненужных подписок", "Изучи инвестиции для начинающих",
        "Отложи 20% от дохода", "Изучи 1 канал трафика (таргет/SEO/партнёрки)", "Запиши урок/создай гайд",
        "Поставь финансовую цель на год", "Найди наставника в финансовой сфере", "Запусти партнёрскую программу",
        "Изучи криптовалюту и DeFi", "Создай финансовую подушку (3мес расходов)", "Развивай 1 источник дохода до 100тыс/мес",
        "Проведи аудит: что приносит деньги, что нет", "Масштабируй то, что работает", "ФИНАЛ: Посчитай рост дохода за месяц",
    ],
    "testo": [
        "Силовая тренировка 30 мин", "Холодный душ 2 минуты", "Спи 8 часов",
        "Ешь белок в каждом приёме пищи", "Никакого сахара", "Тренировка ног (стимулирует тестостерон)",
        "Холодный душ 3 минуты", "Цинк + магний + D3", "Высыпайся: ложись до 22:30",
        "Интенсивная кардио 20 мин", "Избегай алкоголя", "Ешь полезные жиры (авокадо, орехи, рыба)",
        "Жми штангу/гантели", "Холодный душ 4 минуты", "Победа: сделай что-то сложное",
        "Соревнование: соревнуйся с кем-то в спорте", "Спи в полной темноте", "Убери пластик из еды",
        "Силовая на всё тело", "Холодный душ 5 минут", "Проснись до 6:00",
        "Белок 2г/кг веса", "Без порно 30 дней", "Ешь яйца, говядину, устрицы",
        "Тяжёлый жим лёжа/присед", "Контрастный душ", "Победи в чём-то сегодня",
        "Проверь уровень тестостерона (анализы)", "Поставь рекорд в тренировке", "ФИНАЛ: Оцени прирост энергии и силы",
    ],
    "best": [
        "Проснись до 6:00 + зарядка", "Выпей 2 литра воды", "Прочитай 20 страниц",
        "Тренировка 30 минут", "Deep Work 4 часа", "3 благодарности вечером",
        "Не жалуйся весь день", "Холодный душ", "Выключи телефон на 2 часа",
        "Помоги кому-то безвозмездно", "Медитация 15 минут", "Не ешь сахар",
        "Сделай аудит своего окружения", "Напиши 3 цели на год", "Проведи день без соцсетей",
        "Сделай то, что откладывал", "Пробеги 3 км", "Напиши план на месяц",
        "Проведи вечер без экранов", "Визуализируй свою лучшую версию", "Сделай 100 приседаний",
        "Позвони родителям/близким", "Разбери свой рабочий стол/комнату", "Напиши 10 своих достижений",
        "Поставь амбициозную цель на месяц", "Проведи ревизию подписок и трат", "Прочитай 30 страниц",
        "Сделай выводы: что работает в твоей жизни", "Пообещай себе стать лучше и сдержи слово", "ФИНАЛ: Ты стал лучшей версией себя!",
    ],
}

CHALLENGE_TASK_MAP = {
    "jan": "digital_detox",
    "feb": "routine",
    "mar": "focus",
    "apr": "workout",
    "may": "digital_detox",
    "jun": "focus",
    "jul": "focus",
    "aug": "workout",
    "sep": "routine",
    "oct": "money",
    "nov": "testo",
    "dec": "best",
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 3. БОНУСНЫЕ РАЗДЕЛЫ
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TESTO_BOOST = {
    "basics": {
        "name": "Основы тестостерона",
        "content": [
            "Тестостерон — ключевой мужской гормон. Отвечает за энергию, либидо, силу, настроение, мотивацию.",
            "Нормальный уровень: 300-1000 нг/дл. Оптимум: 600-900.",
            "Симптомы низкого тестостерона: усталость, депрессия, низкое либидо, жир на животе, потеря мышечной массы.",
        ],
    },
    "nutrition": {
        "name": "Питание для тестостерона",
        "content": [
            "Жиры: авокадо, оливковое масло, кокос, яйца, жирная рыба, орехи.",
            "Цинк: устрицы, говядина, тыквенные семечки, кешью.",
            "Магний: тёмный шоколад, миндаль, шпинат, бананы.",
            "Витамин D: солнце (15 мин/день), жирная рыба, D3 добавка 5000МЕ/день.",
            "Избегай: соя, мята, лакрица, пластиковая посуда, алкоголь, сахар.",
        ],
    },
    "workout": {
        "name": "Тренировки для тестостерона",
        "content": [
            "Лучшие упражнения: приседания, становая тяга, жим лёжа, тяга штанги, подтягивания.",
            "Протокол: 4-6 подходов по 6-8 повторений с большим весом.",
            "Тренируй ноги — это даёт наибольший всплеск тестостерона.",
            "Не тренируйся дольше 60 минут — кортизол начинает разрушать тестостерон.",
        ],
    },
    "lifestyle": {
        "name": "Образ жизни",
        "content": [
            "Сон 7-8 часов в полной темноте. Мелатонин — ключевой для тестостерона.",
            "Холодный душ утром 3-5 минут.",
            "Избегай хронического стресса — он убивает тестостерон.",
            "Побеждай каждый день. Маленькая победа = всплеск тестостерона.",
            "Соревнование: любой вид спорта с соперником повышает тестостерон.",
            "Без порно 30 дней — доказано повышает чувствительность рецепторов.",
        ],
    },
}

BIOHACKING_GUIDES = {
    "sleep": {"name": "Восстановление биоритмов", "content": [
        "Ложись до 23:00. Самое ценное время для восстановления — с 23:00 до 3:00.",
        "Спи в полной темноте. Никаких светодиодов, зарядок, уличного света.",
        "Прохлада в комнате 18-20°C для глубокого сна.",
        "За 2 часа до сна — никаких экранов. Читай бумажную книгу.",
        "Вставай в одно и то же время, даже в выходные.",
        "Утром — яркий свет сразу после пробуждения (10-15 минут на солнце или лампа 10 000 люкс).",
    ]},
    "dopamine": {"name": "Дофаминовый детокс", "content": [
        "Дофамин — нейромедиатор мотивации и удовольствия.",
        "Дофаминовый детокс = 24 часа без: соцсетей, YouTube, музыки, игр, порно, сладкого, кофе.",
        "Почему это работает: ресет рецепторов дофамина возвращает чувствительность.",
        "После детокса: скука становится мотивацией, простые вещи приносят удовольствие.",
        "Проводи 1 день в неделю без телефона полностью.",
    ]},
    "cold": {"name": "Холодные практики", "content": [
        "Холодный душ: начни с 30 секунд, доведи до 5 минут.",
        "Польза: повышение дофамина на 250%, укрепление иммунитета, ясность мышления.",
        "Контрастный душ: 3 минуты горячий — 1 минута холодный — повторить 3 раза.",
        "Лучшее время: утро, сразу после пробуждения.",
        "Никогда не принимай холодный душ перед сном — взбодрит.",
    ]},
    "fasting": {"name": "Интервальное голодание", "content": [
        "Схема 16/8: 16 часов голода, 8 часов окно еды.",
        "Пропускай завтрак. Ешь с 12:00 до 20:00.",
        "Польза: кетоз, аутофагия, чувствительность к инсулину, ясность ума.",
        "Вода, чёрный кофе, зелёный чай — можно в голодные часы.",
        "Начни с 14/10, постепенно переходи к 16/8.",
    ]},
}

RADKASTS = [
    {"title": "Как выйти из системы подавления", "desc": "Ключевая философия GOD MODE", "url": "https://www.youtube.com/watch?v=VmWTgzwEBbk"},
    {"title": "18 чит-кодов для Режима Бога", "desc": "Практические инструменты", "url": "https://www.youtube.com/watch?v=Own3Mtp6yJ0"},
    {"title": "Режим дня — полностью изменил жизнь", "desc": "Как построить распорядок", "url": "https://www.youtube.com/watch?v=KgG52egI4Co"},
    {"title": "30 тренировок за 30 дней", "desc": "Челлендж РАД", "url": "https://www.youtube.com/watch?v=HmKLONG1pK0"},
    {"title": "Как включить Режим Бога", "desc": "Основы GOD MODE", "url": "https://www.youtube.com/watch?v=VmWTgzwEBbk"},
    {"title": "1 ответ на все беды в жизни", "desc": "Ключевая мысль", "url": "https://www.youtube.com/watch?v=VmWTgzwEBbk"},
]

CITY_GUIDES = [
    {"city": "Тбилиси, Грузия", "plus": "Тёплый климат, низкие налоги, лёгкая виза", "minus": "Нестабильная экономика, транспорт", "budget": "$800-1200/мес"},
    {"city": "Белград, Сербия", "plus": "Безвиз для РФ, доступные цены, европейский стиль", "minus": "Зимой серо, ограниченный IT-рынок", "budget": "$1000-1500/мес"},
    {"city": "Стамбул, Турция", "plus": "Мегаполис, удобная логистика, море культур", "minus": "Инфляция, трафик, сложная аренда", "budget": "$1200-1800/мес"},
    {"city": "Бали, Индонезия", "plus": "Рай для удалёнщиков, комьюнити, природа", "minus": "Тают визы, далеко от Европы", "budget": "$1000-2000/мес"},
    {"city": "Тайланд (Чиангмай/Пхукет)", "plus": "Развитая инфра, качественная жизнь, еда", "minus": "Жарко, визовые беготни", "budget": "$800-1500/мес"},
    {"city": "Португалия", "plus": "Европа, безопасность, океан, качество жизни", "minus": "Дорого, сложная бюрократия", "budget": "$1500-2500/мес"},
    {"city": "ОАЭ (Дубай)", "plus": "Нулевой налог, безопасность, бизнес-хаб", "minus": "Дорого, жарко летом, сложно получить residency", "budget": "$2500-4000/мес"},
    {"city": "Казахстан (Алматы)", "plus": "Безвиз, доступно, растущий рынок", "minus": "Зимой холодно, экология", "budget": "$600-1000/мес"},
]

SCHEDULE_FIELDS = [
    {"key": "wake_up", "name": "Пробуждение", "emoji": "🌅", "hint": "Например: 06:00"},
    {"key": "sleep_time", "name": "Отбой", "emoji": "🌙", "hint": "Например: 23:00"},
    {"key": "deep_work1_start", "name": "Deep Work (начало)", "emoji": "🧠", "hint": "Например: 07:00"},
    {"key": "deep_work1_end", "name": "Deep Work (конец)", "emoji": "🧠", "hint": "Например: 11:00"},
    {"key": "deep_work2_start", "name": "Deep Work 2 (начало)", "emoji": "🎯", "hint": "Например: 13:00"},
    {"key": "deep_work2_end", "name": "Deep Work 2 (конец)", "emoji": "🎯", "hint": "Например: 16:30"},
    {"key": "meal_break", "name": "Обед", "emoji": "🍽️", "hint": "Например: 12:00"},
    {"key": "training_time", "name": "Тренировка", "emoji": "💪", "hint": "Например: 11:00"},
]

RAD_VIDEOS = {
    "lifestyle": {
        "name": "🎬 Lifestyle",
        "videos": [
            {"title": "Как выйти из системы подавления", "url": "https://www.youtube.com/watch?v=VmWTgzwEBbk"},
            {"title": "18 чит-кодов для Режима Бога", "url": "https://www.youtube.com/watch?v=Own3Mtp6yJ0"},
            {"title": "Режим дня — полностью изменил жизнь", "url": "https://www.youtube.com/watch?v=KgG52egI4Co"},
            {"title": "Как включить Режим Бога", "url": "https://www.youtube.com/watch?v=VmWTgzwEBbk"},
            {"title": "1 ответ на все беды в жизни", "url": "https://www.youtube.com/watch?v=VmWTgzwEBbk"},
        ],
    },
    "workout": {
        "name": "💪 Тренировки",
        "videos": [
            {"title": "30 тренировок за 30 дней", "url": "https://www.youtube.com/watch?v=HmKLONG1pK0"},
        ],
    },
}

CORE_HABITS = [
    {"name": "Вода 2л", "emoji": "💧"},
    {"name": "Зарядка", "emoji": "🏋️"},
    {"name": "Холодный душ", "emoji": "🚿"},
    {"name": "Медитация 10мин", "emoji": "🧘"},
    {"name": "Чтение 20 стр", "emoji": "📚"},
    {"name": "Цели на день", "emoji": "📝"},
    {"name": "Без сахара", "emoji": "🚫"},
    {"name": "Прогулка 30мин", "emoji": "🚶"},
]

YEAR_MONTHS = [
    {"month": "Январь", "emoji": "📵", "focus": "Диджитал детокс"},
    {"month": "Февраль", "emoji": "⏰", "focus": "Режим дня"},
    {"month": "Март", "emoji": "🎯", "focus": "Фокус"},
    {"month": "Апрель", "emoji": "💪", "focus": "Тренировки"},
    {"month": "Май", "emoji": "🔥", "focus": "Дисциплина 7 дней"},
    {"month": "Июнь", "emoji": "⚡", "focus": "Дисциплина 21 день"},
    {"month": "Июль", "emoji": "🧠", "focus": "Deep Work"},
    {"month": "Август", "emoji": "💪", "focus": "Здоровье"},
    {"month": "Сентябрь", "emoji": "🧘", "focus": "Менталитет"},
    {"month": "Октябрь", "emoji": "💰", "focus": "MONEY MODE"},
    {"month": "Ноябрь", "emoji": "🦁", "focus": "Тестостероновый буст"},
    {"month": "Декабрь", "emoji": "👑", "focus": "Лучшая версия себя"},
]

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# БАЗА ДАННЫХ
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                joined_at TEXT,
                training_day INTEGER DEFAULT 0,
                training_started_at TEXT,
                challenge_key TEXT,
                challenge_day INTEGER DEFAULT 0,
                challenge_started_at TEXT
            );
            CREATE TABLE IF NOT EXISTS training_completed (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                day INTEGER,
                completed_at TEXT
            );
            CREATE TABLE IF NOT EXISTS challenge_completed (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                challenge TEXT,
                day INTEGER,
                task_index INTEGER,
                completed_at TEXT
            );
            CREATE TABLE IF NOT EXISTS habit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                habit TEXT,
                date TEXT,
                UNIQUE(user_id, habit, date)
            );
            CREATE TABLE IF NOT EXISTS user_schedule (
                user_id INTEGER PRIMARY KEY,
                wake_up TEXT DEFAULT '06:00',
                sleep_time TEXT DEFAULT '23:00',
                deep_work1_start TEXT DEFAULT '07:00',
                deep_work1_end TEXT DEFAULT '11:00',
                deep_work2_start TEXT DEFAULT '13:00',
                deep_work2_end TEXT DEFAULT '16:30',
                meal_break TEXT DEFAULT '12:00',
                training_time TEXT DEFAULT '11:00',
                morning_routine_minutes INTEGER DEFAULT 30,
                has_schedule INTEGER DEFAULT 0
            );
        """)

async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cur:
            return await cur.fetchone()

async def add_user(user_id: int, username: str, full_name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username, full_name, joined_at) VALUES (?, ?, ?, ?)",
            (user_id, username, full_name, datetime.now().isoformat()),
        )
        await db.commit()

async def start_training(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET training_day = 1, training_started_at = ? WHERE user_id = ?",
            (datetime.now().isoformat(), user_id),
        )
        await db.commit()

async def advance_training(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET training_day = training_day + 1 WHERE user_id = ?",
            (user_id,),
        )
        await db.commit()

async def complete_training_day(user_id: int, day: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO training_completed (user_id, day, completed_at) VALUES (?, ?, ?)",
            (user_id, day, datetime.now().isoformat()),
        )
        await db.commit()

async def get_training_day_completed(user_id: int, day: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT 1 FROM training_completed WHERE user_id = ? AND day = ?", (user_id, day)
        ) as cur:
            return await cur.fetchone() is not None

async def start_challenge(user_id: int, key: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET challenge_key = ?, challenge_day = 1, challenge_started_at = ? WHERE user_id = ?",
            (key, datetime.now().isoformat(), user_id),
        )
        await db.commit()

async def advance_challenge(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET challenge_day = challenge_day + 1 WHERE user_id = ?",
            (user_id,),
        )
        await db.commit()

async def complete_challenge_task(user_id: int, key: str, day: int, task_index: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO challenge_completed (user_id, challenge, day, task_index, completed_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, key, day, task_index, datetime.now().isoformat()),
        )
        await db.commit()

async def count_challenge_tasks_done(user_id: int, key: str, day: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM challenge_completed WHERE user_id = ? AND challenge = ? AND day = ?",
            (user_id, key, day),
        ) as cur:
            row = await cur.fetchone()
            return row[0] if row else 0

async def reset_challenge(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET challenge_key = NULL, challenge_day = 0, challenge_started_at = NULL WHERE user_id = ?",
            (user_id,),
        )
        await db.commit()

async def reset_training(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET training_day = 0, training_started_at = NULL WHERE user_id = ?",
            (user_id,),
        )
        await db.commit()

async def log_habit(user_id: int, habit: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO habit_log (user_id, habit, date) VALUES (?, ?, ?)",
            (user_id, habit, datetime.now().strftime("%Y-%m-%d")),
        )
        await db.commit()

async def get_habit_streak(user_id: int, habit: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        today = datetime.now()
        streak = 0
        for i in range(365):
            check = (today - timedelta(days=i)).strftime("%Y-%m-%d")
            async with db.execute(
                "SELECT 1 FROM habit_log WHERE user_id = ? AND habit = ? AND date = ?",
                (user_id, habit, check),
            ) as cur:
                if await cur.fetchone():
                    streak += 1
                else:
                    break
        return streak

# ── Расписание ─────────────────────────────────────────────────
async def get_schedule(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM user_schedule WHERE user_id = ?", (user_id,)) as cur:
            return await cur.fetchone()

async def save_schedule(user_id: int, field: str, value: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            f"INSERT INTO user_schedule (user_id, {field}, has_schedule) VALUES (?, ?, 1) "
            f"ON CONFLICT(user_id) DO UPDATE SET {field} = ?, has_schedule = 1",
            (user_id, value, value),
        )
        await db.commit()

def generate_daily_routine(sched):
    if not sched:
        return None
    w = sched["wake_up"]
    s = sched["sleep_time"]
    d1s = sched["deep_work1_start"]
    d1e = sched["deep_work1_end"]
    d2s = sched["deep_work2_start"]
    d2e = sched["deep_work2_end"]
    meal = sched["meal_break"]
    train = sched["training_time"]
    morn = sched["morning_routine_minutes"]

    w_h = int(w.split(":")[0])
    w_m = int(w.split(":")[1])
    w_dt = datetime.now().replace(hour=w_h, minute=w_m, second=0)
    morn_end = (w_dt + timedelta(minutes=morn)).strftime("%H:%M")

    routine = [
        f"🌅 <b>{w}</b> — Пробуждение",
        f"💧 <b>{w}</b> — Стакан воды",
        f"🏋️ <b>{w}</b> — Утренняя зарядка 5-10 мин",
        f"🚿 <b>{w}</b> — Холодный душ 2-5 мин",
        f"🧘 <b>{w}</b> — Медитация 10 мин",
        f"📝 <b>{w}</b> — Планирование дня",
        f"📚 <b>{morn_end}</b> — Чтение 20 страниц",
        f"🎯 <b>{d1s}-{d1e}</b> — Deep Work блок 1 🚀",
        f"🍽️ <b>{meal}</b> — Обед/перерыв",
        f"🎯 <b>{d2s}-{d2e}</b> — Deep Work блок 2 🚀",
        f"💪 <b>{train}</b> — Тренировка",
        f"📵 <b>{s}</b> — Диджитал детокс (без экранов)",
        f"😴 <b>{s}</b> — Отбой",
    ]
    return routine

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ГЛАВНОЕ МЕНЮ
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

START_TEXT = """
<b>🔱 GOD MODE</b>

<i>«Твоя энергия — это причина. Всё остальное — следствие.»</i>

<b>Ты — исключение из правил.</b>

Это не просто бот. Это система трансформации.
"""

MENU_TEXT = """
<b>🔱 GOD MODE — Главное меню</b>

Выбери раздел:
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    try:
        await add_user(user.id, user.username or "", user.full_name)
    except Exception as e:
        logger.warning(f"add_user error: {e}")

    keyboard = [
        [InlineKeyboardButton("⚡ GOD MODE", callback_data="gm_main")],
        [InlineKeyboardButton("🎯 Челленджи", callback_data="challenges_menu")],
        [InlineKeyboardButton("💰 MONEY MODE", callback_data="mm_main")],
        [InlineKeyboardButton("🦁 Тестостероновый буст", callback_data="testo_menu")],
        [InlineKeyboardButton("🎬 Видео РАД", callback_data="videos_menu")],
        [InlineKeyboardButton("📚 База знаний", callback_data="knowledge_menu")],
        [InlineKeyboardButton("⏱️ Моё расписание", callback_data="schedule_menu")],
        [InlineKeyboardButton("ℹ️ О проекте", callback_data="about")],
    ]

    if update.callback_query:
        await update.callback_query.edit_message_text(
            START_TEXT + "\n" + MENU_TEXT, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        await update.message.reply_text(
            START_TEXT + "\n" + MENU_TEXT, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard)
        )

async def back_home(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 1. GOD MODE — БАЗОВЫЙ ТРЕНИНГ
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def gm_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    try:
        user_id = query.from_user.id
        user = await get_user(user_id)

        if user and user["training_day"] and user["training_day"] > 0:
            day = user["training_day"]
            if day > 30:
                text = "<b>🔱 GOD MODE</b>\n\nТы завершил базовый тренинг! Начни заново или перейди к челленджам."
                keyboard = [
                    [InlineKeyboardButton("🔁 Пройти заново", callback_data="gm_restart")],
                    [InlineKeyboardButton("🎯 Челленджи", callback_data="challenges_menu")],
                    [InlineKeyboardButton("◀️ Главная", callback_data="back_home")],
                ]
            else:
                lesson = CORE_TRAINING[day]
                done = await get_training_day_completed(user_id, day)
                status = "✅ Пройден" if done else "⬜ Не пройден"
                text = (
                    f"<b>🔱 GOD MODE</b>\n\n"
                    f"{today_str()}\n"
                    f"{started_at_str(user['training_started_at'])}\n\n"
                    f"<b>День {day} из 30: {lesson['title']}</b>\n\n"
                    f"{lesson['text']}\n\n"
                    f"Статус: {status}"
                )
                rows = []
                if not done:
                    rows.append([InlineKeyboardButton("✅ Отметить день", callback_data="gm_complete")])
                if day > 1:
                    rows.append([InlineKeyboardButton("◀️ День назад", callback_data="gm_day_prev")])
                if day < 30:
                    rows.append([InlineKeyboardButton("День вперёд ▶️", callback_data="gm_day_next")])
                rows.append([InlineKeyboardButton("◀️ Главная", callback_data="back_home")])
                keyboard = rows
        else:
            text = (
                "<b>🔱 GOD MODE — Базовый тренинг</b>\n\n"
                "30 дней. 30 шагов. Полная трансформация.\n\n"
                "Базовый тренинг GOD MODE покажет тебе:\n"
                "• Как управлять своей энергией\n"
                "• Как контролировать фокус внимания\n"
                "• Как построить дисциплину\n"
                "• Как выйти из системы подавления\n\n"
                "<i>«Когда ты в режиме GOD MODE — ты исключение из правил.»</i>\n\n"
                "Готов?"
            )
            keyboard = [
                [InlineKeyboardButton("⚡ Начать тренинг", callback_data="gm_start")],
                [InlineKeyboardButton("◀️ Главная", callback_data="back_home")],
            ]

        await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception as e:
        logger.error(f"gm_main error: {e}", exc_info=True)
        await query.edit_message_text("❌ Ошибка. Попробуй ещё раз.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Главная", callback_data="back_home")]]))

async def gm_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    await start_training(user_id)
    await gm_main(update, context)

async def gm_complete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("День отмечен! 🔱")
    user_id = query.from_user.id
    user = await get_user(user_id)
    if user and user["training_day"]:
        await complete_training_day(user_id, user["training_day"])
        day = user["training_day"]
        lesson = CORE_TRAINING[day]

        if day == 30:
            text = (
                "<b>🎉 ПОЗДРАВЛЯЮ!</b>\n\n"
                "Ты прошёл Базовый тренинг GOD MODE.\n\n"
                "30 дней. 30 шагов. Ты — исключение из правил.\n\n"
                "НО ЭТО ТОЛЬКО НАЧАЛО.\n"
                "Этот режим нужно поддерживать каждый день."
            )
            keyboard = [
                [InlineKeyboardButton("🎯 Челленджи", callback_data="challenges_menu")],
                [InlineKeyboardButton("◀️ Главная", callback_data="back_home")],
            ]
            await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await advance_training(user_id)
            await gm_main(update, context)

async def gm_day_prev(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    user = await get_user(user_id)
    if user and user["training_day"] and user["training_day"] > 1:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE users SET training_day = training_day - 1 WHERE user_id = ?", (user_id,)
            )
            await db.commit()
    await gm_main(update, context)

async def gm_day_next(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    user = await get_user(user_id)
    if user and user["training_day"] and user["training_day"] < 30:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE users SET training_day = training_day + 1 WHERE user_id = ?", (user_id,)
            )
            await db.commit()
    await gm_main(update, context)

async def gm_restart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await reset_training(query.from_user.id)
    await gm_main(update, context)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 2. 12 ЧЕЛЛЕНДЖЕЙ
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MONTH_NAMES = {"jan":"Январь","feb":"Февраль","mar":"Март","apr":"Апрель","may":"Май","jun":"Июнь","jul":"Июль","aug":"Август","sep":"Сентябрь","oct":"Октябрь","nov":"Ноябрь","dec":"Декабрь"}

async def challenges_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    current_month = datetime.now().strftime("%b").lower()
    text = "<b>🎯 12 челленджей — по одному на каждый месяц</b>\n\n"
    keyboard = []

    for key, ch in MONTHLY_CHALLENGES.items():
        label = f"{ch['emoji']} {MONTH_NAMES[key]}: {ch['name']} ({ch['days']}д)"
        if key == current_month:
            label = "▶️ " + label
        keyboard.append([InlineKeyboardButton(label, callback_data=f"challenge_{key}")])

    keyboard.append([InlineKeyboardButton("◀️ Главная", callback_data="back_home")])
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))

async def challenge_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    key = query.data.replace("challenge_", "")
    ch = MONTHLY_CHALLENGES.get(key)
    if not ch:
        return
    user_id = query.from_user.id
    user = await get_user(user_id)
    active = (user and user["challenge_key"] == key)

    text = (
        f"<b>{ch['emoji']} {ch['name']}</b>\n\n"
        f"📅 {MONTH_NAMES[key]} — {ch['days']} дней\n"
        f"🎯 Цель: {ch['habit']}\n\n"
    )
    keyboard = []

    if active:
        day = user["challenge_day"]
        total = ch["days"]
        tasks_key = CHALLENGE_TASK_MAP.get(key, "digital_detox")
        tasks = CHALLENGE_TASKS_BY_TYPE.get(tasks_key, [])
        done = await count_challenge_tasks_done(user_id, key, day)

        text += f"{today_str()}\n"
        text += f"{started_at_str(user['challenge_started_at'])}\n\n"
        text += f"<b>День {day} из {total}</b>\n"
        text += f"Выполнено: {done}/{len(tasks)}\n\n"

        # Показываем задания в тексте (максимум 15, остальные только в кнопках)
        text += "Задания:\n"
        for i, t in enumerate(tasks):
            if i < 15:
                status = "✅" if i < done else "⬜"
                text += f"{status} {t}\n"
            else:
                text += f"{'✅' if i < done else '⬜'} + ещё {len(tasks) - 15} заданий\n"
                break

        # Кнопки заданий — всегда показываем все
        for i, t in enumerate(tasks):
            status = "✅" if i < done else "⬜"
            # Обрезаем текст кнопки до 40 символов для читаемости
            btn_text = f"{status} {t}"
            if len(btn_text) > 50:
                btn_text = btn_text[:47] + "..."
            keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"ch_done_{key}_{i}")])

        keyboard.append([InlineKeyboardButton("📅 Завершить день", callback_data=f"ch_daydone_{key}")])
        keyboard.append([InlineKeyboardButton("❌ Сбросить", callback_data=f"ch_reset_{key}")])
        keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="challenges_menu")])
    else:
        text += "<b>Начать челлендж?</b>"
        keyboard = [
            [InlineKeyboardButton("🚀 Начать", callback_data=f"ch_start_{key}")],
            [InlineKeyboardButton("◀️ Назад", callback_data="challenges_menu")],
        ]

    await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))

async def ch_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    key = query.data.replace("ch_start_", "")
    await start_challenge(query.from_user.id, key)
    await challenge_detail(update, context)

async def ch_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Отмечено! ✅")
    data = query.data.replace("ch_done_", "")
    key, task_index = data.rsplit("_", 1)
    task_index = int(task_index)
    user_id = query.from_user.id
    user = await get_user(user_id)
    if user:
        await complete_challenge_task(user_id, key, user["challenge_day"], task_index)
    await challenge_detail(update, context)

async def ch_daydone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    key = query.data.replace("ch_daydone_", "")
    user_id = query.from_user.id
    user = await get_user(user_id)
    if not user:
        return
    ch = MONTHLY_CHALLENGES.get(key)
    if not ch:
        return

    if user["challenge_day"] >= ch["days"]:
        text = f"<b>🎉 ПОЗДРАВЛЯЮ!</b>\n\nЧеллендж «{ch['name']}» завершён!\n\nТы — исключение из правил."
        await reset_challenge(user_id)
        keyboard = [[InlineKeyboardButton("🎯 Новый челлендж", callback_data="challenges_menu")], [InlineKeyboardButton("◀️ Главная", callback_data="back_home")]]
    else:
        await advance_challenge(user_id)
        text = f"<b>💪 День {user['challenge_day']} завершён!</b>\n\nЗавтра — день {user['challenge_day'] + 1}. Отдохни и возвращайся."
        keyboard = [[InlineKeyboardButton("📅 Продолжить", callback_data=f"challenge_{key}")], [InlineKeyboardButton("◀️ Главная", callback_data="back_home")]]

    await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))

async def ch_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Сброшено")
    await reset_challenge(query.from_user.id)
    await challenge_detail(update, context)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 3. MONEY MODE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def mm_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "<b>💰 MONEY MODE</b>\n\n"
        "Научись зарабатывать деньги онлайн.\n"
        "Ты можешь вытаскивать деньги прямо из интернета.\n"
        "Ты можешь жить где захочешь.\n"
        "Ты можешь сам организовать своё время.\n\n"
        "Это не сказка. Это самая настоящая реальность.\n"
        "Но чтобы эту реальность претворить в жизнь, нужно не выживать по старым правилам."
    )
    keyboard = [
        [InlineKeyboardButton("📖 Гайды по заработку", callback_data="mm_guides")],
        [InlineKeyboardButton("💰 Челлендж MONEY MODE", callback_data="challenge_oct")],
        [InlineKeyboardButton("◀️ Главная", callback_data="back_home")],
    ]
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))

async def mm_guides(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "<b>📖 Гайды по заработку онлайн</b>\n\n"
        "<b>1. Фриланс:</b> Upwork, Freelancehunt, Kwork — начни с малого, подними рейтинг.\n\n"
        "<b>2. Инфобизнес:</b> Создай гайд/курс на свою экспертизу. Telegram + бот + платёжка.\n\n"
        "<b>3. Дропшиппинг:</b> Wildberries, Ozon, Shopify — без своего склада.\n\n"
        "<b>4. Партнёрский маркетинг:</b> Продвигай продукты по CPA и получай %.\n\n"
        "<b>5. Контент:</b> YouTube, Telegram-канал, TikTok — монетизация трафика.\n\n"
        "<b>6. Инвестиции:</b> Акции, крипта, недвижимость — пассивный доход.\n\n"
        "<b>Главное правило:</b> Начни с одного канала. Доведи до результата. Масштабируй."
    )
    keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data="mm_main")]]
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))

# ── Тестостерон ──────────────────────────────────────────────────
async def testo_menu(update, context):
    q = update.callback_query; await q.answer()
    text = "<b>🦁 Тестостероновый буст</b>\n\nНатуральное увеличение тестостерона — база энергии, силы и побед.\n\nВыбери раздел:"
    k = []
    for key, section in TESTO_BOOST.items():
        k.append([InlineKeyboardButton(f"📖 {section['name']}", callback_data=f"testo_section_{key}")])
    k.append([InlineKeyboardButton("🦁 Челлендж (Ноябрь)", callback_data="challenge_nov")])
    k.append([InlineKeyboardButton("◀️ Главная", callback_data="back_home")])
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(k))

async def testo_section(update, context):
    q = update.callback_query; await q.answer()
    key = q.data.replace("testo_section_", "")
    section = TESTO_BOOST.get(key)
    if not section: return
    text = f"<b>🦁 {section['name']}</b>\n\n"
    for c in section["content"]: text += f"• {c}\n"
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Назад", callback_data="testo_menu")]]))

# ── Видео ────────────────────────────────────────────────────────
async def videos_menu(update, context):
    q = update.callback_query; await q.answer()
    text = "<b>🎬 Видео с канала РАД</b>\n\nБолее 44 млн просмотров за 1 год.\nВыбери тему:"
    k = []
    for key, cat in RAD_VIDEOS.items():
        k.append([InlineKeyboardButton(cat["name"], callback_data=f"vidcat_{key}")])
    k.append([InlineKeyboardButton("◀️ Главная", callback_data="back_home")])
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(k))

async def video_category(update, context):
    q = update.callback_query; await q.answer()
    key = q.data.replace("vidcat_", "")
    cat = RAD_VIDEOS.get(key)
    if not cat: return
    text = f"<b>{cat['name']}</b>\n\n"
    k = [[InlineKeyboardButton(f"▶️ {v['title']}", url=v["url"])] for v in cat["videos"]]
    k.append([InlineKeyboardButton("◀️ Главная", callback_data="videos_menu")])
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(k))

# ── База знаний ──────────────────────────────────────────────────
async def knowledge_menu(update, context):
    q = update.callback_query; await q.answer()
    text = "<b>📚 База знаний GOD MODE</b>\n\n140+ гайдов, инструкций и статей.\n\nВыбери раздел:"
    k = [
        [InlineKeyboardButton("🧬 Биохакинг", callback_data="bio_menu")],
        [InlineKeyboardButton("🎙️ РАДКАСТЫ", callback_data="radkasts")],
        [InlineKeyboardButton("🌍 Города для жизни", callback_data="cities_list")],
        [InlineKeyboardButton("📋 Базовые привычки", callback_data="habits_menu")],
        [InlineKeyboardButton("📅 План на год", callback_data="yearplan")],
        [InlineKeyboardButton("◀️ Главная", callback_data="back_home")],
    ]
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(k))

async def bio_menu(update, context):
    q = update.callback_query; await q.answer()
    k = []
    for key, section in BIOHACKING_GUIDES.items():
        k.append([InlineKeyboardButton(section["name"], callback_data=f"bio_section_{key}")])
    k.append([InlineKeyboardButton("◀️ Назад", callback_data="knowledge_menu")])
    await q.edit_message_text("<b>🧬 Биохакинг</b>\n\nОптимизируй своё тело и мозг.", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(k))

async def bio_section(update, context):
    q = update.callback_query; await q.answer()
    key = q.data.replace("bio_section_", "")
    section = BIOHACKING_GUIDES.get(key)
    if not section: return
    text = f"<b>🧬 {section['name']}</b>\n\n"
    for c in section["content"]: text += f"• {c}\n"
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Назад", callback_data="bio_menu")]]))

async def radkasts(update, context):
    q = update.callback_query; await q.answer()
    k = [[InlineKeyboardButton(f"▶️ {r['title']}", url=r["url"])] for r in RADKASTS]
    k.append([InlineKeyboardButton("◀️ Назад", callback_data="knowledge_menu")])
    await q.edit_message_text("<b>🎙️ РАДКАСТЫ без цензуры</b>\n\nБаза подкастов, которую НЕЛЬЗЯ выкладывать в общий доступ.", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(k))

async def cities_list(update, context):
    q = update.callback_query; await q.answer()
    text = "<b>🌍 Города для жизни за границей</b>\n\n"
    for c in CITY_GUIDES:
        text += f"<b>{c['city']}</b>\n✅ {c['plus']}\n❌ {c['minus']}\n💰 {c['budget']}\n\n"
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Назад", callback_data="knowledge_menu")]]))

# ── Привычки ────────────────────────────────────────────────────
async def habits_menu(update, context):
    q = update.callback_query; await q.answer()
    user_id = q.from_user.id
    text = "<b>📋 Базовые привычки GOD MODE</b>\n\n"
    k = []
    now = datetime.now().strftime("%Y-%m-%d")
    for h in CORE_HABITS:
        streak = await get_habit_streak(user_id, h["name"])
        today_done = False
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT 1 FROM habit_log WHERE user_id=? AND habit=? AND date=?", (user_id, h["name"], now)) as cur:
                today_done = await cur.fetchone() is not None
        status = "✅" if today_done else "⬜"
        s = f"🔥{streak}" if streak > 0 else ""
        k.append([InlineKeyboardButton(f"{status} {h['emoji']} {h['name']} {s}", callback_data=f"habit_toggle_{h['name']}")])
    k.append([InlineKeyboardButton("✅ Закончить", callback_data="habits_done")])
    k.append([InlineKeyboardButton("◀️ Главная", callback_data="back_home")])
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(k))

async def habit_toggle(update, context):
    q = update.callback_query; await q.answer()
    await log_habit(q.from_user.id, q.data.replace("habit_toggle_", ""))
    await habits_menu(update, context)

async def habits_done(update, context):
    q = update.callback_query; await q.answer("Молодец! 💪")
    user_id = q.from_user.id
    now = datetime.now().strftime("%Y-%m-%d")
    done_count = 0
    for h in CORE_HABITS:
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT 1 FROM habit_log WHERE user_id=? AND habit=? AND date=?", (user_id, h["name"], now)) as cur:
                if await cur.fetchone(): done_count += 1
    text = f"<b>✅ День привычек завершён!</b>\n\nСегодня выполнено: {done_count} из {len(CORE_HABITS)} привычек."
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📋 Привычки", callback_data="habits_menu")], [InlineKeyboardButton("◀️ Главная", callback_data="back_home")]]))

# ── План на год ──────────────────────────────────────────────────
async def yearplan(update, context):
    q = update.callback_query; await q.answer()
    text = "<b>📅 План на год: Стань лучшей версией себя</b>\n\n"
    for m in YEAR_MONTHS:
        text += f"{m['emoji']} <b>{m['month']}:</b> {m['focus']}\n"
    text += "\nПереключись на соответствующий челлендж выше и начни трансформацию."
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎯 Челленджи", callback_data="challenges_menu")], [InlineKeyboardButton("◀️ Главная", callback_data="back_home")]]))

# ── Расписание ───────────────────────────────────────────────────
async def schedule_menu(update, context):
    q = update.callback_query; await q.answer()
    user_id = q.from_user.id
    sched = await get_schedule(user_id)

    if sched and sched["has_schedule"]:
        text = "<b>⏱️ Моё расписание</b>\n\nТвоё текущее расписание:\n"
        for f in SCHEDULE_FIELDS:
            val = sched[f["key"]]
            text += f"{f['emoji']} <b>{f['name']}:</b> {val}\n"
        text += "\nВыбери действие:"
        k = [
            [InlineKeyboardButton("✏️ Изменить", callback_data="schedule_edit")],
            [InlineKeyboardButton("📋 Мой день", callback_data="schedule_view")],
            [InlineKeyboardButton("◀️ Главная", callback_data="back_home")],
        ]
    else:
        text = "<b>⏱️ Моё расписание</b>\n\nУ тебя пока нет расписания.\nНастрой его — бот подстроит всё под твой график!"
        k = [
            [InlineKeyboardButton("⚙️ Настроить", callback_data="schedule_edit")],
            [InlineKeyboardButton("◀️ Главная", callback_data="back_home")],
        ]
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(k))

async def schedule_edit(update, context):
    q = update.callback_query; await q.answer()
    text = "<b>⚙️ Настройка расписания</b>\n\nВыбери параметр:"
    k = [[InlineKeyboardButton(f"{f['emoji']} {f['name']}", callback_data=f"sched_field_{f['key']}")] for f in SCHEDULE_FIELDS]
    k.append([InlineKeyboardButton("✅ Готово", callback_data="schedule_menu")])
    k.append([InlineKeyboardButton("◀️ Главная", callback_data="back_home")])
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(k))

async def schedule_field(update, context):
    q = update.callback_query
    field_key = q.data.replace("sched_field_", "")
    field = next((f for f in SCHEDULE_FIELDS if f["key"] == field_key), None)
    if not field: return
    context.user_data["editing_field"] = field_key
    await q.answer()
    text = f"<b>⏱️ {field['emoji']} {field['name']}</b>\n\nВведи новое значение:\n{field['hint']}"
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Назад", callback_data="schedule_edit")]]))

async def schedule_handle_text(update, context):
    field_key = context.user_data.get("editing_field")
    if not field_key: return
    field = next((f for f in SCHEDULE_FIELDS if f["key"] == field_key), None)
    if not field: return
    value = update.message.text.strip()
    if not value:
        await update.message.reply_text("❌ Значение не может быть пустым.")
        return
    await save_schedule(update.effective_user.id, field_key, value)
    context.user_data.pop("editing_field", None)
    text = f"✅ <b>{field['name']}</b> сохранено: {value}"
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⚙️ Продолжить", callback_data="schedule_edit")], [InlineKeyboardButton("◀️ Главная", callback_data="back_home")]]))

async def schedule_view(update, context):
    q = update.callback_query; await q.answer()
    user_id = q.from_user.id
    sched = await get_schedule(user_id)
    if not sched or not sched["has_schedule"]:
        await schedule_menu(update, context); return
    routine = generate_daily_routine(sched)
    if not routine:
        await schedule_menu(update, context); return
    text = "<b>📋 Твой идеальный день</b>\n\n"
    for line in routine: text += line + "\n"
    text += "\n💡 Придерживайся этого расписания каждый день."
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⏱️ Расписание", callback_data="schedule_menu")], [InlineKeyboardButton("◀️ Главная", callback_data="back_home")]]))

# ── О проекте ────────────────────────────────────────────────────
async def about(update, context):
    q = update.callback_query; await q.answer()
    text = (
        "<b>🔱 О GOD MODE</b>\n\n"
        "Каждый день нас пытаются держать на автопилоте:\n"
        "• Алгоритмы решают, что ты увидишь\n"
        "• Реклама решает, что ты захочешь\n"
        "• Окружение решает, кем ты станешь\n\n"
        "<b>Единственный выход</b> — взять полнейшую ответственность\n"
        "за всё, что происходит в твоей жизни,\n"
        "и стать исключением из правил.\n\n"
        "<i>«Матрица — это система подавления.»</i>\n\n"
        "<b>Философия GOD MODE:</b>\n"
        "• Твоя энергия — причина, всё остальное — следствие\n"
        "• Фокус внимания — твой главный ресурс\n"
        "• Дисциплина — твой двигатель\n"
        "• Менталитет — твоё оружие\n\n"
        "Когда ты в режиме GOD MODE — ты исключение из правил.\n\n"
        "— Рад Гильманов"
    )
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Главная", callback_data="back_home")]]))

async def unknown_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data if query else "unknown"
    logger.warning(f"Неизвестный callback: {data}")
    await query.answer("⏳ Обработка...", show_alert=False)
    await query.edit_message_text(
        "🔄 Загрузка...",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Главная", callback_data="back_home")]])
    )

async def daily_job(context: ContextTypes.DEFAULT_TYPE):
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM users") as cur:
                all_users = await cur.fetchall()

        now_str = datetime.now().strftime("%H:%M")

        for user_row in all_users:
            uid = user_row["user_id"]
            sched = await get_schedule(uid)

            if sched and sched["has_schedule"]:
                wake = sched["wake_up"]
                sleep_t = sched["sleep_time"]
                dw1s = sched["deep_work1_start"]
                train = sched["training_time"]

                if now_str == wake:
                    try:
                        await context.bot.send_message(uid,
                            f"<b>🌅 Доброе утро!</b>\n\nВремя просыпаться — {wake}.\n\n"
                            f"💧 Стакан воды\n🏋️ Зарядка 10 мин\n🚿 Холодный душ\n"
                            f"🧘 Медитация 10 мин\n📝 Запиши 3 цели на день",
                            parse_mode="HTML")
                    except Exception as e:
                        logger.warning(f"wake {uid}: {e}")

                if now_str == dw1s:
                    try:
                        await context.bot.send_message(uid,
                            f"<b>🎯 Deep Work!</b>\n\n"
                            f"Время глубокой работы. Убери телефон, закрой лишнее.",
                            parse_mode="HTML")
                    except Exception as e:
                        logger.warning(f"dw {uid}: {e}")

                if now_str == train:
                    try:
                        await context.bot.send_message(uid,
                            f"<b>💪 Время тренировки!</b>\n\nНе пропускай. 30 минут — и ты сильнее.",
                            parse_mode="HTML")
                    except Exception as e:
                        logger.warning(f"train {uid}: {e}")

                if now_str == sleep_t:
                    try:
                        await context.bot.send_message(uid,
                            f"<b>😴 Время отбоя — {sleep_t}</b>\n\n"
                            f"📵 Выключи экраны\n🙏 3 благодарности\n📚 Почитай 15 мин\n"
                            f"<i>Самое ценное время для восстановления.</i>",
                            parse_mode="HTML")
                    except Exception as e:
                        logger.warning(f"sleep {uid}: {e}")

            # Рассылка тренинга
            if user_row["training_day"] and user_row["training_day"] <= 30:
                day = user_row["training_day"]
                lesson = CORE_TRAINING.get(day)
                if not lesson:
                    continue
                done = await get_training_day_completed(uid, day)
                if done:
                    continue
                wake_t = sched["wake_up"] if (sched and sched["has_schedule"]) else "07:00"
                if now_str == wake_t:
                    try:
                        await context.bot.send_message(uid,
                            f"<b>☀️ Доброе утро!</b>\n\n<b>День {day} из 30: {lesson['title']}</b>\n\n"
                            f"{lesson['text']}\n\nВыполни задание сегодня.",
                            parse_mode="HTML",
                            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Отметить день", callback_data="gm_complete")]]))
                    except Exception as e:
                        logger.warning(f"training {uid}: {e}")
    except Exception as e:
        logger.error(f"daily_job error: {e}", exc_info=True)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def create_app(bot_instance=None):
    builder = Application.builder()
    if bot_instance:
        builder = builder.bot(bot_instance)
    else:
        builder = builder.token(TOKEN)
    app = builder.build()

    # Основное меню
    app.add_handler(MessageHandler(filters.Regex("^/start"), start))
    app.add_handler(CallbackQueryHandler(back_home, pattern="^back_home$"))

    # GOD MODE тренинг
    app.add_handler(CallbackQueryHandler(gm_main, pattern="^gm_main$"))
    app.add_handler(CallbackQueryHandler(gm_start, pattern="^gm_start$"))
    app.add_handler(CallbackQueryHandler(gm_complete, pattern="^gm_complete$"))
    app.add_handler(CallbackQueryHandler(gm_day_prev, pattern="^gm_day_prev$"))
    app.add_handler(CallbackQueryHandler(gm_day_next, pattern="^gm_day_next$"))
    app.add_handler(CallbackQueryHandler(gm_restart, pattern="^gm_restart$"))

    # Челленджи
    app.add_handler(CallbackQueryHandler(challenges_menu, pattern="^challenges_menu$"))
    app.add_handler(CallbackQueryHandler(challenge_detail, pattern="^challenge_"))
    app.add_handler(CallbackQueryHandler(ch_start, pattern="^ch_start_"))
    app.add_handler(CallbackQueryHandler(ch_done, pattern="^ch_done_"))
    app.add_handler(CallbackQueryHandler(ch_daydone, pattern="^ch_daydone_"))
    app.add_handler(CallbackQueryHandler(ch_reset, pattern="^ch_reset_"))

    # MONEY MODE
    app.add_handler(CallbackQueryHandler(mm_main, pattern="^mm_main$"))
    app.add_handler(CallbackQueryHandler(mm_guides, pattern="^mm_guides$"))

    # Тестостерон
    app.add_handler(CallbackQueryHandler(testo_menu, pattern="^testo_menu$"))
    app.add_handler(CallbackQueryHandler(testo_section, pattern="^testo_section_"))

    # Видео
    app.add_handler(CallbackQueryHandler(videos_menu, pattern="^videos_menu$"))
    app.add_handler(CallbackQueryHandler(video_category, pattern="^vidcat_"))

    # База знаний
    app.add_handler(CallbackQueryHandler(knowledge_menu, pattern="^knowledge_menu$"))
    app.add_handler(CallbackQueryHandler(bio_menu, pattern="^bio_menu$"))
    app.add_handler(CallbackQueryHandler(bio_section, pattern="^bio_section_"))
    app.add_handler(CallbackQueryHandler(radkasts, pattern="^radkasts$"))
    app.add_handler(CallbackQueryHandler(cities_list, pattern="^cities_list$"))
    app.add_handler(CallbackQueryHandler(habits_menu, pattern="^habits_menu$"))
    app.add_handler(CallbackQueryHandler(habit_toggle, pattern="^habit_toggle_"))
    app.add_handler(CallbackQueryHandler(habits_done, pattern="^habits_done$"))
    app.add_handler(CallbackQueryHandler(yearplan, pattern="^yearplan$"))

    # О проекте
    app.add_handler(CallbackQueryHandler(about, pattern="^about$"))

    # Расписание
    app.add_handler(CallbackQueryHandler(schedule_menu, pattern="^schedule_menu$"))
    app.add_handler(CallbackQueryHandler(schedule_edit, pattern="^schedule_edit$"))
    app.add_handler(CallbackQueryHandler(schedule_field, pattern="^sched_field_"))
    app.add_handler(CallbackQueryHandler(schedule_view, pattern="^schedule_view$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, schedule_handle_text))

    # Fallback
    app.add_handler(CallbackQueryHandler(unknown_callback))

    return app

def main():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(init_db())

    app = create_app()

    job_queue = app.job_queue
    job_queue.run_repeating(
        daily_job,
        interval=timedelta(minutes=1),
        first=10.0,
        name="schedule_check",
    )

    logger.info("GOD MODE bot запущен — полная копия")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
