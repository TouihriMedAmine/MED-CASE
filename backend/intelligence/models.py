from django.conf import settings
from django.db import models


class KnowledgeDocument(models.Model):
    class SourceType(models.TextChoices):
        CASE_TRUTH = "case_truth", "Vérité du cas"
        TRAINER = "trainer_approved", "Savoir formateur"
        REFERENCE = "medical_reference", "Référence"

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        APPROVED = "approved", "Approuvé"
        REJECTED = "rejected", "Rejeté"

    title = models.CharField(max_length=180)
    source = models.CharField(max_length=240)
    source_type = models.CharField(max_length=32, choices=SourceType.choices)
    specialty = models.CharField(max_length=80, blank=True)
    topic = models.CharField(max_length=80, blank=True)
    document_type = models.CharField(max_length=40, default="note")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    case = models.ForeignKey(
        "cases.ClinicalCase", null=True, blank=True,
        on_delete=models.CASCADE, related_name="knowledge_documents",
    )
    body = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="knowledge_documents",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class KnowledgeChunk(models.Model):
    document = models.ForeignKey(KnowledgeDocument, on_delete=models.CASCADE, related_name="chunks")
    position = models.PositiveIntegerField(default=0)
    text = models.TextField()
    embedding = models.JSONField(default=list)
    metadata = models.JSONField(default=dict)

    class Meta:
        ordering = ["document_id", "position"]


class AIInteraction(models.Model):
    provider = models.CharField(max_length=32, default="ollama")
    model = models.CharField(max_length=80, blank=True)
    operation = models.CharField(max_length=64)
    prompt_version = models.CharField(max_length=40, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="ai_interactions",
    )
    attempt = models.ForeignKey(
        "cases.Attempt", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="ai_interactions",
    )
    latency_ms = models.PositiveIntegerField(default=0)
    success = models.BooleanField(default=False)
    validation_status = models.CharField(max_length=16, default="skipped")
    error = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="clinical_profile",
    )
    updated_at = models.DateTimeField(auto_now=True)


class StudentCompetency(models.Model):
    profile = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="competencies")
    code = models.CharField(max_length=40)
    score = models.FloatField(null=True, blank=True)
    evidence = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("profile", "code")


class StudentErrorPattern(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="error_patterns",
    )
    attempt = models.ForeignKey(
        "cases.Attempt", null=True, blank=True, on_delete=models.CASCADE, related_name="error_patterns",
    )
    case = models.ForeignKey(
        "cases.ClinicalCase", null=True, blank=True, on_delete=models.CASCADE, related_name="error_patterns",
    )
    error_type = models.CharField(max_length=40)
    origin = models.CharField(max_length=16, default="rubric")
    severity = models.CharField(max_length=16, default="medium")
    explanation = models.CharField(max_length=240, blank=True)
    confidence = models.FloatField(default=0.7)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class StudentCaseHistory(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="case_history",
    )
    attempt = models.OneToOneField(
        "cases.Attempt", on_delete=models.CASCADE, related_name="intelligence_history",
    )
    case = models.ForeignKey("cases.ClinicalCase", on_delete=models.CASCADE, related_name="intelligence_history")
    deterministic_score = models.FloatField(null=True, blank=True)
    trainer_score = models.FloatField(null=True, blank=True)
    difficulty = models.PositiveSmallIntegerField(default=2)
    observed_level = models.PositiveSmallIntegerField(null=True, blank=True)
    keyword_rate = models.FloatField(default=0)
    summary_rate = models.FloatField(default=0)
    map_rate = models.FloatField(default=0)
    diagnosis_rate = models.FloatField(default=0)
    hint_count = models.PositiveSmallIntegerField(default=0)
    ai_reasoning_score = models.FloatField(null=True, blank=True)
    ai_evidence_score = models.FloatField(null=True, blank=True)
    ai_diagnosis_score = models.FloatField(null=True, blank=True)
    ai_treatment_score = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class AttemptAnalysis(models.Model):
    class Status(models.TextChoices):
        READY = "ready", "Prête"
        UNAVAILABLE = "unavailable", "Indisponible"
        RUNNING = "running", "En cours"

    attempt = models.OneToOneField(
        "cases.Attempt", on_delete=models.CASCADE, related_name="analysis",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.RUNNING)
    diagnosis_score = models.FloatField(null=True, blank=True)
    reasoning_score = models.FloatField(null=True, blank=True)
    evidence_score = models.FloatField(null=True, blank=True)
    treatment_score = models.FloatField(null=True, blank=True)
    overall_reasoning_score = models.FloatField(null=True, blank=True)
    strengths = models.JSONField(default=list)
    weaknesses = models.JSONField(default=list)
    recommendations = models.JSONField(default=list)
    errors = models.JSONField(default=list)
    debrief = models.JSONField(default=dict)
    detail = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class TutorHint(models.Model):
    attempt = models.ForeignKey(
        "cases.Attempt", on_delete=models.CASCADE, related_name="tutor_hints",
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tutor_hints",
    )
    case = models.ForeignKey(
        "cases.ClinicalCase", on_delete=models.CASCADE, related_name="tutor_hints",
    )
    level = models.PositiveSmallIntegerField(default=0)
    message = models.TextField()
    topic = models.CharField(max_length=80, blank=True)
    revealed_answer = models.BooleanField(default=False)
    insufficient_context = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class ConceptMapReview(models.Model):
    class Status(models.TextChoices):
        READY = "ready", "Prête"
        UNAVAILABLE = "unavailable", "Indisponible"

    attempt = models.OneToOneField(
        "cases.Attempt", on_delete=models.CASCADE, related_name="concept_map",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.READY)
    score = models.FloatField(null=True, blank=True)
    missing_concepts = models.JSONField(default=list)
    incorrect_relationships = models.JSONField(default=list)
    strengths = models.JSONField(default=list)
    feedback = models.JSONField(default=list)
    detail = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class ReasoningEvent(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reasoning_events",
    )
    attempt = models.ForeignKey(
        "cases.Attempt", null=True, blank=True, on_delete=models.CASCADE, related_name="reasoning_events",
    )
    case = models.ForeignKey(
        "cases.ClinicalCase", null=True, blank=True, on_delete=models.CASCADE, related_name="reasoning_events",
    )
    kind = models.CharField(max_length=32)
    detail = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
