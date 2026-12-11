"""بانک واژه‌های ربات زبان، سه سطح: beginner / intermediate / advanced."""

LEVELS = {
    "b": "مبتدی",
    "i": "متوسط",
    "a": "پیشرفته",
}

WORDS: dict[str, list[dict]] = {
    "b": [
        {"en": "market", "fa": "بازار", "ex": "I go to the market every Friday.", "ex_fa": "هر جمعه به بازار می‌روم."},
        {"en": "cheap", "fa": "ارزان", "ex": "This bag is cheap but strong.", "ex_fa": "این کیف ارزان است ولی محکم."},
        {"en": "borrow", "fa": "قرض گرفتن", "ex": "Can I borrow your pen?", "ex_fa": "می‌توانم قلمت را قرض بگیرم؟"},
        {"en": "early", "fa": "زود", "ex": "She wakes up early every day.", "ex_fa": "او هر روز زود بیدار می‌شود."},
        {"en": "busy", "fa": "شلوغ / مشغول", "ex": "The shop is busy on Saturday.", "ex_fa": "فروشگاه شنبه شلوغ است."},
        {"en": "invite", "fa": "دعوت کردن", "ex": "I will invite my friends tonight.", "ex_fa": "امشب دوستانم را دعوت می‌کنم."},
        {"en": "quiet", "fa": "ساکت", "ex": "The street is quiet at night.", "ex_fa": "خیابان شب ساکت است."},
        {"en": "ready", "fa": "آماده", "ex": "Are you ready for the trip?", "ex_fa": "برای سفر آماده‌ای؟"},
    ],
    "i": [
        {"en": "improve", "fa": "بهبود دادن", "ex": "Practice improves your speaking.", "ex_fa": "تمرین مهارت گفتار تو را بهتر می‌کند."},
        {"en": "afford", "fa": "توان مالی داشتن", "ex": "I cannot afford a new phone.", "ex_fa": "توان خرید گوشی نو را ندارم."},
        {"en": "deadline", "fa": "مهلت", "ex": "The deadline is next Monday.", "ex_fa": "مهلت تا دوشنبهٔ آینده است."},
        {"en": "reliable", "fa": "قابل اعتماد", "ex": "He is a reliable partner.", "ex_fa": "او شریک قابل اعتمادی است."},
        {"en": "waste", "fa": "هدر دادن", "ex": "Do not waste your time on it.", "ex_fa": "وقتت را برایش هدر نده."},
        {"en": "complain", "fa": "شکایت کردن", "ex": "Customers complain about the delay.", "ex_fa": "مشتریان از تأخیر شکایت می‌کنند."},
        {"en": "schedule", "fa": "برنامه ریختن", "ex": "Let us schedule a call for tomorrow.", "ex_fa": "بیا برای فردا یک تماس بگذاریم."},
        {"en": "offer", "fa": "پیشنهاد دادن", "ex": "They offer a discount for students.", "ex_fa": "آن‌ها به دانشجوها تخفیف می‌دهند."},
    ],
    "a": [
        {"en": "inevitable", "fa": "ناگزیر", "ex": "Change is inevitable in business.", "ex_fa": "تغییر در کار ناگزیر است."},
        {"en": "sustainable", "fa": "پایدار", "ex": "We need a sustainable plan.", "ex_fa": "به یک برنامهٔ پایدار نیاز داریم."},
        {"en": "underscore", "fa": "برجسته کردن", "ex": "The report underscores the risk.", "ex_fa": "گزارش آن خطر را برجسته می‌کند."},
        {"en": "ambiguous", "fa": "مبهم", "ex": "His answer was ambiguous.", "ex_fa": "پاسخ او مبهم بود."},
        {"en": "leverage", "fa": "بهره گرفتن", "ex": "Leverage data to grow faster.", "ex_fa": "برای رشد سریع‌تر از داده بهره بگیر."},
        {"en": "resilient", "fa": "تاب‌آور", "ex": "A resilient team survives hard times.", "ex_fa": "تیم تاب‌آور از روزهای سخت می‌گذرد."},
        {"en": "mitigate", "fa": "کاهش دادن", "ex": "Insurance mitigates the loss.", "ex_fa": "بیمه میزان خسارت را کم می‌کند."},
        {"en": "compelling", "fa": "قانع‌کننده", "ex": "She gave a compelling reason.", "ex_fa": "او دلیل قانع‌کننده‌ای آورد."},
    ],
}


def pool(level: str) -> list[dict]:
    return WORDS.get(level) or WORDS["b"]


def find(word: str) -> dict | None:
    key = (word or "").strip().lower()
    for items in WORDS.values():
        for item in items:
            if item["en"] == key:
                return item
    return None
