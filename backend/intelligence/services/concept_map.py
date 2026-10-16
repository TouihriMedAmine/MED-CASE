"""Lecture sémantique de la carte. Le score automatique des nœuds n'est pas modifié."""
from cases.scoring import _fold, map_text, node_label
from intelligence.exceptions import AIUnavailable
from intelligence.models import ConceptMapReview
from intelligence.schemas.case_generation import ConceptMapEvaluation
from intelligence.services.provider import generate_structured

UNAVAILABLE = "L'analyse IA est temporairement indisponible. Votre évaluation habituelle reste disponible."


def _clip(items, limit=6):
    cleaned = []
    for item in items or []:
        text = str(item).strip()
        if text:
            cleaned.append(text[:180])
        if len(cleaned) >= limit:
            break
    return cleaned


def _nodes(attempt):
    nodes = []
    seen = set()
    for raw in attempt.map_nodes or []:
        label = node_label(raw)
        key = _fold(label)
        if label and key and key not in seen:
            seen.add(key)
            nodes.append(label)
    return nodes


def _covers(keyword, nodes):
    folded = _fold(keyword)
    if not folded:
        return False
    for node in nodes:
        other = _fold(node)
        if not other:
            continue
        if folded in other or other in folded:
            return True
    return False


def _missing(case, nodes):
    missing = []
    for keyword in case.expected_keywords or []:
        label = str(keyword).strip()
        if label and not _covers(label, nodes):
            missing.append(label)
    return missing[:6]


def _grounded(items, nodes):
    anchors = [_fold(node) for node in nodes if len(_fold(node)) >= 3]
    kept = []
    for item in _clip(items):
        folded = _fold(item)
        if any(anchor in folded for anchor in anchors):
            kept.append(item)
    return kept


def _cap(case, nodes, score):
    keys = [str(item).strip() for item in (case.expected_keywords or []) if str(item).strip()]
    if case.expected_diagnosis:
        keys.append(case.expected_diagnosis)
    hits = sum(1 for key in keys if _covers(key, nodes))
    if keys and hits == 0:
        return min(score, 40)
    return score


def _store(attempt, **fields):
    review, _ = ConceptMapReview.objects.update_or_create(attempt=attempt, defaults=fields)
    return review


def concept_payload(attempt):
    review = ConceptMapReview.objects.filter(attempt=attempt).first()
    ready = bool(review and review.status == ConceptMapReview.Status.READY)
    detail = ""
    if review and review.status == ConceptMapReview.Status.UNAVAILABLE:
        detail = review.detail or UNAVAILABLE
    return {
        "available": ready,
        "status": review.status if review else "absent",
        "detail": detail,
        "score": review.score if ready else None,
        "deterministic_score": attempt.auto_score,
        "deterministic_map": (attempt.axis_scores or {}).get("map"),
        "missing_concepts": review.missing_concepts if ready else [],
        "incorrect_relationships": review.incorrect_relationships if ready else [],
        "strengths": review.strengths if ready else [],
        "feedback": review.feedback if ready else [],
        "node_count": len(_nodes(attempt)),
    }


def _prompt(attempt):
    case = attempt.case
    return (
        "Lis la carte conceptuelle d'un étudiant dans une simulation pédagogique. "
        "Réponds en JSON français : score (0 à 100), missing_concepts, incorrect_relationships, "
        "strengths, feedback. Ce sont des listes de phrases courtes, sauf score. "
        "score juge le sens des liens, pas le nombre de nœuds. Ne recopie pas le score automatique. "
        "Une relation incorrecte doit citer un nœud que l'étudiant a écrit. "
        "N'invente aucun signe absent du cas. N'ajoute pas de traitement qui n'est pas dans la carte.\n\n"
        f"Cas : {case.title} ({case.specialty}).\n"
        f"Récit : {(case.narrative or case.summary or '')[:1200]}\n"
        f"Notions attendues : {', '.join(case.expected_keywords or []) or 'aucune'}.\n"
        f"Diagnostic attendu : {case.expected_diagnosis or 'non précisé'}.\n"
        f"Nœuds de l'étudiant : {map_text(attempt.map_nodes) or 'aucun'}.\n"
        f"Score automatique, à ne pas recopier : {attempt.auto_score}."
    )


def review_concept_map(attempt, refresh=False):
    existing = ConceptMapReview.objects.filter(attempt=attempt).first()
    if existing and existing.status == ConceptMapReview.Status.READY and not refresh:
        return existing
    nodes = _nodes(attempt)
    if not nodes:
        return _store(
            attempt,
            status=ConceptMapReview.Status.READY,
            score=0,
            missing_concepts=_missing(attempt.case, nodes),
            incorrect_relationships=[],
            strengths=[],
            feedback=["La carte ne contient aucun nœud."],
            detail="",
        )
    try:
        result = generate_structured(
            ConceptMapEvaluation,
            [{"role": "user", "content": _prompt(attempt)}],
            operation="concept_map",
            user=attempt.student,
            attempt=attempt,
        )
    except AIUnavailable as exc:
        return _store(
            attempt,
            status=ConceptMapReview.Status.UNAVAILABLE,
            score=None,
            missing_concepts=[],
            incorrect_relationships=[],
            strengths=[],
            feedback=[],
            detail=str(exc) or UNAVAILABLE,
        )
    return _store(
        attempt,
        status=ConceptMapReview.Status.READY,
        score=_cap(attempt.case, nodes, float(result.score)),
        missing_concepts=_missing(attempt.case, nodes),
        incorrect_relationships=_grounded(result.incorrect_relationships, nodes),
        strengths=_clip(result.strengths),
        feedback=_clip(result.feedback) or ["Lecture enregistrée. Elle ne modifie pas le score automatique."],
        detail="",
    )
