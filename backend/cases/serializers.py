from rest_framework import serializers

from accounts.serializers import UserSerializer

from .models import Activity, Attempt, Badge, ClinicalCase, Message, Notification, Resource


class CaseListSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    attempt = serializers.SerializerMethodField()

    class Meta:
        model = ClinicalCase
        fields = (
            'id', 'slug', 'title', 'specialty', 'level', 'icon', 'icon_tone',
            'status', 'summary', 'patient_label', 'author_name', 'created_at', 'attempt',
        )

    def get_author_name(self, obj):
        return obj.author.display_name() if obj.author else ''

    def get_attempt(self, obj):
        attempt = getattr(obj, '_attempt', None)
        if attempt is None:
            return None
        return {
            'status': attempt.status,
            'step': attempt.step,
            'progress': attempt.progress,
            'score': attempt.score,
            'auto_score': attempt.auto_score,
            'final_score': attempt.final_score,
        }


class CaseDetailSerializer(CaseListSerializer):
    class Meta(CaseListSerializer.Meta):
        fields = CaseListSerializer.Meta.fields + (
            'narrative', 'context', 'location', 'role_prompt',
            'expected_keywords', 'suggestions', 'vitals', 'expected_diagnosis',
            'clinical_notes', 'questions',
            'weight_keywords', 'weight_summary', 'weight_map', 'weight_diagnosis',
            'preview_rates',
        )


class AttemptSerializer(serializers.ModelSerializer):
    case = CaseListSerializer(read_only=True)
    student = UserSerializer(read_only=True)
    score = serializers.FloatField(read_only=True)
    progress = serializers.IntegerField(read_only=True)

    class Meta:
        model = Attempt
        fields = (
            'id', 'status', 'step', 'keywords', 'summary', 'map_nodes', 'diagnosis',
            'auto_score', 'final_score', 'score', 'trainer_comment', 'axis_scores',
            'progress', 'updated_at', 'submitted_at', 'case', 'student',
        )


class ActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Activity
        fields = ('id', 'kind', 'title', 'meta', 'body', 'created_at')


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ('id', 'title', 'body', 'kind', 'read', 'created_at')


class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()
    recipient_name = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = (
            'id', 'subject', 'body', 'read', 'created_at',
            'sender', 'sender_name', 'recipient', 'recipient_name',
        )

    def get_sender_name(self, obj):
        return obj.sender.display_name()

    def get_recipient_name(self, obj):
        return obj.recipient.display_name()


class ResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resource
        fields = ('id', 'title', 'kind', 'specialty', 'summary')


class BadgeSerializer(serializers.ModelSerializer):
    earned = serializers.SerializerMethodField()

    class Meta:
        model = Badge
        fields = ('id', 'code', 'title', 'description', 'icon', 'earned')

    def get_earned(self, obj):
        earned_ids = self.context.get('earned_ids') or set()
        return obj.id in earned_ids
