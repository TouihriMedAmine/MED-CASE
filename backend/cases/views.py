import logging

from django.contrib.auth import get_user_model
from django.db.models import Avg, Q
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import UserSerializer

from .models import (
    Activity, Attempt, Badge, ClinicalCase, Message, Notification, Resource, UserBadge,
)
from .scoring import score_attempt
from .serializers import (
    ActivitySerializer, AttemptSerializer, BadgeSerializer, CaseDetailSerializer,
    CaseListSerializer, MessageSerializer, NotificationSerializer, ResourceSerializer,
)

User = get_user_model()
logger = logging.getLogger(__name__)


def _remember(fn, *args, **kwargs):
    """Le profil étudiant ne doit jamais empêcher la correction habituelle."""
    try:
        fn(*args, **kwargs)
    except Exception:
        logger.exception("student profile update failed")


def _staff(user):
    return user.role in (User.Role.TRAINER, User.Role.ADMIN) or user.is_superuser


def _draft_hidden(user, case):
    return case is not None and case.status == ClinicalCase.Status.DRAFT and not _staff(user)


def _attach_attempts(cases, user):
    attempts = {
        a.case_id: a
        for a in Attempt.objects.filter(student=user, case__in=cases)
    }
    for case in cases:
        case._attempt = attempts.get(case.id)
    return cases


class DashboardView(APIView):
    def get(self, request):
        user = request.user
        if _staff(user):
            students = User.objects.filter(role=User.Role.STUDENT, is_active=True)
            graded = Attempt.objects.filter(status__in=['submitted', 'graded'])
            avg = graded.aggregate(v=Avg('final_score'))['v'] or graded.aggregate(v=Avg('auto_score'))['v'] or 0
            return Response({
                'role': user.role,
                'students': students.count(),
                'published': ClinicalCase.objects.filter(status='published').count(),
                'drafts': ClinicalCase.objects.filter(status='draft').count(),
                'average': round(avg or 0, 1),
                'pending_reviews': Attempt.objects.filter(status='submitted').count(),
            })
        attempts = Attempt.objects.filter(student=user).select_related('case')
        done = attempts.filter(status__in=['submitted', 'graded'])
        ongoing = attempts.filter(status='in_progress')
        scores = [a.score for a in done if a.score is not None]
        return Response({
            'role': user.role,
            'done': done.count(),
            'total': ClinicalCase.objects.filter(status='published').count(),
            'ongoing': ongoing.count(),
            'average': round(sum(scores) / len(scores), 1) if scores else 0,
            'badges': UserBadge.objects.filter(user=user).count(),
            'badge_total': Badge.objects.count(),
            'unread_notifications': Notification.objects.filter(user=user, read=False).count(),
            'unread_messages': Message.objects.filter(recipient=user, read=False).count(),
            'continue': AttemptSerializer(ongoing[:3], many=True).data,
            'activity': ActivitySerializer(Activity.objects.filter(user=user)[:8], many=True).data,
        })


class CaseListView(APIView):
    def get(self, request):
        qs = ClinicalCase.objects.select_related('author')
        if not _staff(request.user):
            qs = qs.filter(status='published')
        status_filter = request.query_params.get('status')
        if status_filter in ('draft', 'published'):
            qs = qs.filter(status=status_filter)
        q = (request.query_params.get('q') or '').strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(specialty__icontains=q))
        cases = list(qs)
        _attach_attempts(cases, request.user)
        etat = request.query_params.get('etat')
        if etat == 'encours':
            cases = [c for c in cases if c._attempt and c._attempt.status == 'in_progress']
        elif etat == 'traites':
            cases = [c for c in cases if c._attempt and c._attempt.status in ('submitted', 'graded')]
        elif etat == 'non-traites':
            cases = [c for c in cases if c._attempt is None]
        return Response(CaseListSerializer(cases, many=True).data)

    def post(self, request):
        if not _staff(request.user):
            return Response({'detail': 'Réservé aux formateurs.'}, status=status.HTTP_403_FORBIDDEN)
        title = (request.data.get('title') or '').strip()
        if not title:
            return Response({'detail': 'Le titre est requis.'}, status=status.HTTP_400_BAD_REQUEST)
        base = slugify(title) or 'cas'
        slug = base
        n = 2
        while ClinicalCase.objects.filter(slug=slug).exists():
            slug = f'{base}-{n}'
            n += 1
        case = ClinicalCase.objects.create(
            slug=slug,
            title=title,
            specialty=(request.data.get('specialty') or 'Médecine').strip(),
            level=int(request.data.get('level') or 2),
            icon=request.data.get('icon') or 'file-text',
            status=request.data.get('status') or 'draft',
            summary=(request.data.get('summary') or '').strip(),
            narrative=(request.data.get('narrative') or '').strip(),
            patient_label=(request.data.get('patient_label') or '').strip(),
            expected_diagnosis=(request.data.get('expected_diagnosis') or '').strip(),
            expected_keywords=request.data.get('expected_keywords') or [],
            author=request.user,
        )
        return Response(CaseDetailSerializer(case).data, status=status.HTTP_201_CREATED)


class CaseDetailView(APIView):
    def get(self, request, slug):
        case = ClinicalCase.objects.select_related('author').filter(slug=slug).first()
        if case is None or _draft_hidden(request.user, case):
            return Response({'detail': 'Cas introuvable.'}, status=status.HTTP_404_NOT_FOUND)
        _attach_attempts([case], request.user)
        return Response(CaseDetailSerializer(case).data)

    def patch(self, request, slug):
        if not _staff(request.user):
            return Response({'detail': 'Réservé aux formateurs.'}, status=status.HTTP_403_FORBIDDEN)
        case = ClinicalCase.objects.filter(slug=slug).first()
        if case is None:
            return Response({'detail': 'Cas introuvable.'}, status=status.HTTP_404_NOT_FOUND)
        fields = (
            'title', 'specialty', 'level', 'icon', 'status', 'summary', 'narrative',
            'patient_label', 'context', 'location', 'role_prompt', 'expected_diagnosis',
            'clinical_notes', 'expected_keywords', 'suggestions', 'vitals', 'questions',
            'weight_keywords', 'weight_summary', 'weight_map', 'weight_diagnosis', 'preview_rates',
        )
        for field in fields:
            if field in request.data:
                setattr(case, field, request.data.get(field))
        if 'weight_keywords' in request.data:
            total = case.weight_total
            if total != 100:
                return Response(
                    {'detail': f'La somme doit être exactement 100 % (actuellement {total} %).'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        case.save()
        _attach_attempts([case], request.user)
        return Response(CaseDetailSerializer(case).data)


class AttemptView(APIView):
    def _case(self, slug):
        return ClinicalCase.objects.filter(slug=slug).first()

    def _student_attempt(self, request, case, create=False):
        if _staff(request.user):
            student_id = request.query_params.get('student')
            return Attempt.objects.filter(case=case, student_id=student_id).select_related('student', 'case').first()
        if create:
            attempt, _ = Attempt.objects.get_or_create(student=request.user, case=case)
            return attempt
        return Attempt.objects.filter(student=request.user, case=case).select_related('student', 'case').first()

    def get(self, request, slug):
        case = self._case(slug)
        if case is None or _draft_hidden(request.user, case):
            return Response({'detail': 'Cas introuvable.'}, status=status.HTTP_404_NOT_FOUND)
        attempt = self._student_attempt(request, case, create=not _staff(request.user))
        if attempt is None:
            return Response({'detail': 'Aucune copie.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(AttemptSerializer(attempt).data)

    def patch(self, request, slug):
        case = self._case(slug)
        if case is None or _draft_hidden(request.user, case):
            return Response({'detail': 'Cas introuvable.'}, status=status.HTTP_404_NOT_FOUND)
        if _staff(request.user):
            return Response({'detail': 'L’atelier est réservé aux étudiants.'}, status=status.HTTP_403_FORBIDDEN)
        attempt, _ = Attempt.objects.get_or_create(student=request.user, case=case)
        if attempt.status == Attempt.Status.GRADED and not _staff(request.user):
            return Response({'detail': 'Cette copie est déjà corrigée.'}, status=status.HTTP_400_BAD_REQUEST)
        previous_diagnosis = (attempt.diagnosis or "").strip()
        for field in ('keywords', 'summary', 'map_nodes', 'diagnosis', 'step'):
            if field in request.data:
                setattr(attempt, field, request.data.get(field))
        if attempt.status == Attempt.Status.IN_PROGRESS:
            attempt.status = Attempt.Status.IN_PROGRESS
        attempt.save()
        current_diagnosis = (attempt.diagnosis or "").strip()
        if current_diagnosis and current_diagnosis != previous_diagnosis:
            from intelligence.services.student_profile import record_event
            kind = "DIAGNOSIS_CHANGED" if previous_diagnosis else "DIAGNOSIS_SELECTED"
            _remember(record_event, request.user, kind, case=case, attempt=attempt)
        return Response(AttemptSerializer(attempt).data)

    def post(self, request, slug):
        if _staff(request.user):
            return Response({'detail': 'L’atelier est réservé aux étudiants.'}, status=status.HTTP_403_FORBIDDEN)
        case = ClinicalCase.objects.filter(slug=slug).first()
        if case is None or _draft_hidden(request.user, case):
            return Response({'detail': 'Cas introuvable.'}, status=status.HTTP_404_NOT_FOUND)
        attempt, _ = Attempt.objects.get_or_create(student=request.user, case=case)
        for field in ('keywords', 'summary', 'map_nodes', 'diagnosis'):
            if field in request.data:
                setattr(attempt, field, request.data.get(field))
        result = score_attempt(case, attempt)
        attempt.auto_score = result['auto_score']
        attempt.axis_scores = result['axis_scores']
        attempt.status = Attempt.Status.SUBMITTED
        attempt.step = 4
        attempt.submitted_at = timezone.now()
        attempt.save()
        Activity.objects.create(
            user=request.user,
            kind='success',
            title=f'Cas « {case.title} » soumis',
            meta='À l’instant',
            body=f'Score automatique : {attempt.auto_score} %.',
        )
        from intelligence.services.student_profile import record_event, record_submission
        _remember(record_submission, attempt)
        _remember(record_event, request.user, "ANSWER_SUBMITTED", case=case, attempt=attempt)
        payload = AttemptSerializer(attempt).data
        payload['review'] = {
            'keyword_hits': result['keyword_hits'],
            'keyword_missed': result['keyword_missed'],
            'keyword_extra': result['keyword_extra'],
            'word_count': result['word_count'],
        }
        return Response(payload)


class ReviewListView(APIView):
    def get(self, request):
        if not _staff(request.user):
            return Response({'detail': 'Réservé aux formateurs.'}, status=status.HTTP_403_FORBIDDEN)
        qs = Attempt.objects.select_related('student', 'case', 'case__author').exclude(status='in_progress')
        state = request.query_params.get('status')
        if state:
            qs = qs.filter(status=state)
        return Response(AttemptSerializer(qs[:50], many=True).data)


class ReviewDetailView(APIView):
    def patch(self, request, pk):
        if not _staff(request.user):
            return Response({'detail': 'Réservé aux formateurs.'}, status=status.HTTP_403_FORBIDDEN)
        attempt = Attempt.objects.select_related('student', 'case').filter(pk=pk).first()
        if attempt is None:
            return Response({'detail': 'Copie introuvable.'}, status=status.HTTP_404_NOT_FOUND)
        if 'final_score' in request.data:
            attempt.final_score = request.data.get('final_score')
        if 'trainer_comment' in request.data:
            attempt.trainer_comment = request.data.get('trainer_comment') or ''
        if request.data.get('publish'):
            attempt.status = Attempt.Status.GRADED
            Notification.objects.create(
                user=attempt.student,
                kind='success',
                title=f'Note finale — {attempt.case.title}',
                body=attempt.trainer_comment or f'Score : {attempt.score} %.',
            )
        attempt.save()
        if "final_score" in request.data or request.data.get("publish"):
            from intelligence.services.student_profile import record_trainer_grade
            _remember(record_trainer_grade, attempt)
        return Response(AttemptSerializer(attempt).data)


class UserListView(APIView):
    def get(self, request):
        if not _staff(request.user):
            trainers = User.objects.filter(role=User.Role.TRAINER).order_by('last_name')
            return Response(UserSerializer(trainers, many=True).data)
        users = User.objects.order_by('last_name', 'first_name')
        role = request.query_params.get('role')
        if role:
            users = users.filter(role=role)
        data = []
        for user in users:
            attempts = Attempt.objects.filter(student=user)
            done = [a.score for a in attempts if a.score is not None and a.status != 'in_progress']
            published = ClinicalCase.objects.filter(status='published').count() or 1
            data.append({
                **UserSerializer(user).data,
                'progress': round(attempts.exclude(status='in_progress').count() / published * 100),
                'average': round(sum(done) / len(done), 1) if done else None,
                'active': user.is_active,
            })
        return Response(data)

    def post(self, request):
        if not _staff(request.user):
            return Response({'detail': 'Réservé aux formateurs.'}, status=status.HTTP_403_FORBIDDEN)
        email = (request.data.get('email') or '').strip().lower()
        first = (request.data.get('first_name') or '').strip()
        last = (request.data.get('last_name') or '').strip()
        if not email or not first or not last:
            return Response({'detail': 'Nom, prénom et email sont requis.'}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(email__iexact=email).exists():
            return Response({'detail': 'Cet email est déjà utilisé.'}, status=status.HTTP_400_BAD_REQUEST)
        role = request.data.get('role') or User.Role.STUDENT
        if role not in User.Role.values:
            role = User.Role.STUDENT
        user = User.objects.create_user(
            username=email,
            email=email,
            password=request.data.get('password') or 'medcase',
            first_name=first,
            last_name=last,
            role=role,
            year_label=(request.data.get('year_label') or '1ère année').strip(),
        )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class ActivityListView(APIView):
    def get(self, request):
        return Response(ActivitySerializer(Activity.objects.filter(user=request.user)[:30], many=True).data)


class NotificationListView(APIView):
    def get(self, request):
        return Response(NotificationSerializer(Notification.objects.filter(user=request.user), many=True).data)

    def post(self, request):
        Notification.objects.filter(user=request.user, read=False).update(read=True)
        return Response({'ok': True})


class MessageListView(APIView):
    def get(self, request):
        qs = Message.objects.filter(Q(recipient=request.user) | Q(sender=request.user)).select_related('sender', 'recipient')
        return Response(MessageSerializer(qs, many=True).data)

    def post(self, request):
        recipient_id = request.data.get('recipient')
        recipient = User.objects.filter(pk=recipient_id).first()
        body = (request.data.get('body') or '').strip()
        subject = (request.data.get('subject') or 'Message').strip()
        if recipient is None or not body:
            return Response({'detail': 'Destinataire et message requis.'}, status=status.HTTP_400_BAD_REQUEST)
        message = Message.objects.create(
            sender=request.user, recipient=recipient, subject=subject, body=body,
        )
        return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)


class ResourceListView(APIView):
    def get(self, request):
        return Response(ResourceSerializer(Resource.objects.all(), many=True).data)


class BadgeListView(APIView):
    def get(self, request):
        earned = set(UserBadge.objects.filter(user=request.user).values_list('badge_id', flat=True))
        return Response(BadgeSerializer(Badge.objects.all(), many=True, context={'earned_ids': earned}).data)


class StatsView(APIView):
    def get(self, request):
        attempts = Attempt.objects.filter(student=request.user).select_related('case')
        by_specialty = {}
        for attempt in attempts:
            if attempt.score is None:
                continue
            bucket = by_specialty.setdefault(attempt.case.specialty, [])
            bucket.append(attempt.score)
        series = [
            {'specialty': name, 'average': round(sum(values) / len(values), 1), 'count': len(values)}
            for name, values in by_specialty.items()
        ]
        return Response({
            'series': series,
            'attempts': AttemptSerializer(attempts[:12], many=True).data,
        })
