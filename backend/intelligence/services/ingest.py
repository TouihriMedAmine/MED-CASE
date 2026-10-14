import io

from cases.models import ClinicalCase

from intelligence.exceptions import AIUnavailable
from intelligence.models import KnowledgeDocument

from .rag import store_document


def text_from_bytes(name, raw):
    lowered = (name or "").lower()
    if lowered.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise AIUnavailable("La lecture PDF n'est pas disponible.") from exc
        reader = PdfReader(io.BytesIO(raw))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    return raw.decode("utf-8", errors="replace")


def case_truth_text(case):
    vitals = []
    for item in case.vitals or []:
        if isinstance(item, dict):
            vitals.append(f"{item.get('label', '')}: {item.get('stable', '')}")
    questions = []
    for item in case.questions or []:
        if isinstance(item, dict):
            questions.append(f"{item.get('q', '')} {item.get('a', '')}")
    return "\n".join([
        f"Titre: {case.title}",
        f"Spécialité: {case.specialty}",
        f"Patient: {case.patient_label}",
        f"Contexte: {case.context}",
        f"Récit: {case.narrative}",
        f"Résumé: {case.summary}",
        f"Notes cliniques: {case.clinical_notes}",
        f"Diagnostic attendu: {case.expected_diagnosis}",
        f"Mots-clés attendus: {', '.join(case.expected_keywords or [])}",
        f"Constantes: {'; '.join(vitals)}",
        f"Questions: {' '.join(questions)}",
    ])


def index_published_cases(user=None):
    indexed = 0
    warning = ""
    for case in ClinicalCase.objects.filter(status=ClinicalCase.Status.PUBLISHED):
        KnowledgeDocument.objects.filter(
            case=case, source_type=KnowledgeDocument.SourceType.CASE_TRUTH,
        ).delete()
        _document, embedded, error = store_document(
            title=case.title,
            source=case.slug,
            source_type=KnowledgeDocument.SourceType.CASE_TRUTH,
            body=case_truth_text(case),
            specialty=case.specialty,
            topic=case.expected_diagnosis,
            document_type="case",
            case=case,
            user=user,
            status=KnowledgeDocument.Status.APPROVED,
        )
        indexed += 1
        if not embedded:
            warning = error
            break
    return indexed, warning
