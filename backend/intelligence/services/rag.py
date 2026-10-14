import math

from intelligence.exceptions import AIUnavailable
from intelligence.models import KnowledgeChunk, KnowledgeDocument

from .embeddings import embed_text

TIER = {
    KnowledgeDocument.SourceType.CASE_TRUTH: 0,
    KnowledgeDocument.SourceType.TRAINER: 1,
    KnowledgeDocument.SourceType.REFERENCE: 2,
}


def chunk_text(text, size=900, overlap=120):
    body = (text or "").strip()
    if not body:
        return []
    pieces = []
    start = 0
    while start < len(body):
        end = min(len(body), start + size)
        pieces.append(body[start:end])
        if end >= len(body):
            break
        start = max(end - overlap, start + 1)
    return pieces


def cosine(left, right):
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def store_document(*, title, source, source_type, body, specialty="", topic="", document_type="note", case=None, user=None, status=None):
    approved = status or (
        KnowledgeDocument.Status.APPROVED
        if source_type == KnowledgeDocument.SourceType.CASE_TRUTH
        else KnowledgeDocument.Status.PENDING
    )
    document = KnowledgeDocument.objects.create(
        title=title,
        source=source,
        source_type=source_type,
        specialty=specialty,
        topic=topic,
        document_type=document_type,
        status=approved,
        case=case,
        body=body,
        created_by=user,
    )
    embedded = True
    error = ""
    for position, piece in enumerate(chunk_text(body)):
        vector = []
        if embedded:
            try:
                vector = embed_text(piece)
            except AIUnavailable as exc:
                embedded = False
                error = str(exc)
        KnowledgeChunk.objects.create(
            document=document,
            position=position,
            text=piece,
            embedding=vector,
            metadata={
                "source": source,
                "source_type": source_type,
                "specialty": specialty,
                "topic": topic,
                "case_id": case.id if case else None,
                "document_type": document_type,
                "approved": approved == KnowledgeDocument.Status.APPROVED,
            },
        )
    return document, embedded, error


def retrieve(query, *, case_id=None, specialty="", top_k=4):
    try:
        query_vector = embed_text(query)
    except AIUnavailable as exc:
        return {"available": False, "detail": str(exc), "chunks": []}

    chunks = KnowledgeChunk.objects.select_related("document").filter(
        document__status=KnowledgeDocument.Status.APPROVED,
    )
    if case_id:
        chunks = chunks.filter(document__case_id=case_id)
    if specialty:
        chunks = chunks.filter(document__specialty__iexact=specialty)

    ranked = []
    for chunk in chunks:
        if not chunk.embedding:
            continue
        ranked.append((
            TIER.get(chunk.document.source_type, 9),
            -cosine(query_vector, chunk.embedding),
            chunk,
        ))
    ranked.sort(key=lambda item: (item[0], item[1]))
    selected = []
    for _tier, distance, chunk in ranked[:top_k]:
        selected.append({
            "id": chunk.id,
            "text": chunk.text,
            "source": chunk.document.source,
            "source_type": chunk.document.source_type,
            "title": chunk.document.title,
            "specialty": chunk.document.specialty,
            "topic": chunk.document.topic,
            "case_id": chunk.document.case_id,
            "score": round(-distance, 4),
        })
    return {"available": True, "detail": "", "chunks": selected}
