from django.urls import path
from . import views

urlpatterns = [
    # Main dashboard
    path('', views.dashboard_home, name='dashboard_home'),
    
    # Analytics pages
    path('analytics/', views.system_analytics, name='system_analytics'),
    path('models/performance/', views.model_performance_dashboard, name='model_performance'),
    path('users/activity/', views.user_activity_dashboard, name='user_activity'),
    
    # API endpoints
    path('api/stats/', views.api_dashboard_stats, name='api_dashboard_stats'),
    path('api/activity/', views.api_real_time_activity, name='api_real_time_activity'),
]