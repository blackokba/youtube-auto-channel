"""
pexels_integration.py - يجيب صورة خلفية ذات علاقة بموضوع كل سؤال من Pexels
(مجاني)، باش تستعمل كخلفية مموهة (blurred) وراء واجهة Terminal — يزيد
تنوع بصري ويحسّن الانتشار. اختياري تمامًا: لو المفتاح غير موجود أو الطلب
فشل، الفيديو كيرجع للخلفية السوداء العادية بلا أي مشكل.
"""
import os

import requests

from src.config import Config
from src.logger import Logger

PEXELS_SEARCH_URL = "https://api.pexels.com/v1/search"


def fetch_background_image(query: str, save_path: str) -> str | None:
    """
    يبحث فـ Pexels على صورة عمودية ذات علاقة بـ query، يحمّلها لـ save_path.
    يرجّع save_path عند النجاح، أو None (الاستعمال اختياري ومايوقفش الفيديو).
    """
    if not Config.PEXELS_API_KEY:
        return None

    try:
        resp = requests.get(
            PEXELS_SEARCH_URL,
            headers={"Authorization": Config.PEXELS_API_KEY},
            params={"query": query, "per_page": 5, "orientation": "portrait"},
            timeout=15,
        )
        resp.raise_for_status()
        photos = resp.json().get("photos", [])
        if not photos:
            return None

        image_url = photos[0]["src"]["large2x"]
        img_resp = requests.get(image_url, timeout=20)
        img_resp.raise_for_status()

        with open(save_path, "wb") as f:
            f.write(img_resp.content)

        return save_path

    except Exception as e:
        Logger.warning(f"Pexels background fetch failed for '{query}': {e}")
        return None
