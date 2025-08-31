import os
from typing import List, Tuple, Optional

from dotenv import load_dotenv
from openai import OpenAI

from app.utils import HEALTH_GUARDRAIL, get_logger

load_dotenv()
log = get_logger("generation")

CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")

_client = None
try:
    _client = OpenAI()
except Exception as e:
    log.error(f"OpenAI init failed: {e}")

SYSTEM_PROMPT = (
    HEALTH_GUARDRAIL + "\n" +
    "סגנון: תמציתי וברור. אם אינך בטוח — אמור זאת בפירוש והצע לפנות לרוקח/רופא. "
    "תמיד הוסף בסוף 'מקורות' ותן קישורים."
)


def answer_with_context(question: str, ctx_items: list[tuple[str, dict]], intent: str = "general", history: Optional[List[str]] = None):
    # אם זה smalltalk כבר טופל ב-main, כאן לא נגיע

    # האם יש הקשר רלוונטי בכלל?
    used_context = bool(ctx_items)

    # בונה טקסט הקשר למודל רק אם יש מה לצרף
    context_lines = []
    sources = []
    for i, (text, meta) in enumerate(ctx_items, 1):
        src = meta.get("source") or ""
        ttl = meta.get("friendly_title") or meta.get("title") or ""
        context_lines.append(f"[{i}] מקור: {ttl} — {src}\n{text}")
        # מקורות ייחודיים בלבד
        label = f"{ttl} — {src}" if ttl else src
        if label and label not in sources:
            sources.append(label)

    # הנחיה: ציין מקורות רק אם השתמשנו בהקשר
    SYSTEM = (
        HEALTH_GUARDRAIL + "\n" +
        "ענה בעברית פשוטה, תמציתית וברורה. אם אינך בטוח – אמור זאת במפורש.\n"
        "אם המידע מבוסס על קטעי ידע שסופקו – הוסף בסוף 'מקורות' כרשימה עם שם המקור ותיאור קצר.\n"
        "אם לא סופקו קטעי ידע (שיחת חולין, הודעת מערכת וכו') – אל תציג מקורות כלל."
    )

    if used_context:
        user_prompt = (
            f"שאלה: {question}\n\n"
            f"קטעי ידע רלוונטיים (היצמד לעובדות):\n" + "\n\n".join(context_lines) + "\n\n"
            "כתוב תשובה קצרה (עד שתי פסקאות). אם השתמשת במידע, הוסף אחר כך רשימת 'מקורות'."
        )
    else:
        user_prompt = (
            f"שאלה: {question}\n"
            "לא נמצאו קטעי ידע רלוונטיים מהאתר. השב בקצרה שלא ניתן לענות ללא מקור מהאתר והצע לנסח אחרת. אל תוסיף עובדות חדשות."
        )

    history_lines = []
    for h in (history or [])[-6:]:
        if not h:
            continue
        history_lines.append(f"• {h}")

    history_block = ("היסטוריית שיחה קצרה (להקשר בלבד):\n" + "\n".join(history_lines)) if history_lines else None

    messages = [
        {"role": "system", "content": SYSTEM},
    ]
    if history_block:
        messages.append({"role": "system", "content": history_block})
    messages.append({"role": "user", "content": user_prompt})

    if _client is None:
        # fail gracefully; no model call
        return (
            "שירות ה‑AI אינו זמין כרגע. נסו שוב מאוחר יותר או פנו לנציג.",
            [],
            [],
        )
    try:
        r = _client.chat.completions.create(
        model=CHAT_MODEL,
        temperature=0.2,
        messages=messages,
        )
        answer = r.choices[0].message.content
    except Exception as e:
        log.error(f"OpenAI chat call failed: {e}")
        return (
            "לא הצלחתי לעבד את הבקשה כעת. נסו שוב מאוחר יותר או פנו לנציג.",
            [],
            [],
        )

    # מחזיר מקורות ורשימת קטעים אם השתמשנו בהקשר
    return answer, (sources if used_context else []), (ctx_items if used_context else [])


