"""
AsilMedia.net dan kino ma'lumotlarini olish (scraper)
Faqat metadata oladi: nomi, yili, janri, davlati, tavsifi
Video fayllarini OLMAYDI!
"""
import re
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import unquote


# Kirill → O'zbek janr tarjimasi
GENRE_MAP = {
    "боевик": "Jangari", "боевики": "Jangari",
    "комедия": "Komediya", "комедии": "Komediya",
    "фантастика": "Fantastika",
    "триллер": "Triller", "триллеры": "Triller",
    "драма": "Drama", "драмы": "Drama",
    "ужасы": "Qo'rqinchli",
    "мелодрама": "Melodrama", "мелодрамы": "Melodrama",
    "детектив": "Detektiv", "детективы": "Detektiv",
    "мультфильм": "Multfilm", "мультфильмы": "Multfilm",
    "документальный": "Hujjatli", "документальные": "Hujjatli",
    "исторический": "Tarixiy", "исторические": "Tarixiy",
    "приключения": "Sarguzasht",
    "криминал": "Jinoyat",
    "военный": "Harbiy", "военные": "Harbiy",
    "семейный": "Oilaviy", "семейные": "Oilaviy",
    "спорт": "Sport",
    "фэнтези": "Fanteziya",
    "биография": "Biografik", "биографии": "Biografik",
    "музыка": "Musiqiy",
    "романтика": "Romantik",
    "вестерн": "Vestern", "вестерны": "Vestern",
    "аниме": "Anime",
}

# Kirill → O'zbek davlat tarjimasi
COUNTRY_MAP = {
    "сша": "AQSh",
    "великобритания": "Buyuk Britaniya",
    "индия": "Hindiston",
    "турция": "Turkiya",
    "южная корея": "Janubiy Koreya",
    "корея": "Koreya",
    "япония": "Yaponiya",
    "китай": "Xitoy",
    "франция": "Fransiya",
    "германия": "Germaniya",
    "италия": "Italiya",
    "испания": "Ispaniya",
    "россия": "Rossiya",
    "канада": "Kanada",
    "австралия": "Avstraliya",
    "мексика": "Meksika",
    "бразилия": "Braziliya",
    "колумбия": "Kolumbiya",
    "таиланд": "Tailand",
    "иран": "Eron",
    "узбекистан": "O'zbekiston",
    "гонконг": "Gonkong",
    "казахстан": "Qozog'iston",
}


def translate_genre(genre_ru: str) -> str:
    """Kirill janrni O'zbek tiliga tarjima qilish"""
    return GENRE_MAP.get(genre_ru.lower().strip(), genre_ru)


def translate_country(country_ru: str) -> str:
    """Kirill davlatni O'zbek tiliga tarjima qilish"""
    return COUNTRY_MAP.get(country_ru.lower().strip(), country_ru)


async def scrape_asilmedia(url: str) -> dict | None:
    """
    AsilMedia sahifasidan kino ma'lumotlarini olish.
    
    Returns:
        dict: {title, year, genre, country, description} yoki None
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status != 200:
                    return None
                html = await resp.text()
        
        soup = BeautifulSoup(html, "html.parser")
        
        result = {
            "title": None,
            "year": None,
            "genre": None,
            "country": None,
            "description": None,
        }
        
        # === NOMI ===
        # Title dan olish va tozalash
        title_tag = soup.find("title")
        if title_tag:
            raw_title = title_tag.text.strip()
            # "... » AsilMedia..." qismini olib tashlash
            raw_title = raw_title.split("»")[0].strip()
            # "Uzbek tilida..." qismini olib tashlash
            for cut in ["Uzbek tilida", "uzbek tilida", "O'zbekcha tarjima", 
                        "Full HD", "tas-ix", "skachat", "Barcha qismlar",
                        "O'zbek tilida", "Uzbekcha tarjima"]:
                raw_title = raw_title.split(cut)[0].strip()
            # Oxiridagi yilni olib tashlash (title da alohida olamiz)
            raw_title = re.sub(r'\s+\d{4}\s*$', '', raw_title).strip()
            result["title"] = raw_title
        
        # === YIL, JANR, DAVLAT — xfsearch linklar orqali ===
        all_links = soup.find_all("a")
        
        years = []
        genres = []
        countries = []
        
        for link in all_links:
            href = link.get("href", "")
            text = link.text.strip()
            
            # Yil
            if "/xfsearch/year/" in href and text.isdigit():
                years.append(int(text))
            
            # Janr  
            if "/xfsearch/genre/" in href and text:
                genre_name = unquote(href.split("/genre/")[-1].rstrip("/"))
                genres.append(translate_genre(genre_name))
            
            # Davlat
            if "/xfsearch/world/" in href and text:
                country_name = unquote(href.split("/world/")[-1].rstrip("/"))
                countries.append(translate_country(country_name))
        
        if years:
            result["year"] = max(years)  # Eng katta yilni olish
        
        if genres:
            # Takrorlarni olib tashlash
            unique_genres = list(dict.fromkeys(genres))
            result["genre"] = ", ".join(unique_genres[:3])  # Max 3 ta janr
        
        if countries:
            unique_countries = list(dict.fromkeys(countries))
            result["country"] = ", ".join(unique_countries)
        
        # === TAVSIF ===
        # Fs-description klassidan to'liq matnni olish
        desc = ""
        desc_div = soup.find("div", class_="fs-description")
        if desc_div:
            desc = desc_div.get_text(strip=True)
        elif og_desc := soup.find("meta", property="og:description"):
            desc = og_desc.get("content", "").strip()
            
        if len(desc) > 10:
            # Ruscha qismini olib tashlash (agar ketma-ket 3 ta ruscha so'z kelsa)
            match = re.search(r'([.!?]\s*)?[А-ЯЁа-яё]+\s+[А-ЯЁа-яё]+\s+[А-ЯЁа-яё]+', desc)
            if match:
                desc = desc[:match.start()].strip('. ').strip()
            result["description"] = desc
        
        return result
        
    except Exception as e:
        return None
