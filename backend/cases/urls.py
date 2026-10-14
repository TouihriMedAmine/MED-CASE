from django.urls import path

from .views import (
    ActivityListView, AttemptView, BadgeListView, CaseDetailView, CaseListView,
    DashboardView, MessageListView, NotificationListView, ResourceListView,
    ReviewDetailView, ReviewListView, StatsView, UserListView,
)

urlpatterns = [
    path('dashboard/', DashboardView.as_view()),
    path('cases/', CaseListView.as_view()),
    path('cases/<slug:slug>/', CaseDetailView.as_view()),
    path('cases/<slug:slug>/attempt/', AttemptView.as_view()),
    path('reviews/', ReviewListView.as_view()),
    path('reviews/<int:pk>/', ReviewDetailView.as_view()),
    path('users/', UserListView.as_view()),
    path('activity/', ActivityListView.as_view()),
    path('notifications/', NotificationListView.as_view()),
    path('messages/', MessageListView.as_view()),
    path('resources/', ResourceListView.as_view()),
    path('badges/', BadgeListView.as_view()),
    path('stats/', StatsView.as_view()),
]
