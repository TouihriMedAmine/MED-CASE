"""Graphe léger lu sur les cas déjà publiés. Aucun modèle, aucun brouillon."""
from cases.models import Attempt, ClinicalCase
from cases.scoring import _fold, node_label


def _staff(user):
    return user.role in ("trainer", "admin") or user.is_superuser


def _signs(case):
    signs = []
    seen = set()
    for raw in case.expected_keywords or []:
        label = str(raw).strip()
        key = _fold(label)
        if label and key and key not in seen:
            seen.add(key)
            signs.append(label)
    return signs


def graph_payload(user):
    published = ClinicalCase.objects.filter(status=ClinicalCase.Status.PUBLISHED).order_by("specialty", "title")
    if _staff(user):
        return _trainer_graph(published)
    return _student_graph(user)


def _trainer_graph(published):
    groups = {}
    sign_cases = {}
    for case in published:
        groups.setdefault(case.specialty, []).append({
            "slug": case.slug,
            "title": case.title,
            "level": case.level,
            "diagnosis": case.expected_diagnosis,
            "signs": _signs(case),
        })
        for label in _signs(case):
            sign_cases.setdefault(_fold(label), {"label": label, "cases": []})
            sign_cases[_fold(label)]["cases"].append(case.title)
    shared = [
        {"label": item["label"], "cases": item["cases"]}
        for item in sign_cases.values()
        if len(item["cases"]) > 1
    ]
    shared.sort(key=lambda item: (-len(item["cases"]), item["label"]))
    return {
        "audience": "trainer",
        "published": published.count(),
        "groups": [
            {"specialty": name, "cases": cases}
            for name, cases in groups.items()
        ],
        "shared_signs": shared,
    }


def _student_graph(user):
    attempts = (
        Attempt.objects.filter(student=user)
        .select_related("case")
        .order_by("case__title")
    )
    cases = []
    for attempt in attempts:
        if attempt.case.status != ClinicalCase.Status.PUBLISHED:
            continue
        nodes = []
        seen = set()
        for raw in attempt.map_nodes or []:
            label = node_label(raw)
            key = _fold(label)
            if label and key and key not in seen:
                seen.add(key)
                nodes.append(label)
        cases.append({
            "slug": attempt.case.slug,
            "title": attempt.case.title,
            "specialty": attempt.case.specialty,
            "nodes": nodes,
        })
    return {"audience": "student", "cases": cases}
