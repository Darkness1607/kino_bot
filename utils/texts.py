TEXTS = {
    "uz": {
        "start": "👋 Salom, <b>{name}</b>!\n\n🎬 Kino kodini yuboring va film keladi.\n\n🔍 Qidirish uchun /search ni bosing.",
        "subscribe": "❗️ Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:",
        "subscribed": "✅ Endi botdan foydalanishingiz mumkin.",
        "not_subscribed": "❌ Hali hamma kanallarga obuna bo'lmadingiz!",
        "movie_not_found": "❌ Bunday kodli kino topilmadi.\n\n🔍 /search orqali qidiring.",
        "search_prompt": "🔍 Kino nomini yozing:",
        "no_results": "❌ Hech narsa topilmadi.",
        "favorites_empty": "📭 Sevimlilar ro'yxati bo'sh.",
        "added_to_favorites": "❤️ Sevimlilarga qo'shildi!",
        "removed_from_favorites": "💔 Sevimlilardan o'chirildi.",
        "rate_prompt": "⭐️ Filmni baholang:",
        "rated": "✅ Rahmat! Bahoyingiz qabul qilindi.",
        "banned": "🚫 Siz botdan bloklangansiz!",
        "movie_caption": "🎬 <b>{title}</b>\n\n📝 <b>Tavsif:</b>\n<blockquote expandable>{description}</blockquote>\n🎭 Janr: {genre}\n📅 Yil: {year}\n🌍 Davlat: {country}\n👁 Ko'rishlar: {views}\n⭐️ Reyting: {rating}/10 ({votes} ovoz)",
        "menu": "📋 <b>Asosiy menyu</b>",
        "btn_search": "🔍 Qidirish",
        "btn_top": "🔥 TOP kinolar",
        "btn_new": "🆕 Yangi kinolar",
        "btn_genres": "🎭 Janrlar",
        "btn_favorites": "❤️ Sevimlilar",
        "btn_history": "🕐 Tarix",
        "btn_settings": "⚙️ Sozlamalar",
        "btn_referral": "👥 Do'st taklif qilish",
        "referral_text": "👥 <b>Do'st taklif qilish</b>\n\nSizning havolangiz:\n<code>{link}</code>\n\n👤 Takliflar: <b>{count}</b>",
    },
    "ru": {
        "start": "👋 Привет, <b>{name}</b>!\n\n🎬 Отправьте код фильма и получите его.",
        # ... boshqa kalitlarni ham qo'shing
    },
    "en": {
        "start": "👋 Hello, <b>{name}</b>!\n\n🎬 Send movie code to receive it.",
    }
}

def get_text(key: str, lang: str = "uz", **kwargs) -> str:
    text = TEXTS.get(lang, TEXTS["uz"]).get(key, TEXTS["uz"].get(key, key))
    return text.format(**kwargs) if kwargs else text
