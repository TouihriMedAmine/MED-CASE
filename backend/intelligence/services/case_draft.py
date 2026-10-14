"""Brouillon de cas et proposition de barème.

Le modèle ne choisit pas le statut. Un cas créé ici reste `draft`.
Le barème proposé n'est pas écrit : le formateur l'enregistre lui-même.
"""
from django.utils.text import slugify

from cases.models import ClinicalCase
from cases.scoring import _fold
from intelligence.schemas.case_generation import CaseGenerationResult
from intelligence.schemas.rubric import RubricSuggestion
from intelligence.services.provider import generate_structured

UNAVAILABLE = "L'analyse IA est temporairement indisponible. Votre évaluation habituelle reste disponible."

AXIS_HINTS = {
    "keywords": ("mot", "keyword", "cle"),
    "summary": ("resume", "summary", "redaction"),
    "map": ("carte", "concept", "map"),
    "diagnosis": ("diagnostic", "diagnosis"),
}


def _clip(items, limit=6):
    cleaned = []
    for item in items or []:
        text = str(item).strip()
        if text:
            cleaned.append(text[:180])
        if len(cleaned) >= limit:
            break
    return cleaned


def _contains(haystack, needle):
    folded = _fold(haystack)
    secret = _fold(needle)
    return len(secret) >= 4 and secret in folded


def _visible_text(result):
    parts = [
        result.patient_profile, result.chief_complaint, result.history,
        " ".join(result.symptoms), " ".join(result.laboratory), " ".join(result.vitals),
    ]
    return " ".join(part.strip() for part in parts if part and part.strip())


def validate_case(result):
    """Refuse un brouillon qui se présente comme réel ou qui donne la réponse."""
    problems = []
    if not result.educational_only:
        problems.append("Le brouillon se présente comme un avis réel.")
    title = result.title.strip()
    diagnosis = result.expected_diagnosis.strip()
    if len(title) < 4:
        problems.append("Le titre est trop court.")
    if len(diagnosis) < 3:
        problems.append("Le diagnostic attendu est vide.")
    visible = _visible_text(result)
    if len(visible) < 40:
        problems.append("Le récit visible est trop court.")
    if diagnosis and (_contains(title, diagnosis) or _contains(visible, diagnosis)):
        problems.append("Le diagnostic attendu apparaît dans le titre ou le récit.")
    return problems


def _narrative(result):
    parts = []
    for block in (result.patient_profile, result.chief_complaint, result.history):
        text = block.strip()
        if text:
            parts.append(text)
    symptoms = _clip(result.symptoms)
    if symptoms:
        parts.append("Signes décrits : " + ", ".join(symptoms) + ".")
    labs = _clip(result.laboratory)
    if labs:
        parts.append("Examens : " + ", ".join(labs) + ".")
    return "\n\n".join(parts)[:4000]


def _vitals(items):
    rows = []
    for item in _clip(items):
        if ":" in item:
            label, value = item.split(":", 1)
        else:
            label, value = "Constante", item
        label = label.strip()[:80]
        value = value.strip()[:80]
        if label and value:
            rows.append({"label": label, "stable": value, "warn": value, "alert": value})
    return rows


def _keywords(result):
    words = []
    for item in _clip(result.symptoms, limit=8):
        if len(item) <= 40 and not _contains(item, result.expected_diagnosis):
            words.append(item)
    return words


def _notes(result):
    lines = [
        "Brouillon pédagogique. Ce n'est pas un dossier réel.",
        f"Diagnostic attendu : {result.expected_diagnosis.strip()}",
    ]
    if result.reasoning.strip():
        lines.append(result.reasoning.strip())
    if result.treatment.strip():
        lines.append("Piste de traitement, à valider : " + result.treatment.strip())
    objectives = _clip(result.learning_objectives)
    if objectives:
        lines.append("Objectifs : " + " ; ".join(objectives))
    differential = _clip(result.differential)
    if differential:
        lines.append("Différentiel proposé : " + " ; ".join(differential))
    mistakes = _clip(result.misconceptions)
    if mistakes:
        lines.append("Erreurs fréquentes : " + " ; ".join(mistakes))
    return "\n".join(lines)[:4000]


def _unique_slug(title):
    base = slugify(title)[:80] or "cas"
    slug = base
    number = 2
    while ClinicalCase.objects.filter(slug=slug).exists():
        slug = f"{base}-{number}"
        number += 1
    return slug


def _prompt(specialty, level, brief):
    return (
        "Tu rédiges un cas clinique fictif pour une simulation pédagogique. "
        "Ce n'est pas un patient réel et ce n'est pas un avis médical. "
        "educational_only doit être true. "
        "N'écris pas le diagnostic dans title, history, symptoms, chief_complaint, "
        "patient_profile, vitals ou laboratory. "
        "Le récit doit donner assez de faits pour travailler, sans nommer la réponse. "
        "Réponds en JSON avec les clés title, patient_profile, chief_complaint, history, "
        "symptoms, vitals, laboratory, differential, expected_diagnosis, reasoning, treatment, "
        "learning_objectives, competencies, hints, misconceptions, educational_only. "
        "Français. Les listes sont des listes de chaînes courtes.\n\n"
        f"Spécialité demandée : {specialty}. Niveau {level}.\n"
        f"Consigne du formateur : {brief or 'aucun thème imposé, reste dans la spécialité.'}"
    )


def generate_draft(*, specialty, level, brief, user):
    specialty = (specialty or "").strip()
    if not specialty:
        raise ValueError("La spécialité est requise.")
    try:
        level = int(level)
    except (TypeError, ValueError):
        level = 0
    if level not in (1, 2, 3):
        raise ValueError("Le niveau doit être 1, 2 ou 3.")
    brief = (brief or "").strip()[:400]
    messages = [{"role": "user", "content": _prompt(specialty, level, brief)}]
    result = None
    problems = []
    for attempt_no in range(2):
        result = generate_structured(
            CaseGenerationResult, messages, operation="case_generator", user=user,
        )
        problems = validate_case(result)
        if not problems:
            break
        if attempt_no == 0:
            messages = messages + [{
                "role": "user",
                "content": "Le brouillon est refusé : " + " ".join(problems) + " Corrige et renvoie le JSON.",
            }]
    if problems:
        raise ValueError(" ".join(problems))
    case = ClinicalCase.objects.create(
        slug=_unique_slug(result.title),
        title=result.title.strip()[:160],
        specialty=specialty[:80],
        level=level,
        icon="file-text",
        status=ClinicalCase.Status.DRAFT,
        summary=(result.chief_complaint or result.patient_profile).strip()[:400],
        narrative=_narrative(result),
        patient_label=result.patient_profile.strip()[:80],
        context="Simulation",
        role_prompt="Vous prenez ce patient en charge.",
        expected_keywords=_keywords(result),
        vitals=_vitals(result.vitals),
        expected_diagnosis=result.expected_diagnosis.strip()[:160],
        clinical_notes=_notes(result),
        author=user,
    )
    if case.status != ClinicalCase.Status.DRAFT:
        case.status = ClinicalCase.Status.DRAFT
        case.save(update_fields=["status"])
    return case


def map_rubric(suggestion):
    if len(suggestion.axes) != 4:
        raise ValueError("Le barème doit proposer exactement quatre axes.")
    found = {}
    for axis in suggestion.axes:
        folded = _fold(axis.name)
        match = None
        for key, hints in AXIS_HINTS.items():
            if any(_fold(hint) in folded for hint in hints):
                match = key
                break
        if match is None or match in found:
            raise ValueError("Un axe du barème ne correspond pas aux quatre critères existants.")
        found[match] = int(axis.weight)
    if set(found) != set(AXIS_HINTS):
        raise ValueError("Le barème ne couvre pas les quatre critères.")
    if sum(found.values()) != 100:
        raise ValueError("La somme des poids doit être 100.")
    return {
        "weight_keywords": found["keywords"],
        "weight_summary": found["summary"],
        "weight_map": found["map"],
        "weight_diagnosis": found["diagnosis"],
        "rationale": (suggestion.rationale or "").strip()[:400],
    }


def suggest_rubric(case, user):
    prompt = (
        "Propose un barème pédagogique pour ce cas fictif. "
        "Exactement quatre axes, avec ces noms : Mots-clés, Résumé, Carte, Diagnostic. "
        "Les poids sont des entiers dont la somme est 100. "
        "JSON : axes (liste de {name, weight}) et rationale (une phrase en français). "
        "Tu ne publies pas le cas et tu ne changes pas son statut.\n\n"
        f"Titre : {case.title}. Spécialité : {case.specialty}. Niveau : {case.level}. "
        f"Résumé : {(case.summary or '')[:300]}"
    )
    suggestion = generate_structured(
        RubricSuggestion,
        [{"role": "user", "content": prompt}],
        operation="rubric",
        user=user,
    )
    return map_rubric(suggestion)
