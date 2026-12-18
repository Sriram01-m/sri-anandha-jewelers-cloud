"""Traditional South Indian bridal jewelry heritage quiz & coupon reward engine."""

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from app.repositories.base import DataStore

QUIZ_QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "q1",
        "question": "Which historic Tamil Nadu temple town is world-renowned for red and green Kemp temple jewelry worn by brides and classical dancers?",
        "options": [
            "Nagercoil",
            "Jaipur",
            "Surat",
            "Cuttack",
        ],
        "correct_index": 0,
        "explanation": "Nagercoil (alongside Vadasery artisans) is the historic heartland of hand-cut Kemp temple jewelry.",
    },
    {
        "id": "q2",
        "question": "What does the traditional bridal necklace 'Kasu Mala' literally translate to and symbolize?",
        "options": [
            "Lotus garland symbolizing detachment",
            "Garland of gold coins symbolizing Goddess Lakshmi's abundance",
            "Crescent moon chain for evening prayers",
            "Uncut diamond collar from Golconda",
        ],
        "correct_index": 1,
        "explanation": "'Kasu' means coin in Tamil and Malayalam; overlapping Lakshmi gold coins invoke prosperity.",
    },
    {
        "id": "q3",
        "question": "Which traditional South Indian bridal ornament is worn around the waist to cinch the Kanjeevaram silk saree?",
        "options": [
            "Vanki",
            "Netti Chutti",
            "Oddiyanam",
            "Jimikki",
        ],
        "correct_index": 2,
        "explanation": "The Oddiyanam (or Vaddanam) is the sculpted gold bridal waistbelt.",
    },
    {
        "id": "q4",
        "question": "What are the twin celestial ornaments traditionally pinned on either side of a South Indian bride's head beside the Netti Chutti?",
        "options": [
            "Surya Pirai (Sun) and Chandra Pirai (Moon)",
            "Nagas and Makara",
            "Attigai and Pathakkam",
            "Mattal and Kemp",
        ],
        "correct_index": 0,
        "explanation": "Surya Pirai and Chandra Pirai depict the radiant Sun and serene Moon crowning the bridal coiffure.",
    },
    {
        "id": "q5",
        "question": "What is the purpose of the 'Mattal' (Kaan Chain) attached to bridal Jhumkas?",
        "options": [
            "To measure gold carat purity",
            "To support heavy bell earrings by looping pearl chains into the hair",
            "To fasten the bridal Oddiyanam clasp",
            "To polish antique Nakshi reliefs",
        ],
        "correct_index": 1,
        "explanation": "Pearl or gold Mattal chains anchor heavy Jhumkas to the hair while framing the bride's face.",
    },
    {
        "id": "q6",
        "question": "In Chettinad heritage jewelry, what auspicious motif shapes the links of a 'Manga Mala'?",
        "options": [
            "Temple Pillar",
            "Mango Paisley",
            "Jasmine Bud",
            "Conch Shell",
        ],
        "correct_index": 1,
        "explanation": "'Manga' means mango—a timeless South Indian symbol of fertility, sweetness, and auspicious beginnings.",
    },
    {
        "id": "q7",
        "question": "Which BIS standard purity mark certifies traditional 22-karat South Indian bridal gold jewelry?",
        "options": [
            "750 Hallmark",
            "916 Hallmark",
            "585 Hallmark",
            "835 Hallmark",
        ],
        "correct_index": 1,
        "explanation": "22K gold contains 91.6% pure gold, stamped as 916 BIS Hallmark.",
    },
]


def _tier_for_score(score: int, total: int) -> tuple[str, int, int, int]:
    """Return (tier_name, discount_percent, max_discount_inr, min_order_inr)."""
    pct = (score / total) * 100 if total else 0
    if pct >= 85:
        return ("Maharani Heritage Patron", 12, 35000, 75000)
    if pct >= 55:
        return ("Kaveri Royal Connoisseur", 8, 22000, 50000)
    return ("Temple Heritage Visitor", 5, 12000, 30000)


def evaluate_quiz_and_mint_coupon(
    store: DataStore,
    *,
    user_id: str,
    submitted_answers: dict[str, str],
) -> dict[str, Any]:
    """Grade quiz submission, persist QuizAttempt, and mint a user-bound DynamoDB coupon."""
    score = 0
    total = len(QUIZ_QUESTIONS)
    review: list[dict[str, Any]] = []

    for q in QUIZ_QUESTIONS:
        raw_choice = submitted_answers.get(q["id"], "")
        try:
            chosen_idx = int(raw_choice)
        except (TypeError, ValueError):
            chosen_idx = -1
        is_correct = chosen_idx == q["correct_index"]
        if is_correct:
            score += 1
        review.append(
            {
                "id": q["id"],
                "question": q["question"],
                "chosen_index": chosen_idx,
                "correct_index": q["correct_index"],
                "chosen_text": q["options"][chosen_idx] if 0 <= chosen_idx < len(q["options"]) else "Not answered",
                "correct_text": q["options"][q["correct_index"]],
                "is_correct": is_correct,
                "explanation": q["explanation"],
            }
        )

    tier_name, discount_pct, max_disc, min_order = _tier_for_score(score, total)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=30)
    coupon_code = f"ANANDHA{discount_pct}-{secrets.token_hex(3).upper()}"

    coupon = {
        "coupon_code": coupon_code,
        "user_id": user_id,
        "discount_percent": discount_pct,
        "max_discount_inr": max_disc,
        "min_order_inr": min_order,
        "quiz_score": score,
        "quiz_total": total,
        "tier_name": tier_name,
        "is_used": False,
        "used_order_id": "",
        "expires_at": expires.isoformat(),
        "created_at": now.isoformat(),
    }
    store.create_coupon(coupon)

    attempt = {
        "attempt_id": f"QZA-{uuid.uuid4().hex[:10].upper()}",
        "user_id": user_id,
        "score": score,
        "total_questions": total,
        "percentage": round((score / total) * 100),
        "coupon_code": coupon_code,
        "answers_summary": [
            {"id": r["id"], "is_correct": r["is_correct"]} for r in review
        ],
        "created_at": now.isoformat(),
    }
    store.create_quiz_attempt(attempt)

    return {
        "attempt": attempt,
        "coupon": coupon,
        "review": review,
    }
