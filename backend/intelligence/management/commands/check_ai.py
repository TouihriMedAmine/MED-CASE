from django.core.management.base import BaseCommand

from intelligence.exceptions import AIUnavailable
from intelligence.models import KnowledgeDocument
from intelligence.schemas import TutorResponse
from intelligence.services.embeddings import embed_text
from intelligence.services.provider import generate_structured
from intelligence.services.rag import retrieve, store_document


class Command(BaseCommand):
    help = "Vérifie Ollama, les embeddings et une recherche RAG, sans toucher au score des cas."

    def handle(self, *args, **options):
        self.stdout.write("Embedding…")
        try:
            vector = embed_text("dyspnée sifflante")
            self.stdout.write(self.style.SUCCESS(f"embedding dimensions={len(vector)}"))
        except AIUnavailable as exc:
            self.stdout.write(self.style.WARNING(str(exc)))
            return

        self.stdout.write("Génération structurée…")
        try:
            result = generate_structured(
                TutorResponse,
                [{
                    "role": "user",
                    "content": (
                        "Niveau d'aide 1. L'étudiant dit seulement « fièvre donc pneumonie ». "
                        "Pose une question socratique. Ne donne pas le diagnostic. "
                        "Réponds en JSON avec level, message, revealed_answer, topic, insufficient_context."
                    ),
                }],
                operation="tutor",
            )
            self.stdout.write(self.style.SUCCESS(f"tutor level={result.level} revealed={result.revealed_answer}"))
            self.stdout.write(result.message[:240])
        except AIUnavailable as exc:
            self.stdout.write(self.style.WARNING(str(exc)))

        self.stdout.write("RAG…")
        document, embedded, error = store_document(
            title="Note RAG de vérification",
            source="check-ai",
            source_type=KnowledgeDocument.SourceType.TRAINER,
            body="La corticothérapie systémique est discutée dans l'asthme aigu sévère lorsque le débit expiratoire est très abaissé.",
            specialty="Pneumologie",
            topic="asthme",
            status=KnowledgeDocument.Status.APPROVED,
        )
        if not embedded:
            document.delete()
            self.stdout.write(self.style.WARNING(error))
            return
        found = retrieve("corticothérapie asthme", specialty="Pneumologie", top_k=3)
        document.delete()
        if found["chunks"]:
            self.stdout.write(self.style.SUCCESS(f"retrieval hit: {found['chunks'][0]['title']}"))
        else:
            self.stdout.write(self.style.WARNING("retrieval returned no chunk"))
