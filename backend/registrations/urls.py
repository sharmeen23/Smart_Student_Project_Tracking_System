from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ProjectRegistrationViewSet, WithdrawalRequestViewSet

router = DefaultRouter()
router.register('withdrawal-requests', WithdrawalRequestViewSet, basename='withdrawal-requests')
router.register('', ProjectRegistrationViewSet, basename='registrations')

urlpatterns = [
    path('', include(router.urls)),
]
