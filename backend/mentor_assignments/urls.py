from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import MentorAssignmentViewSet

router = DefaultRouter()
router.register('', MentorAssignmentViewSet, basename='mentor-assignments')

urlpatterns = [
    path('', include(router.urls)),
]
