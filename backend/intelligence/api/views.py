from django.conf import settings
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from cases.models import Attempt, ClinicalCase
from intelligence.exceptions import AIUnavailable
from intelligence.models import KnowledgeDocument
from intelligence.services.ingest import index_published_cases, text_from_bytes
from intelligence.services.ollama import OllamaProvider
from intelligence.services.rag import retrieve, store_document
from intelligence.services.evaluation import analysis_payload, evaluate_attempt, replay_payload
from intelligence.services.tutor import UNAVAILABLE as TUTOR_UNAVAILABLE
from intelligence.services.tutor import hint_rows, next_hint
from intelligence.services.case_draft import UNAVAILABLE as DRAFT_UNAVAILABLE
from intelligence.services.case_draft import generate_draft, suggest_rubric
from intelligence.services.concept_map import UNAVAILABLE as MAP_UNAVAILABLE
from intelligence.services.concept_map import concept_payload, review_concept_map
from intelligence.services.graph import graph_payload
from intelligence.services.cohort import cohort_payload
from intelligence.services.recommendations import recommend
from intelligence.services.student_profile import profile_payload, record_event
from intelligence.taxonomy import EVENT_KINDS

from .serializers import KnowledgeDocumentSerializer


def _top_k(value):
    try:
        return min(max(int(value or 4), 1), 5)
    except (TypeError, ValueError):
        return 4


def _staff(user):
    return user.role in ("trainer", "admin") or user.is_superuser


class HealthView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payload = {
            "ai_enabled": settings.AI_ENABLED,
            "mock_mode": settings.AI_MOCK_MODE,
            "provider": "ollama",
            "model": settings.OLLAMA_MODEL,
            "embed_model": settings.OLLAMA_EMBED_MODEL,
            "reachable": False,
            "model_ready": False,
            "embed_ready": False,
            "detail": "",
        }
        if not settings.AI_ENABLED:
            payload["detail"] = "L'analyse IA est désactivée. L'évaluation habituelle reste disponible."
            return Response(payload)
        if settings.AI_MOCK_MODE:
            payload["reachable"] = True
            payload["model_ready"] = True
            payload["embed_ready"] = True
            payload["provider"] = "mock"
            return Response(payload)
        try:
            tags = OllamaProvider().tags()
        except AIUnavailable as exc:
            payload["detail"] = str(exc)
            return Response(payload)
        names = [item.get("name", "") for item in tags.get("models", [])]
        payload["reachable"] = True
        payload["model_ready"] = any(name.startswith(settings.OLLAMA_MODEL) for name in names)
        payload["embed_ready"] = any(name.startswith(settings.OLLAMA_EMBED_MODEL) for name in names)
        if not payload["model_ready"] or not payload["embed_ready"]:
            payload["detail"] = "Ollama répond, mais le modèle de génération ou d'embedding n'est pas installé."
        return Response(payload)


class KnowledgeListView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        if not _staff(request.user):
            return Response({"detail": "Réservé aux formateurs."}, status=status.HTTP_403_FORBIDDEN)
        documents = KnowledgeDocument.objects.all()
        return Response(KnowledgeDocumentSerializer(documents, many=True).data)

    def post(self, request):
        if not _staff(request.user):
            return Response({"detail": "Réservé aux formateurs."}, status=status.HTTP_403_FORBIDDEN)
        upload = request.FILES.get("file")
        if upload is not None:
            try:
                body = text_from_bytes(upload.name, upload.read())
            except AIUnavailable as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
            source = upload.name
            title = request.data.get("title") or upload.name
        else:
            body = (request.data.get("text") or "").strip()
            title = (request.data.get("title") or "Document").strip()
            source = request.data.get("source") or title
        if not body:
            return Response({"detail": "Le document est vide."}, status=status.HTTP_400_BAD_REQUEST)
        source_type = request.data.get("source_type") or KnowledgeDocument.SourceType.TRAINER
        if source_type not in KnowledgeDocument.SourceType.values:
            source_type = KnowledgeDocument.SourceType.TRAINER
        document, embedded, error = store_document(
            title=title,
            source=source,
            source_type=source_type,
            body=body,
            specialty=request.data.get("specialty") or "",
            topic=request.data.get("topic") or "",
            document_type=request.data.get("document_type") or "note",
            user=request.user,
        )
        payload = KnowledgeDocumentSerializer(document).data
        payload["embedded"] = embedded
        payload["detail"] = "" if embedded else error
        return Response(payload, status=status.HTTP_201_CREATED)


class KnowledgeDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        if not _staff(request.user):
            return Response({"detail": "Réservé aux formateurs."}, status=status.HTTP_403_FORBIDDEN)
        document = KnowledgeDocument.objects.filter(pk=pk).first()
        if document is None:
            return Response({"detail": "Document introuvable."}, status=status.HTTP_404_NOT_FOUND)
        new_status = request.data.get("status")
        if new_status not in KnowledgeDocument.Status.values:
            return Response({"detail": "Statut invalide."}, status=status.HTTP_400_BAD_REQUEST)
        document.status = new_status
        document.save(update_fields=["status"])
        for chunk in document.chunks.all():
            metadata = dict(chunk.metadata or {})
            metadata["approved"] = new_status == KnowledgeDocument.Status.APPROVED
            chunk.metadata = metadata
            chunk.save(update_fields=["metadata"])
        return Response(KnowledgeDocumentSerializer(document).data)


class IndexCasesView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not _staff(request.user):
            return Response({"detail": "Réservé aux formateurs."}, status=status.HTTP_403_FORBIDDEN)
        indexed, warning = index_published_cases(request.user)
        return Response({
            "indexed": indexed,
            "embedded": not warning,
            "detail": warning,
        })


class RetrieveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        query = (request.data.get("query") or "").strip()
        if not query:
            return Response({"detail": "La question est vide."}, status=status.HTTP_400_BAD_REQUEST)
        case_id = request.data.get("case_id")
        result = retrieve(
            query,
            case_id=case_id or None,
            specialty=request.data.get("specialty") or "",
            top_k=_top_k(request.data.get("top_k")),
        )
        return Response(result)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if _staff(request.user):
            from django.contrib.auth import get_user_model
            student = get_user_model().objects.filter(
                pk=request.query_params.get("student"), role="student",
            ).first()
            if student is None:
                return Response({"detail": "Étudiant introuvable."}, status=status.HTTP_404_NOT_FOUND)
        else:
            student = request.user
        return Response(profile_payload(student))


class EventView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if _staff(request.user):
            return Response({"detail": "Réservé aux étudiants."}, status=status.HTTP_403_FORBIDDEN)
        kind = request.data.get("kind") or ""
        if kind not in EVENT_KINDS:
            return Response({"detail": "Événement inconnu."}, status=status.HTTP_400_BAD_REQUEST)
        slug = (request.data.get("slug") or "").strip()
        case = ClinicalCase.objects.filter(slug=slug).first() if slug else None
        if slug and case is None:
            return Response({"detail": "Cas introuvable."}, status=status.HTTP_404_NOT_FOUND)
        attempt = Attempt.objects.filter(student=request.user, case=case).first() if case else None
        record_event(request.user, kind, case=case, attempt=attempt, detail=request.data.get("detail") or "")
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


def _owned_attempt(request, attempt_id):
    attempt = Attempt.objects.select_related("student", "case").filter(pk=attempt_id).first()
    if attempt is None:
        return None, Response({"detail": "Copie introuvable."}, status=status.HTTP_404_NOT_FOUND)
    if not _staff(request.user) and attempt.student_id != request.user.id:
        return None, Response({"detail": "Réservé à l'auteur de la copie."}, status=status.HTTP_403_FORBIDDEN)
    return attempt, None


class EvaluateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, attempt_id):
        attempt, error = _owned_attempt(request, attempt_id)
        if error:
            return error
        if attempt.status not in ("submitted", "graded"):
            return Response({"detail": "L'analyse suit la soumission."}, status=status.HTTP_400_BAD_REQUEST)
        refresh = bool(request.query_params.get("refresh")) and _staff(request.user)
        try:
            analysis = evaluate_attempt(attempt, refresh=refresh)
        except Exception:
            from intelligence.models import AttemptAnalysis
            from intelligence.services.evaluation import UNAVAILABLE, _mark
            analysis = AttemptAnalysis.objects.filter(attempt=attempt).first()
            if analysis is not None:
                _mark(analysis, AttemptAnalysis.Status.UNAVAILABLE, UNAVAILABLE)
            payload = analysis_payload(attempt)
            payload["available"] = False
            payload["detail"] = UNAVAILABLE
            return Response(payload)
        return Response(analysis_payload(attempt))


class DebriefView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        attempt, error = _owned_attempt(request, attempt_id)
        if error:
            return error
        return Response(analysis_payload(attempt))


class WhyView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        attempt, error = _owned_attempt(request, attempt_id)
        if error:
            return error
        payload = analysis_payload(attempt)
        return Response({
            "available": payload["available"],
            "detail": payload["detail"],
            "why_wrong": payload["why_wrong"],
            "deterministic_score": payload["deterministic_score"],
            "ai_reasoning_score": payload["ai_reasoning_score"],
        })


class ReplayView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        attempt, error = _owned_attempt(request, attempt_id)
        if error:
            return error
        return Response(replay_payload(attempt))


class GraphView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(graph_payload(request.user))


class ConceptMapView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        attempt, error = _owned_attempt(request, attempt_id)
        if error:
            return error
        return Response(concept_payload(attempt))

    def post(self, request, attempt_id):
        attempt, error = _owned_attempt(request, attempt_id)
        if error:
            return error
        if attempt.status not in ("submitted", "graded"):
            return Response(
                {"detail": "La lecture de la carte commence après la soumission."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        scores = (attempt.auto_score, attempt.final_score, attempt.axis_scores)
        refresh = bool(request.query_params.get("refresh")) and _staff(request.user)
        try:
            review_concept_map(attempt, refresh=refresh)
        except Exception:
            from intelligence.models import ConceptMapReview
            ConceptMapReview.objects.update_or_create(
                attempt=attempt,
                defaults={"status": "unavailable", "detail": MAP_UNAVAILABLE, "score": None},
            )
        attempt.refresh_from_db()
        if (attempt.auto_score, attempt.final_score, attempt.axis_scores) != scores:
            attempt.auto_score, attempt.final_score, attempt.axis_scores = scores
            attempt.save(update_fields=["auto_score", "final_score", "axis_scores"])
        return Response(concept_payload(attempt))


class GenerateCaseView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not _staff(request.user):
            return Response({"detail": "Réservé aux formateurs."}, status=status.HTTP_403_FORBIDDEN)
        try:
            case = generate_draft(
                specialty=request.data.get("specialty"),
                level=request.data.get("level") or 2,
                brief=request.data.get("brief") or "",
                user=request.user,
            )
        except ValueError as exc:
            return Response({"available": False, "detail": str(exc), "case": None})
        except AIUnavailable:
            return Response({"available": False, "detail": DRAFT_UNAVAILABLE, "case": None})
        from cases.serializers import CaseDetailSerializer
        return Response(
            {
                "available": True,
                "detail": "Brouillon créé. Le modèle ne publie pas.",
                "case": CaseDetailSerializer(case).data,
            },
            status=status.HTTP_201_CREATED,
        )


class RubricView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, slug):
        if not _staff(request.user):
            return Response({"detail": "Réservé aux formateurs."}, status=status.HTTP_403_FORBIDDEN)
        case = ClinicalCase.objects.filter(slug=slug).first()
        if case is None:
            return Response({"detail": "Cas introuvable."}, status=status.HTTP_404_NOT_FOUND)
        before = (
            case.weight_keywords, case.weight_summary, case.weight_map, case.weight_diagnosis, case.status,
        )
        try:
            suggestion = suggest_rubric(case, request.user)
        except ValueError as exc:
            return Response({"available": False, "detail": str(exc), "applied": False})
        except AIUnavailable:
            return Response({"available": False, "detail": DRAFT_UNAVAILABLE, "applied": False})
        case.refresh_from_db()
        after = (
            case.weight_keywords, case.weight_summary, case.weight_map, case.weight_diagnosis, case.status,
        )
        if after != before:
            case.weight_keywords, case.weight_summary, case.weight_map, case.weight_diagnosis, case.status = before
            case.save(update_fields=[
                "weight_keywords", "weight_summary", "weight_map", "weight_diagnosis", "status",
            ])
        return Response({
            "available": True,
            "applied": False,
            "detail": suggestion["rationale"],
            "weight_keywords": suggestion["weight_keywords"],
            "weight_summary": suggestion["weight_summary"],
            "weight_map": suggestion["weight_map"],
            "weight_diagnosis": suggestion["weight_diagnosis"],
        })


class CohortView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _staff(request.user):
            return Response({"detail": "Réservé aux formateurs."}, status=status.HTTP_403_FORBIDDEN)
        return Response(cohort_payload())


class RecommendationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if _staff(request.user):
            from django.contrib.auth import get_user_model
            student = get_user_model().objects.filter(
                pk=request.query_params.get("student"), role="student",
            ).first()
            if student is None:
                return Response({"detail": "Étudiant introuvable."}, status=status.HTTP_404_NOT_FOUND)
        else:
            student = request.user
        return Response(recommend(student))


class HintListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        attempt, error = _owned_attempt(request, attempt_id)
        if error:
            return error
        hints = hint_rows(attempt)
        return Response({"hints": hints, "complete": len(hints) > 4})


class TutorView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, attempt_id):
        if _staff(request.user):
            return Response({"detail": "Le tuteur est réservé aux étudiants."}, status=status.HTTP_403_FORBIDDEN)
        attempt, error = _owned_attempt(request, attempt_id)
        if error:
            return error
        if attempt.status != "in_progress":
            return Response({"detail": "Les indices s'arrêtent à la soumission."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            result = next_hint(attempt)
        except Exception:
            result = TUTOR_UNAVAILABLE
        hints = hint_rows(attempt)
        if result is None:
            return Response({
                "available": True,
                "detail": "Dernier niveau d'indice déjà donné.",
                "hint": hints[-1] if hints else None,
                "hints": hints,
            })
        if isinstance(result, str):
            return Response({"available": False, "detail": result, "hint": None, "hints": hints})
        return Response({
            "available": True,
            "detail": "",
            "hint": hints[-1] if hints else None,
            "hints": hints,
        })
