
def classify_issue(title, description):
    text = f"{title} {description}".casefold()

    def has(*words):
        return any(word in text for word in words)

    if has(
        "просимо додати", "хотілося б мати",
        "хотілося б додати", "нова можливість",
        "feature request"
    ):
        category = "other"

    elif has(
        "парол", "вхід", "увійт", "логін", "обліков",
        "сесі", "авторизац", "права доступу",
        "розмежування доступу", "дозвол",
        "password", "login", "account", "session",
        "permissions"
    ):
        category = "account"

    elif has(
        "сервер", "api", "sql", "баз дан",
        "збереженн", "зберіганн", "database",
        "server", "persistence", "експорт"
    ):
        category = "backend"

    elif has(
        "кнопк", "форм", "інтерфейс", "іконк",
        "розташув", "відображ", "верстк",
        "екран", "телефон", "мобільн", "список",
        "ui", "button", "layout", "frontend"
    ):
        category = "frontend"

    else:
        category = "other"

    data_loss = has(
        "втрата дан", "втрату дан", "видален дан",
        "data loss", "lost data"
    )

    access_violation = has(
        "несанкціонован", "чужого облікового",
        "порушення контролю доступу",
        "порушення розмежування доступу",
        "unauthorized access"
    )

    all_unavailable = (
        has(
            "для всіх", "у всіх користувачів",
            "усі користувачі", "усім користувачам",
            "усіх користувачів", "всім користувачам"
        )
        and has(
            "не працю", "недоступ", "зупини",
            "зупин", "неможливо", "неможлив",
            "втратили можливість",
            "створити неможливо",
            "втратили можливість входу"
        )
        and has(
            "немає обхідного", "обхідного шляху немає",
            "альтернативи немає", "без обхідного шляху"
        )
    )

    partial_problem = has(
        "один користувач", "деякі користувачі",
        "частина користувачів", "тимчасовий обхід",
        "обхідний шлях", "відновлює доступ"
    )

    low_impact = has(
        "іконк", "один піксел", "орфограф",
        "друкарськ", "інструкці", "документац",
        "поточних збоїв немає", "усі дії працюють",
        "усі функції працюють", "функції працюють",
        "робота не порушена", "несправностей немає",
        "збоїв немає", "колір", "двічі",
        "обидва посилання справні", "ігнорує",
        "feature request", "typo",
        "нову можливість", "нову функцію",
        "наявних несправностей немає"
    )

    if data_loss or access_violation or (
        all_unavailable and not partial_problem
    ):
        priority = "high"
    elif low_impact:
        priority = "low"
    else:
        priority = "medium"

    return {
        "category": category,
        "priority": priority,
    }
