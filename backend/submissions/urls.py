from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import SubmissionFileDownloadView, SubmissionViewSet

router = DefaultRouter()
router.register('', SubmissionViewSet, basename='submissions')

urlpatterns = [
    path('files/<int:file_id>/download/', SubmissionFileDownloadView.as_view(), name='submission-file-download'),
    path('', include(router.urls)),
]
