"""Traditional South Indian bridal jewelry heritage quiz routes."""

from __future__ import annotations

from flask import Blueprint, current_app, flash, g, render_template, request

from app.security import login_required
from app.services.quiz_service import QUIZ_QUESTIONS, evaluate_quiz_and_mint_coupon

quiz_bp = Blueprint("quiz", __name__, url_prefix="/quiz")


def _store():
    return current_app.extensions["store"]


@quiz_bp.route("", methods=["GET"])
def quiz_home():
    past_coupons = []
    past_attempts = []
    if g.current_user:
        store = _store()
        past_coupons = store.list_user_coupons(g.current_user["user_id"])
        past_attempts = store.list_user_quiz_attempts(g.current_user["user_id"])

    return render_template(
        "quiz.html",
        questions=QUIZ_QUESTIONS,
        result=None,
        past_coupons=past_coupons,
        past_attempts=past_attempts,
    )


@quiz_bp.route("/submit", methods=["POST"])
@login_required
def quiz_submit():
    store = _store()
    submitted = {q["id"]: request.form.get(q["id"], "") for q in QUIZ_QUESTIONS}
    result = evaluate_quiz_and_mint_coupon(
        store,
        user_id=g.current_user["user_id"],
        submitted_answers=submitted,
    )
    coupon = result["coupon"]
    flash(
        f"Congratulations! You earned heritage coupon {coupon['coupon_code']} for {coupon['discount_percent']}% off.",
        "success",
    )
    past_coupons = store.list_user_coupons(g.current_user["user_id"])
    past_attempts = store.list_user_quiz_attempts(g.current_user["user_id"])
    return render_template(
        "quiz.html",
        questions=QUIZ_QUESTIONS,
        result=result,
        past_coupons=past_coupons,
        past_attempts=past_attempts,
    )
