from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from accounts.urls import accounts_urlpatterns, auth_urlpatterns

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    path('api/auth/', include(auth_urlpatterns)),
    path('api/accounts/', include(accounts_urlpatterns)),
    path('api/project-cycles/', include('project_cycles.urls')),
    path('api/registrations/', include('registrations.urls')),
    path('api/projects/', include('projects.urls')),
    path('api/teams/', include('teams.urls')),
    path('api/mentor-assignments/', include('mentor_assignments.urls')),
    path('api/milestones/', include('milestones.urls')),
    path('api/submissions/', include('submissions.urls')),
    path('api/evaluations/', include('evaluations.urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/reports/', include('reports.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
