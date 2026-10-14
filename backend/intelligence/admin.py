from django.contrib import admin

from .models import (
    AIInteraction, AttemptAnalysis, ConceptMapReview, KnowledgeChunk, KnowledgeDocument, ReasoningEvent,
    TutorHint,
    StudentCaseHistory, StudentCompetency, StudentErrorPattern, StudentProfile,
)

admin.site.register(KnowledgeDocument)
admin.site.register(KnowledgeChunk)
admin.site.register(AIInteraction)
admin.site.register(StudentProfile)
admin.site.register(StudentCompetency)
admin.site.register(StudentErrorPattern)
admin.site.register(StudentCaseHistory)
admin.site.register(ReasoningEvent)
admin.site.register(AttemptAnalysis)
admin.site.register(ConceptMapReview)
admin.site.register(TutorHint)
