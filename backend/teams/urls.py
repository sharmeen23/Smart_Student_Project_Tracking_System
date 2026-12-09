from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import TeamViewSet

router = DefaultRouter()
router.register('', TeamViewSet, basename='teams')

urlpatterns = [
    path('', include(router.urls)),
]
