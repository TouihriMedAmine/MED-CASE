from django.urls import path

from .views import (
    CohortView, ConceptMapView, DebriefView, EvaluateView, EventView, GenerateCaseView, GraphView, HealthView,
    HintListView, IndexCasesView,
    KnowledgeDetailView, KnowledgeListView, ProfileView, RecommendationView, ReplayView, RetrieveView, RubricView,
    TutorView, WhyView,
)

urlpatterns = [
    path("intelligence/health/", HealthView.as_view()),
    path("intelligence/profile/", ProfileView.as_view()),
    path("intelligence/recommendations/", RecommendationView.as_view()),
    path("intelligence/cohort/", CohortView.as_view()),
    path("intelligence/graph/", GraphView.as_view()),
    path("intelligence/concept-map/<int:attempt_id>/", ConceptMapView.as_view()),
    path("intelligence/cases/generate/", GenerateCaseView.as_view()),
    path("intelligence/cases/<slug:slug>/rubric/", RubricView.as_view()),
    path("intelligence/events/", EventView.as_view()),
    path("intelligence/evaluate/<int:attempt_id>/", EvaluateView.as_view()),
    path("intelligence/debrief/<int:attempt_id>/", DebriefView.as_view()),
    path("intelligence/why/<int:attempt_id>/", WhyView.as_view()),
    path("intelligence/replay/<int:attempt_id>/", ReplayView.as_view()),
    path("intelligence/hints/<int:attempt_id>/", HintListView.as_view()),
    path("intelligence/tutor/<int:attempt_id>/", TutorView.as_view()),
    path("intelligence/retrieve/", RetrieveView.as_view()),
    path("trainer/knowledge/", KnowledgeListView.as_view()),
    path("trainer/knowledge/index-cases/", IndexCasesView.as_view()),
    path("trainer/knowledge/<int:pk>/", KnowledgeDetailView.as_view()),
]
