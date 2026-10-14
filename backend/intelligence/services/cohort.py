"""Lecture de promotion pour le formateur.

Les phrases décrivent une copie ou une compétence. Elles ne classent personne comme « à risque ».
"""
from collections import Counter

from django.contrib.auth import get_user_model

from cases.models import Attempt, ClinicalCase
from intelligence.models import StudentCompetency, StudentErrorPattern
from intelligence.services.recommendations import difficulty_reading, observed_level
from intelligence.taxonomy import COMPETENCIES, ERROR_LABELS

AXIS_EMPTY = {
    "keywords": "les mots-clés restent vides",
    "summary": "le résumé reste vide",
    "map": "la carte conceptuelle reste vide",
    "diagnosis": "le diagnostic reste vide",
}


def _marked_score(attempt):
    if attempt.final_score is not None:
        return attempt.final_score
    return attempt.auto_score


def _reasons(student, attempts):
    found = []
    marked = [item for item in attempts if item.status in ("submitted", "graded") and _marked_score(item) is not None]
    for attempt in marked:
        score = _marked_score(attempt)
        if score < 60:
            found.append(f"La note de « {attempt.case.title} » est de {score:g} %, sous 60 %.")
        observed = observed_level(attempt.case.level, score)
        if observed is not None and observed > attempt.case.level:
            found.append(
                f"« {attempt.case.title} » a été plus difficile que son niveau annoncé ({attempt.case.level})."
            )
        weights = {
            "keywords": attempt.case.weight_keywords,
            "summary": attempt.case.weight_summary,
            "map": attempt.case.weight_map,
            "diagnosis": attempt.case.weight_diagnosis,
        }
        for key, phrase in AXIS_EMPTY.items():
            if weights[key] and not (attempt.axis_scores or {}).get(key):
                found.append(f"Sur « {attempt.case.title} », {phrase}.")
                break
    labels = dict(COMPETENCIES)
    for item in StudentCompetency.objects.filter(profile__user=student, evidence__gt=0, score__lt=60):
        found.append(f"La compétence « {labels.get(item.code, item.code)} » est à {item.score:g}, sous 60.")
    counts = Counter(
        StudentErrorPattern.objects.filter(student=student).values_list("error_type", flat=True)
    )
    for error_type, count in counts.items():
        if count >= 2:
            found.append(f"L'erreur « {ERROR_LABELS.get(error_type, error_type)} » revient {count} fois.")
    unique = []
    for reason in found:
        if reason not in unique:
            unique.append(reason)
    return unique[:2]


def _cases():
    rows = []
    published = ClinicalCase.objects.filter(status=ClinicalCase.Status.PUBLISHED).order_by("title")
    attempts = Attempt.objects.filter(
        status__in=("submitted", "graded"), case__in=published,
    ).select_related("case")
    by_case = {}
    for attempt in attempts:
        if _marked_score(attempt) is None:
            continue
        by_case.setdefault(attempt.case_id, []).append(attempt)
    error_counts = {}
    for pattern in StudentErrorPattern.objects.filter(case__in=published).values_list("case_id", "error_type"):
        error_counts.setdefault(pattern[0], Counter())[pattern[1]] += 1
    for case in published:
        group = by_case.get(case.id, [])
        if not group:
            rows.append({
                "slug": case.slug,
                "title": case.title,
                "specialty": case.specialty,
                "trainer_level": case.level,
                "observed_level": None,
                "average": None,
                "count": 0,
                "reading": "Pas encore de copie soumise.",
                "frequent_error": "",
            })
            continue
        scores = [_marked_score(item) for item in group]
        average = round(sum(scores) / len(scores), 1)
        observed = observed_level(case.level, average)
        frequent = ""
        if error_counts.get(case.id):
            error_type, _count = error_counts[case.id].most_common(1)[0]
            frequent = ERROR_LABELS.get(error_type, error_type)
        rows.append({
            "slug": case.slug,
            "title": case.title,
            "specialty": case.specialty,
            "trainer_level": case.level,
            "observed_level": observed,
            "average": average,
            "count": len(scores),
            "reading": difficulty_reading(case.level, observed),
            "frequent_error": frequent,
        })
    return rows


def cohort_payload():
    User = get_user_model()
    students = User.objects.filter(role="student").order_by("last_name", "first_name")
    support = []
    not_started = []
    for student in students:
        attempts = list(Attempt.objects.filter(student=student).select_related("case"))
        marked = [item for item in attempts if item.status in ("submitted", "graded")]
        if not marked:
            not_started.append({
                "id": student.id,
                "name": student.display_name(),
                "year_label": student.year_label,
            })
            continue
        reasons = _reasons(student, attempts)
        latest = max(marked, key=lambda item: item.submitted_at or item.updated_at)
        entry = {
            "id": student.id,
            "name": student.display_name(),
            "year_label": student.year_label,
            "reasons": reasons,
            "latest_case": latest.case.title,
            "latest_slug": latest.case.slug,
            "latest_score": _marked_score(latest),
        }
        if reasons:
            support.append(entry)
    support.sort(key=lambda item: (-len(item["reasons"]), item["name"]))
    return {
        "support": support,
        "not_started": not_started,
        "cases": _cases(),
    }
