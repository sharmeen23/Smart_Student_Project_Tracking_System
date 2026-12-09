from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ProjectCycleViewSet

router = DefaultRouter()
router.register('', ProjectCycleViewSet, basename='project-cycles')

urlpatterns = [
    path('', include(router.urls)),
]
