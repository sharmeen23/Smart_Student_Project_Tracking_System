from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import EvaluationCriteriaViewSet, EvaluationViewSet

router = DefaultRouter()
router.register('criteria', EvaluationCriteriaViewSet, basename='evaluation-criteria')
router.register('', EvaluationViewSet, basename='evaluations')

urlpatterns = [
    path('', include(router.urls)),
]
