"""Indices progressifs. Le diagnostic attendu n'est pas donné à l'étudiant."""
import re

from cases.scoring import _fold
from intelligence.exceptions import AIUnavailable
from intelligence.models import TutorHint
from intelligence.schemas.tutor import TutorResponse
from intelligence.services.provider import generate_structured
from intelligence.services.rag import retrieve
from intelligence.services.student_profile import record_event

UNAVAILABLE = "L'analyse IA est temporairement indisponible. Votre évaluation habituelle reste disponible."

GUIDE = {
    0: "Dis seulement où regarder dans le récit déjà visible. Aucun diagnostic, aucun traitement.",
    1: "Pose une seule question. N'y réponds pas.",
    2: "Nomme une catégorie de signe encore absent du travail de l'étudiant, pas le nom de la maladie.",
    3: "Renvoie l'étudiant vers un fait déjà écrit dans le récit, sans le conclure.",
    4: "Réduis le champ à une famille de problèmes. N'écris ni le diagnostic attendu ni le nom du traitement.",
}

FALLBACK = {
    0: "Relisez le début du récit : que s'est-il passé, et depuis combien de temps ?",
    1: "Quel élément déjà écrit changerait votre hypothèse si vous le preniez au sérieux ?",
    2: "Il manque encore une catégorie : le mode d'installation, les constantes, ou le contexte.",
    3: "Revenez au motif d'arrivée et aux constantes. Qu'est-ce qui n'est pas encore dans votre résumé ?",
    4: "Votre hypothèse doit relier le motif d'arrivée et les constantes. Laquelle fait ce lien ?",
}


def _redact(text, case):
    cleaned = text or ""
    for needle in [case.expected_diagnosis, *(case.expected_keywords or [])]:
        if needle and len(str(needle).strip()) > 2:
            cleaned = re.sub(re.escape(str(needle)), "un élément du cas", cleaned, flags=re.IGNORECASE)
    return cleaned


def _leaks(message, case):
    folded = _fold(message)
    diagnosis = _fold(case.expected_diagnosis)
    title = _fold(case.title)
    for secret in (diagnosis, title):
        if len(secret) >= 4 and secret in folded:
            return True
    return False


def hint_rows(attempt):
    return [
        {
            "id": hint.id,
            "level": hint.level,
            "message": hint.message,
            "topic": hint.topic,
            "revealed_answer": hint.revealed_answer,
            "created_at": hint.created_at.isoformat(),
        }
        for hint in TutorHint.objects.filter(attempt=attempt)
    ]


def _prompt(attempt, level, excerpts):
    case = attempt.case
    return (
        "Tu es un tuteur dans une simulation pédagogique. Tu n'es pas un médecin. "
        f"Niveau d'indice demandé : {level}. {GUIDE[level]} "
        "Réponds en JSON avec les clés level, message, revealed_answer, topic, insufficient_context. "
        "revealed_answer doit rester false. message est une ou deux phrases en français. "
        "N'invente aucun signe absent du récit. Si le récit ne suffit pas, insufficient_context=true "
        "et pose une question au lieu d'affirmer.\n\n"
        f"Spécialité : {case.specialty}.\n"
        f"Récit visible : {(case.narrative or case.summary or '')[:1400]}\n"
        f"Travail de l'étudiant : mots-clés {attempt.keywords}; "
        f"résumé {(attempt.summary or '')[:500]}; diagnostic proposé : {attempt.diagnosis or 'aucun'}.\n"
        f"Extraits du cas, déjà expurgés : {' | '.join(excerpts) if excerpts else 'aucun document indexé.'}"
    )


def next_hint(attempt):
    if attempt.status != "in_progress":
        raise ValueError("locked")
    level = TutorHint.objects.filter(attempt=attempt).count()
    if level > 4:
        return None
    case = attempt.case
    try:
        retrieved = retrieve(
            f"{case.specialty} {(attempt.summary or case.narrative or '')[:240]}",
            case_id=case.id,
            specialty=case.specialty,
            top_k=3,
        )
        excerpts = [_redact(chunk["text"], case)[:400] for chunk in retrieved.get("chunks") or []]
    except Exception:
        excerpts = []
    try:
        result = generate_structured(
            TutorResponse,
            [{"role": "user", "content": _prompt(attempt, level, excerpts)}],
            operation="tutor",
            user=attempt.student,
            attempt=attempt,
        )
    except AIUnavailable:
        return UNAVAILABLE
    message = (result.message or "").strip()
    too_broad = level <= 1 and len(message) > 220
    if result.revealed_answer or not message or _leaks(message, case) or too_broad:
        message = FALLBACK[level]
    hint = TutorHint.objects.create(
        attempt=attempt,
        student=attempt.student,
        case=case,
        level=level,
        message=message[:600],
        topic=(result.topic or "")[:80],
        revealed_answer=False,
        insufficient_context=bool(result.insufficient_context),
    )
    record_event(
        attempt.student, "HINT_REQUESTED", case=case, attempt=attempt, detail=f"niveau {level}",
    )
    return hint
