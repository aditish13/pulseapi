from django.urls import path
from analytics.views import (
    dashboard,
    SummaryView, RequestsOverTimeView, TopEndpointsView,
    StatusDistributionView, MethodDistributionView,
    RecentLogsView, IngestView, HealthView, DemoEndpointView,
)

urlpatterns = [
    path('', dashboard, name='dashboard'),
    path('api/summary/', SummaryView.as_view()),
    path('api/requests-over-time/', RequestsOverTimeView.as_view()),
    path('api/top-endpoints/', TopEndpointsView.as_view()),
    path('api/status-distribution/', StatusDistributionView.as_view()),
    path('api/method-distribution/', MethodDistributionView.as_view()),
    path('api/recent-logs/', RecentLogsView.as_view()),
    path('api/ingest/', IngestView.as_view()),
    path('api/health/', HealthView.as_view()),
    path('api/demo/<str:name>/', DemoEndpointView.as_view()),
]
