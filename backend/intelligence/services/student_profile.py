"""Mise à jour du profil à partir du barème existant et de la note du formateur.

Le score automatique de la copie n'est pas recalculé ici.
"""
from datetime import timedelta

from django.utils import timezone

from cases.models import Attempt
from cases.scoring import _fold

from intelligence.models import (
    ReasoningEvent, StudentCaseHistory, StudentCompetency, StudentErrorPattern, StudentProfile, TutorHint,
)
from intelligence.taxonomy import COMPETENCIES, ERROR_LABELS, ERROR_TYPES, EVENT_KINDS


def ensure_profile(user):
    profile, _ = StudentProfile.objects.get_or_create(user=user)
    existing = set(profile.competencies.values_list("code", flat=True))
    StudentCompetency.objects.bulk_create([
        StudentCompetency(profile=profile, code=code)
        for code, _label in COMPETENCIES
        if code not in existing
    ])
    return profile


def _rate(points, weight):
    if not weight:
        return 0.0
    return max(0.0, min(100.0, 100.0 * float(points or 0) / float(weight)))


def _difficulty_weight(level):
    return {1: 0.8, 2: 1.0, 3: 1.2}.get(level or 2, 1.0)


def _signals(attempt):
    case = attempt.case
    axes = attempt.axis_scores or {}
    return {
        "keywords": _rate(axes.get("keywords"), case.weight_keywords),
        "summary": _rate(axes.get("summary"), case.weight_summary),
        "map": _rate(axes.get("map"), case.weight_map),
        "diagnosis": _rate(axes.get("diagnosis"), case.weight_diagnosis),
    }


def _errors_for(attempt, signals):
    found = []
    expected = {_fold(word) for word in (attempt.case.expected_keywords or [])}
    given = {_fold(word) for word in (attempt.keywords or []) if str(word).strip()}
    if signals["keywords"] < 60:
        found.append(("MISSING_INFORMATION", "medium", "Plusieurs mots-clés attendus sont absents."))
    if given - expected:
        found.append(("IRRELEVANT_INFORMATION", "low", "Des mots-clés proposés ne font pas partie du cas."))
    if signals["keywords"] >= 60 and signals["diagnosis"] < 50:
        found.append(("PREMATURE_CLOSURE", "high", "Des éléments sont relevés, mais le diagnostic est arrêté trop tôt."))
    if signals["diagnosis"] < 40 and (attempt.diagnosis or "").strip():
        found.append(("WRONG_DIAGNOSIS", "high", "Le diagnostic proposé ne correspond pas à celui attendu pour ce cas."))
    elif 0 < signals["diagnosis"] < 100 and (attempt.diagnosis or "").strip():
        found.append(("UNJUSTIFIED_CONCLUSION", "medium", "Le diagnostic est incomplet ou insuffisamment justifié."))
    if signals["summary"] < 70:
        found.append(("INCOMPLETE_REASONING", "medium", "Le résumé ne couvre pas assez le cas."))
    if signals["map"] < 50:
        found.append(("INCOMPLETE_REASONING", "low", "La carte conceptuelle reste trop pauvre."))
    return found


def _mix(base, extra, weight=0.4):
    if extra is None:
        return base
    return (base * (1 - weight)) + (float(extra) * weight)


def _observation(code, row):
    """Chaque compétence lit un signal différent, pas la note globale."""
    keywords, summary, concept, diagnosis = row.keyword_rate, row.summary_rate, row.map_rate, row.diagnosis_rate
    decision = row.trainer_score if row.trainer_score is not None else (diagnosis * 0.6 + summary * 0.4)
    reasoning = getattr(row, "ai_reasoning_score", None)
    evidence = getattr(row, "ai_evidence_score", None)
    ai_diagnosis = getattr(row, "ai_diagnosis_score", None)
    treatment = getattr(row, "ai_treatment_score", None)
    mapping = {
        "history_taking": keywords,
        "clinical_observation": _mix(keywords * 0.7 + summary * 0.3, evidence, 0.35),
        "vital_interpretation": None,
        "laboratory_interpretation": None,
        "differential_diagnosis": _mix(concept * 0.75 + diagnosis * 0.25, ai_diagnosis, 0.35),
        "diagnostic_reasoning": _mix(diagnosis * 0.6 + concept * 0.4, reasoning, 0.5),
        "treatment_selection": treatment,
        "treatment_justification": treatment,
        "clinical_communication": summary,
        "clinical_decision_making": decision,
    }
    return mapping[code]


def recompute(profile):
    rows = list(StudentCaseHistory.objects.filter(student=profile.user))
    for competency in profile.competencies.all():
        weighted = []
        for row in rows:
            value = _observation(competency.code, row)
            if value is None:
                continue
            weight = _difficulty_weight(row.difficulty)
            if row.trainer_score is not None and competency.code == "clinical_decision_making":
                weight *= 1.25
            weighted.append((value, weight))
        if not weighted:
            competency.score = None
            competency.evidence = 0
        else:
            total = sum(weight for _value, weight in weighted)
            competency.score = round(sum(value * weight for value, weight in weighted) / total, 1)
            competency.evidence = len(weighted)
        competency.save(update_fields=["score", "evidence"])


def record_submission(attempt):
    if attempt.status not in (Attempt.Status.SUBMITTED, Attempt.Status.GRADED):
        return
    if not attempt.axis_scores:
        return
    signals = _signals(attempt)
    from intelligence.services.recommendations import observed_level
    history, _created = StudentCaseHistory.objects.update_or_create(
        attempt=attempt,
        defaults={
            "student": attempt.student,
            "case": attempt.case,
            "deterministic_score": attempt.auto_score,
            "trainer_score": attempt.final_score,
            "difficulty": attempt.case.level,
            "observed_level": observed_level(
                attempt.case.level,
                attempt.final_score if attempt.final_score is not None else attempt.auto_score,
            ),
            "keyword_rate": signals["keywords"],
            "summary_rate": signals["summary"],
            "map_rate": signals["map"],
            "diagnosis_rate": signals["diagnosis"],
            "hint_count": TutorHint.objects.filter(attempt=attempt).count(),
        },
    )
    StudentErrorPattern.objects.filter(attempt=attempt).delete()
    StudentErrorPattern.objects.bulk_create([
        StudentErrorPattern(
            student=attempt.student,
            attempt=attempt,
            case=attempt.case,
            error_type=error_type,
            severity=severity,
            explanation=explanation,
            confidence=0.8 if severity == "high" else 0.65,
        )
        for error_type, severity, explanation in _errors_for(attempt, signals)
        if error_type in ERROR_TYPES
    ])
    recompute(ensure_profile(attempt.student))
    return history


def record_trainer_grade(attempt):
    history = StudentCaseHistory.objects.filter(attempt=attempt).first()
    if history is None:
        record_submission(attempt)
        history = StudentCaseHistory.objects.filter(attempt=attempt).first()
    if history is None:
        return
    history.trainer_score = attempt.final_score
    history.save(update_fields=["trainer_score"])
    recompute(ensure_profile(attempt.student))


def apply_reasoning_scores(attempt, *, reasoning, evidence, diagnosis, treatment):
    """Le score de raisonnement s'ajoute au profil. Il ne remplace pas auto_score."""
    history = StudentCaseHistory.objects.filter(attempt=attempt).first()
    if history is None:
        record_submission(attempt)
        history = StudentCaseHistory.objects.filter(attempt=attempt).first()
    if history is None:
        return
    history.ai_reasoning_score = reasoning
    history.ai_evidence_score = evidence
    history.ai_diagnosis_score = diagnosis
    history.ai_treatment_score = treatment
    history.save(update_fields=[
        "ai_reasoning_score", "ai_evidence_score", "ai_diagnosis_score", "ai_treatment_score",
    ])
    recompute(ensure_profile(attempt.student))


def sync_existing(user):
    pending = Attempt.objects.filter(
        student=user, status__in=(Attempt.Status.SUBMITTED, Attempt.Status.GRADED),
    ).exclude(intelligence_history__isnull=False).select_related("case")
    for attempt in pending:
        record_submission(attempt)


def record_event(student, kind, *, case=None, attempt=None, detail=""):
    if kind not in EVENT_KINDS:
        return None
    cutoff = timezone.now() - timedelta(seconds=8)
    if ReasoningEvent.objects.filter(
        student=student, kind=kind, case=case, attempt=attempt, created_at__gte=cutoff,
    ).exists():
        return None
    return ReasoningEvent.objects.create(
        student=student, case=case, attempt=attempt, kind=kind, detail=(detail or "")[:160],
    )


def profile_payload(user):
    sync_existing(user)
    profile = ensure_profile(user)
    labels = dict(COMPETENCIES)
    competencies = [
        {
            "code": item.code,
            "label": labels.get(item.code, item.code),
            "score": item.score,
            "evidence": item.evidence,
        }
        for item in profile.competencies.all()
    ]
    evidenced = [item for item in competencies if item["score"] is not None]
    weakest = sorted(evidenced, key=lambda item: item["score"])[:3]
    errors = {}
    for pattern in StudentErrorPattern.objects.filter(student=user).order_by("-created_at")[:40]:
        bucket = errors.setdefault(pattern.error_type, {
            "type": pattern.error_type,
            "label": ERROR_LABELS.get(pattern.error_type, pattern.error_type),
            "count": 0,
            "explanation": pattern.explanation,
        })
        bucket["count"] += 1
    history = [
        {
            "case": row.case.title,
            "slug": row.case.slug,
            "deterministic_score": row.deterministic_score,
            "trainer_score": row.trainer_score,
            "difficulty": row.difficulty,
        }
        for row in StudentCaseHistory.objects.filter(student=user).select_related("case")
    ]
    events = [
        {"kind": event.kind, "detail": event.detail, "created_at": event.created_at.isoformat()}
        for event in ReasoningEvent.objects.filter(student=user).order_by("-created_at")[:20]
    ]
    return {
        "competencies": competencies,
        "weakest": weakest,
        "errors": list(errors.values()),
        "history": history,
        "events": events,
    }
