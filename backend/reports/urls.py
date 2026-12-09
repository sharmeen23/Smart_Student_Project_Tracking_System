from django.urls import path

from .views import (
    CoordinatorDashboardView,
    CycleWiseReportView,
    EvaluationReportView,
    MentorDashboardView,
    MentorWiseReportView,
    StudentDashboardView,
    StudentWiseReportView,
    TeamWiseReportView,
)

urlpatterns = [
    path('coordinator-dashboard/', CoordinatorDashboardView.as_view(), name='coordinator-dashboard'),
    path('mentor-dashboard/', MentorDashboardView.as_view(), name='mentor-dashboard'),
    path('student-dashboard/', StudentDashboardView.as_view(), name='student-dashboard'),
    path('team-wise/', TeamWiseReportView.as_view(), name='report-team-wise'),
    path('student-wise/', StudentWiseReportView.as_view(), name='report-student-wise'),
    path('mentor-wise/', MentorWiseReportView.as_view(), name='report-mentor-wise'),
    path('cycle-wise/', CycleWiseReportView.as_view(), name='report-cycle-wise'),
    path('evaluations/', EvaluationReportView.as_view(), name='report-evaluations'),
]
