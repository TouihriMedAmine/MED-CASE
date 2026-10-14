from django.conf import settings
from django.db import models


class ClinicalCase(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Brouillon'
        PUBLISHED = 'published', 'Publié'

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=160)
    specialty = models.CharField(max_length=80)
    level = models.PositiveSmallIntegerField(default=2)
    icon = models.CharField(max_length=40, default='file-text')
    icon_tone = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PUBLISHED)
    summary = models.TextField(blank=True)
    narrative = models.TextField(blank=True)
    patient_label = models.CharField(max_length=80, blank=True)
    context = models.CharField(max_length=80, blank=True, default='Urgences')
    location = models.CharField(max_length=120, blank=True)
    role_prompt = models.CharField(max_length=160, blank=True)
    expected_keywords = models.JSONField(default=list)
    suggestions = models.JSONField(default=list)
    vitals = models.JSONField(default=list)
    expected_diagnosis = models.CharField(max_length=160, blank=True)
    clinical_notes = models.TextField(blank=True)
    questions = models.JSONField(default=list)
    weight_keywords = models.PositiveSmallIntegerField(default=40)
    weight_summary = models.PositiveSmallIntegerField(default=30)
    weight_map = models.PositiveSmallIntegerField(default=20)
    weight_diagnosis = models.PositiveSmallIntegerField(default=10)
    preview_rates = models.JSONField(default=list)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='authored_cases',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title

    @property
    def weight_total(self):
        return self.weight_keywords + self.weight_summary + self.weight_map + self.weight_diagnosis


class Attempt(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = 'in_progress', 'En cours'
        SUBMITTED = 'submitted', 'Soumis'
        GRADED = 'graded', 'Corrigé'

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attempts',
    )
    case = models.ForeignKey(ClinicalCase, on_delete=models.CASCADE, related_name='attempts')
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.IN_PROGRESS)
    step = models.PositiveSmallIntegerField(default=1)
    keywords = models.JSONField(default=list)
    summary = models.TextField(blank=True)
    map_nodes = models.JSONField(default=list)
    diagnosis = models.CharField(max_length=200, blank=True)
    auto_score = models.FloatField(null=True, blank=True)
    final_score = models.FloatField(null=True, blank=True)
    trainer_comment = models.TextField(blank=True)
    axis_scores = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('student', 'case')
        ordering = ['-updated_at']

    @property
    def score(self):
        return self.final_score if self.final_score is not None else self.auto_score

    @property
    def progress(self):
        if self.status in (self.Status.SUBMITTED, self.Status.GRADED):
            return 100
        return {1: 25, 2: 50, 3: 75, 4: 90}.get(self.step, 10)


class Activity(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='activities')
    kind = models.CharField(max_length=24, default='info')
    title = models.CharField(max_length=200)
    meta = models.CharField(max_length=160, blank=True)
    body = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=160)
    body = models.TextField(blank=True)
    kind = models.CharField(max_length=24, default='info')
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class Message(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages',
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_messages',
    )
    subject = models.CharField(max_length=160)
    body = models.TextField()
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class Resource(models.Model):
    title = models.CharField(max_length=180)
    kind = models.CharField(max_length=40, default='Guide')
    specialty = models.CharField(max_length=80, blank=True)
    summary = models.TextField(blank=True)

    class Meta:
        ordering = ['title']


class Badge(models.Model):
    code = models.SlugField(unique=True)
    title = models.CharField(max_length=80)
    description = models.CharField(max_length=200)
    icon = models.CharField(max_length=40, default='award')

    def __str__(self):
        return self.title


class UserBadge(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='badges')
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'badge')
