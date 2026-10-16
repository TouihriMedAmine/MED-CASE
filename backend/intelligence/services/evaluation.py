"""Évaluation du raisonnement après soumission.

Le score automatique et la note du formateur ne sont pas modifiés.
"""
from datetime import timedelta

from django.utils import timezone

from cases.scoring import map_text, score_attempt
from intelligence.exceptions import AIUnavailable
from intelligence.models import AttemptAnalysis, ReasoningEvent, StudentErrorPattern
from intelligence.schemas.debrief import StudentDebrief
from intelligence.schemas.reasoning import ReasoningEvaluation
from intelligence.services.provider import generate_structured
from intelligence.services.rag import retrieve
from intelligence.services.student_profile import apply_reasoning_scores
from intelligence.taxonomy import ERROR_LABELS, ERROR_TYPES, EVENT_LABELS

UNAVAILABLE = "L'analyse IA est temporairement indisponible. Votre évaluation habituelle reste disponible."


def _clip(items, limit=6):
    cleaned = []
    for item in items or []:
        text = str(item).strip()
        if text:
            cleaned.append(text[:240])
        if len(cleaned) >= limit:
            break
    return cleaned


def _context(attempt):
    case = attempt.case
    result = score_attempt(case, attempt)
    events = [
        EVENT_LABELS.get(event.kind, event.kind)
        for event in ReasoningEvent.objects.filter(attempt=attempt).order_by("created_at")[:12]
    ]
    try:
        retrieved = retrieve(
            f"{attempt.diagnosis} {case.title} {(attempt.summary or '')[:240]}",
            case_id=case.id,
            specialty=case.specialty,
            top_k=4,
        )
    except Exception:
        retrieved = {"chunks": []}
    excerpts = [chunk["text"][:500] for chunk in retrieved.get("chunks") or []]
    return result, events, excerpts


def _reasoning_prompt(attempt, result, events, excerpts):
    case = attempt.case
    missed = ", ".join(result["keyword_missed"][:8]) or "aucun"
    return (
        "Évalue le raisonnement d'un étudiant dans une simulation pédagogique. "
        "Réponds uniquement en JSON français avec ces clés : "
        "diagnosis_score, reasoning_score, evidence_score, treatment_score, overall_reasoning_score "
        "(nombres de 0 à 100), strengths, weaknesses, recommendations (listes de phrases courtes), "
        "errors (liste d'objets type, severity, explanation, confidence). "
        f"type doit être l'un de : {', '.join(ERROR_TYPES)}. severity : low, medium ou high. "
        "confidence est un nombre entre 0 et 1. "
        "Juge la justification, pas seulement le mot final. N'invente aucun signe absent du cas. "
        "Ne recopie pas le score automatique. Si le traitement n'est pas abordé, baisse treatment_score "
        "au lieu d'inventer une prescription.\n\n"
        f"Cas : {case.title} ({case.specialty}).\n"
        f"Récit : {(case.narrative or case.summary or '')[:1600]}\n"
        f"Notes : {(case.clinical_notes or '')[:800]}\n"
        f"Diagnostic attendu : {case.expected_diagnosis}\n"
        f"Mots-clés manquants : {missed}\n"
        f"Réponse : mots-clés {attempt.keywords}; résumé {(attempt.summary or '')[:900]}; "
        f"carte {map_text(attempt.map_nodes) or 'vide'}; diagnostic proposé : {attempt.diagnosis or 'absent'}.\n"
        f"Score automatique, à ne pas recopier : {attempt.auto_score}.\n"
        f"Étapes observées : {', '.join(events) or 'aucune'}. Ouvrir le cas n'est pas une erreur.\n"
        f"Extraits validés : {' | '.join(excerpts) if excerpts else 'aucun document indexé, utilise seulement le cas ci-dessus.'}"
    )


def _debrief_prompt(attempt, reasoning):
    case = attempt.case
    return (
        "Rédige un débrief pédagogique en JSON français avec les clés : "
        "did_well, missed, reasoning_errors, pattern, competencies_affected, "
        "recommended_revision, recommended_next_focus, why_wrong. "
        "Les listes sont courtes. competencies_affected utilise des codes parmi "
        "history_taking, clinical_observation, differential_diagnosis, diagnostic_reasoning, "
        "treatment_selection, treatment_justification, clinical_communication, clinical_decision_making. "
        "Si le diagnostic est correct, why_wrong explique la limite restante au lieu d'inventer une erreur. "
        "N'invente aucun signe.\n\n"
        f"Cas : {case.title}. Diagnostic attendu : {case.expected_diagnosis}. "
        f"Diagnostic proposé : {attempt.diagnosis or 'absent'}.\n"
        f"Évaluation : {reasoning.model_dump()}"
    )


def _store_errors(attempt, errors):
    StudentErrorPattern.objects.filter(attempt=attempt, origin="reasoning").delete()
    rows = []
    for error in errors:
        if error.type not in ERROR_TYPES:
            continue
        severity = error.severity if error.severity in ("low", "medium", "high") else "medium"
        rows.append(StudentErrorPattern(
            student=attempt.student,
            attempt=attempt,
            case=attempt.case,
            error_type=error.type,
            origin="reasoning",
            severity=severity,
            explanation=(error.explanation or "")[:240],
            confidence=error.confidence,
        ))
    if rows:
        StudentErrorPattern.objects.bulk_create(rows)


def _mark(analysis, status, detail=""):
    analysis.status = status
    analysis.detail = (detail or "")[:240]
    analysis.save(update_fields=["status", "detail", "updated_at"])
    return analysis


def fill_debrief(attempt):
    """Complète le texte quand le score de raisonnement est déjà enregistré."""
    analysis = AttemptAnalysis.objects.filter(attempt=attempt, status=AttemptAnalysis.Status.READY).first()
    if analysis is None or analysis.debrief.get("why_wrong"):
        return analysis
    reasoning = ReasoningEvaluation(
        diagnosis_score=analysis.diagnosis_score or 0,
        reasoning_score=analysis.reasoning_score or 0,
        evidence_score=analysis.evidence_score or 0,
        treatment_score=analysis.treatment_score or 0,
        overall_reasoning_score=analysis.overall_reasoning_score or 0,
        strengths=analysis.strengths,
        weaknesses=analysis.weaknesses,
        recommendations=analysis.recommendations,
    )
    debrief = generate_structured(
        StudentDebrief,
        [{"role": "user", "content": _debrief_prompt(attempt, reasoning)}],
        operation="debrief",
        user=attempt.student,
        attempt=attempt,
    )
    analysis.debrief = debrief.model_dump()
    analysis.save(update_fields=["debrief", "updated_at"])
    return analysis


def evaluate_attempt(attempt, *, refresh=False):
    if attempt.status not in ("submitted", "graded"):
        raise ValueError("submitted")
    existing = AttemptAnalysis.objects.filter(attempt=attempt).first()
    fresh_enough = existing and existing.updated_at >= timezone.now() - timedelta(minutes=3)
    if existing and existing.status == AttemptAnalysis.Status.READY and not refresh:
        return existing
    if existing and existing.status == AttemptAnalysis.Status.RUNNING and fresh_enough and not refresh:
        return existing
    analysis, _created = AttemptAnalysis.objects.update_or_create(
        attempt=attempt,
        defaults={"status": AttemptAnalysis.Status.RUNNING, "detail": ""},
    )
    try:
        result, events, excerpts = _context(attempt)
        reasoning = generate_structured(
            ReasoningEvaluation,
            [{"role": "user", "content": _reasoning_prompt(attempt, result, events, excerpts)}],
            operation="reasoning",
            user=attempt.student,
            attempt=attempt,
        )
        try:
            debrief = generate_structured(
                StudentDebrief,
                [{"role": "user", "content": _debrief_prompt(attempt, reasoning)}],
                operation="debrief",
                user=attempt.student,
                attempt=attempt,
            )
            debrief_data = debrief.model_dump()
        except AIUnavailable:
            debrief_data = {}
    except AIUnavailable as exc:
        return _mark(analysis, AttemptAnalysis.Status.UNAVAILABLE, str(exc) or UNAVAILABLE)
    analysis.diagnosis_score = reasoning.diagnosis_score
    analysis.reasoning_score = reasoning.reasoning_score
    analysis.evidence_score = reasoning.evidence_score
    analysis.treatment_score = reasoning.treatment_score
    analysis.overall_reasoning_score = reasoning.overall_reasoning_score
    analysis.strengths = _clip(reasoning.strengths)
    analysis.weaknesses = _clip(reasoning.weaknesses)
    analysis.recommendations = _clip(reasoning.recommendations)
    analysis.errors = [
        error.model_dump() for error in reasoning.errors if error.type in ERROR_TYPES
    ][:8]
    analysis.debrief = debrief_data
    analysis.status = AttemptAnalysis.Status.READY
    analysis.detail = ""
    analysis.save()
    _store_errors(attempt, reasoning.errors)
    apply_reasoning_scores(
        attempt,
        reasoning=reasoning.overall_reasoning_score,
        evidence=reasoning.evidence_score,
        diagnosis=reasoning.diagnosis_score,
        treatment=reasoning.treatment_score,
    )
    return analysis


def analysis_payload(attempt):
    analysis = AttemptAnalysis.objects.filter(attempt=attempt).first()
    debrief = analysis.debrief if analysis else {}
    ready = bool(analysis and analysis.status == AttemptAnalysis.Status.READY)
    detail = ""
    if analysis and analysis.status == AttemptAnalysis.Status.UNAVAILABLE:
        detail = analysis.detail or UNAVAILABLE
    elif analysis and analysis.status == AttemptAnalysis.Status.RUNNING:
        detail = "L'analyse du raisonnement est en cours."
    errors = []
    for error in (analysis.errors if ready else []):
        errors.append({
            "type": error.get("type"),
            "label": ERROR_LABELS.get(error.get("type"), error.get("type")),
            "severity": error.get("severity") or "medium",
            "explanation": error.get("explanation") or "",
            "confidence": error.get("confidence"),
        })
    return {
        "available": ready,
        "status": analysis.status if analysis else "absent",
        "detail": detail,
        "deterministic_score": attempt.auto_score,
        "ai_reasoning_score": analysis.overall_reasoning_score if ready else None,
        "trainer_score": attempt.final_score,
        "diagnosis_score": analysis.diagnosis_score if ready else None,
        "reasoning_score": analysis.reasoning_score if ready else None,
        "evidence_score": analysis.evidence_score if ready else None,
        "treatment_score": analysis.treatment_score if ready else None,
        "strengths": analysis.strengths if ready else [],
        "weaknesses": analysis.weaknesses if ready else [],
        "recommendations": analysis.recommendations if ready else [],
        "errors": errors,
        "debrief": debrief if ready else {},
        "why_wrong": (debrief or {}).get("why_wrong") or "",
    }


def replay_payload(attempt):
    events = ReasoningEvent.objects.filter(attempt=attempt).order_by("created_at")
    return {
        "case": attempt.case.title,
        "events": [
            {
                "kind": event.kind,
                "label": EVENT_LABELS.get(event.kind, event.kind),
                "detail": event.detail,
                "created_at": event.created_at.isoformat(),
            }
            for event in events
        ],
    }
