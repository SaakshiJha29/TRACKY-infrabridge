from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

# REST API views
from accounts.views import CustomTokenObtainPairView, UserViewSet
from projects.views import ProjectViewSet, ProjectTeamViewSet
from schedules.views import ActivityViewSet, ActivityDependencyViewSet, MilestoneViewSet
from progress.views import ProgressUpdateViewSet, NotificationViewSet
from monitoring.views import DashboardOverviewView, BridgeActivitiesMonitoringView
from reports.views import ProjectReportsView, ExportReportCSVView, ExportReportPDFView

# Django Template Views (Tracky Warm Paper Frontend)
from monitoring.frontend_views import (
    signup_view,
    login_view,
    logout_view,
    dashboard_view,
    projects_list_view,
    project_create_view,
    project_edit_view,
    project_delete_view,
    project_assign_member_view,
    project_remove_member_view,
    schedules_view,
    activity_create_view,
    activity_edit_view,
    activity_delete_view,
    milestone_create_view,
    milestone_toggle_view,
    progress_view,
    progress_review_view,
    monitoring_view,
    reports_view,
    teams_view,
    profile_view,
)

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='users')
router.register(r'projects', ProjectViewSet, basename='projects')
router.register(r'project-teams', ProjectTeamViewSet, basename='project-teams')
router.register(r'activities', ActivityViewSet, basename='activities')
router.register(r'dependencies', ActivityDependencyViewSet, basename='dependencies')
router.register(r'milestones', MilestoneViewSet, basename='milestones')
router.register(r'progress-updates', ProgressUpdateViewSet, basename='progress-updates')
router.register(r'notifications', NotificationViewSet, basename='notifications')

urlpatterns = [
    path('admin/', admin.site.urls),

    # ----------------------------------------------------
    # DJANGO TEMPLATES FRONTEND (DYNAMIC TRACKY PLANNER)
    # ----------------------------------------------------
    path('signup/', signup_view, name='signup'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('', dashboard_view, name='dashboard'),
    
    # Project CRUD & Assignments
    path('projects/', projects_list_view, name='projects_list'),
    path('projects/create/', project_create_view, name='project_create'),
    path('projects/<int:project_id>/edit/', project_edit_view, name='project_edit'),
    path('projects/<int:project_id>/delete/', project_delete_view, name='project_delete'),
    path('projects/<int:project_id>/assign-member/', project_assign_member_view, name='project_assign_member'),
    path('projects/<int:project_id>/remove-member/<int:user_id>/', project_remove_member_view, name='project_remove_member'),

    # Schedule & Activities & Milestones
    path('schedules/', schedules_view, name='schedules'),
    path('schedules/activities/create/', activity_create_view, name='activity_create'),
    path('schedules/activities/<int:activity_id>/edit/', activity_edit_view, name='activity_edit'),
    path('schedules/activities/<int:activity_id>/delete/', activity_delete_view, name='activity_delete'),
    path('schedules/milestones/create/', milestone_create_view, name='milestone_create'),
    path('schedules/milestones/<int:milestone_id>/toggle/', milestone_toggle_view, name='milestone_toggle'),

    # Progress & Review Queue
    path('progress/', progress_view, name='progress'),
    path('progress/<int:update_id>/review/', progress_review_view, name='progress_review'),

    # Monitoring Bridge Matrix, Reports & Team
    path('monitoring/', monitoring_view, name='monitoring'),
    path('reports/', reports_view, name='reports'),
    path('teams/', teams_view, name='teams'),
    path('profile/', profile_view, name='profile'),

    # ----------------------------------------------------
    # REST API & EXPORTS
    # ----------------------------------------------------
    path('api/auth/login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/monitoring/dashboard/', DashboardOverviewView.as_view(), name='dashboard-overview'),
    path('api/monitoring/bridge-activities/', BridgeActivitiesMonitoringView.as_view(), name='bridge-activities'),
    path('api/reports/projects/', ProjectReportsView.as_view(), name='reports-projects'),
    path('api/reports/export/csv/', ExportReportCSVView.as_view(), name='export-report-csv'),
    path('api/reports/export/pdf/', ExportReportPDFView.as_view(), name='export-report-pdf'),
    path('api/', include(router.urls)),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
