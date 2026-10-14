"""Prochaine étape calculée à partir des copies et du profil.

Aucun appel au modèle. Chaque phrase cite le chiffre qui la justifie.
"""
from cases.models import Attempt, ClinicalCase
from intelligence.models import StudentCaseHistory, StudentErrorPattern
from intelligence.schemas.recommendations import Recommendation
from intelligence.taxonomy import COMPETENCIES, ERROR_LABELS

REVISION = {
    "history_taking": "Relisez le récit et notez trois informations encore absentes de votre recueil.",
    "clinical_observation": "Séparez ce que vous voyez de ce que vous interprétez.",
    "vital_interpretation": "Relevez une constante anormale et dites ce qu'elle change.",
    "laboratory_interpretation": "Choisissez un examen du cas et écrivez ce qu'il confirme ou écarte.",
    "differential_diagnosis": "Écrivez deux diagnostics possibles et le signe qui les distingue.",
    "diagnostic_reasoning": "Reliez le motif d'arrivée, une constante et votre hypothèse en trois lignes.",
    "treatment_selection": "Nommez le traitement immédiat, puis le signe qui le justifie.",
    "treatment_justification": "Écrivez le signe qui justifie le traitement choisi.",
    "clinical_communication": "Réécrivez le résumé en quatre phrases : motif, signes, hypothèse, suite.",
    "clinical_decision_making": "Dites quelle décision vous prenez maintenant, et ce qui la ferait changer.",
}


def observed_level(trainer_level, score):
    """85 % ou plus : le cas était plus facile que son niveau. Sous 60 % : plus difficile."""
    if score is None:
        return None
    level = int(trainer_level or 2)
    if score >= 85:
        return max(1, level - 1)
    if score < 60:
        return min(3, level + 1)
    return level


def difficulty_reading(trainer_level, observed):
    if observed is None:
        return ""
    if observed < trainer_level:
        return "plus facile que le niveau annoncé"
    if observed > trainer_level:
        return "plus difficile que le niveau annoncé"
    return "conforme au niveau annoncé"


def _score(row):
    if row.trainer_score is not None:
        return row.trainer_score
    return row.deterministic_score


def _comparisons(user):
    rows = []
    for row in StudentCaseHistory.objects.filter(student=user).select_related("case"):
        score = _score(row)
        level = observed_level(row.difficulty, score)
        if row.observed_level != level:
            row.observed_level = level
            row.save(update_fields=["observed_level"])
        rows.append({
            "case": row.case.title,
            "slug": row.case.slug,
            "trainer_level": row.difficulty,
            "observed_level": level,
            "score": score,
            "reading": difficulty_reading(row.difficulty, level),
        })
    return rows


def _target_level(latest, score):
    if latest is None or score is None:
        return 1
    if score >= 85:
        return min(3, latest.difficulty + 1)
    if score < 60:
        return max(1, latest.difficulty - 1)
    return latest.difficulty


def _pick_case(user, target):
    done_ids = set(
        Attempt.objects.filter(
            student=user, status__in=(Attempt.Status.SUBMITTED, Attempt.Status.GRADED),
        ).values_list("case_id", flat=True)
    )
    published = list(
        ClinicalCase.objects.filter(status=ClinicalCase.Status.PUBLISHED).exclude(id__in=done_ids).order_by("level", "title")
    )
    if not published:
        return None, ""
    open_ids = set(
        Attempt.objects.filter(student=user, status=Attempt.Status.IN_PROGRESS).values_list("case_id", flat=True)
    )
    at_target = [case for case in published if case.level == target]
    started = [case for case in at_target if case.id in open_ids]
    if started:
        return started[0], "in_progress"
    if at_target:
        return at_target[0], "new"
    nearest = min(published, key=lambda case: (abs(case.level - target), case.level, case.title))
    state = "in_progress" if nearest.id in open_ids else "new"
    return nearest, state


def recommend(user):
    from intelligence.services.student_profile import profile_payload

    profile = profile_payload(user)
    comparisons = _comparisons(user)
    labels = dict(COMPETENCIES)
    evidenced = [item for item in profile["competencies"] if item["score"] is not None]
    focus = min(evidenced, key=lambda item: (item["score"], item["code"])) if evidenced else None
    latest = StudentCaseHistory.objects.filter(student=user).select_related("case").order_by("-created_at").first()
    latest_score = _score(latest) if latest else None
    target = _target_level(latest, latest_score)
    case, state = _pick_case(user, target)

    if latest is None or latest_score is None:
        why_level = "Aucune note n'est encore disponible, donc le palier proposé est le niveau 1."
    else:
        why_level = (
            f"« {latest.case.title} » est noté {latest_score:g} % "
            f"pour un niveau annoncé de {latest.difficulty} "
            f"({difficulty_reading(latest.difficulty, observed_level(latest.difficulty, latest_score))}). "
            f"Le palier suivant retenu est le niveau {target}."
        )
    if focus:
        why_focus = f" La compétence la plus basse est {focus['label'].lower()} ({focus['score']:g})."
    else:
        why_focus = " Le profil de compétences n'a pas encore de mesure."

    if case is None:
        explanation = why_level + " Tous les cas publiés sont déjà soumis." + why_focus
        payload = Recommendation(
            explanation=explanation,
            focus=focus["label"] if focus else "",
            competency=focus["code"] if focus else "",
            score=focus["score"] if focus else 0,
        ).model_dump()
    else:
        state_text = "déjà ouvert" if state == "in_progress" else "pas encore commencé"
        explanation = (
            f"{why_level} « {case.title} » est de niveau {case.level}, {state_text}, "
            f"en {case.specialty.lower()}."
            + why_focus
        )
        payload = Recommendation(
            case_slug=case.slug,
            title=case.title,
            difficulty=f"Niveau {case.level}",
            focus=focus["label"] if focus else "",
            explanation=explanation,
            competency=focus["code"] if focus else "",
            score=focus["score"] if focus else 0,
        ).model_dump()
        payload.update({
            "level": case.level,
            "specialty": case.specialty,
            "status": state,
            "icon": case.icon,
        })

    code = focus["code"] if focus else "diagnostic_reasoning"
    task = REVISION.get(code, REVISION["diagnostic_reasoning"])
    pattern = StudentErrorPattern.objects.filter(student=user).order_by("-created_at").first()
    if pattern:
        task = f"{task} Dernière erreur relevée : {ERROR_LABELS.get(pattern.error_type, pattern.error_type).lower()}."
    revision_why = (
        f"Cette révision vise {labels.get(code, code).lower()}"
        + (f", mesurée à {focus['score']:g}." if focus else ".")
    )
    return {
        "source": "deterministic",
        "next_case": payload,
        "revision": {
            "competency": code if focus else "",
            "label": labels.get(code, "") if focus else "",
            "task": task,
            "explanation": revision_why,
        },
        "difficulty": comparisons,
    }
