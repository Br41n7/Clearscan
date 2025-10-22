from django.urls import path
from . import views

urlpatterns = [
    # Scanner views
    path('', views.scanner_dashboard, name='scanner_dashboard'),
    path('upload/', views.upload_scan, name='upload_scan'),
    path('scans/', views.ScanListView.as_view(), name='scan_list'),
    path('scan/<int:pk>/', views.ScanDetailView.as_view(), name='scan_detail'),
    path('statistics/', views.statistics_view, name='statistics'),
    
    # API endpoints
    path('api/detect/', views.api_detect, name='api_detect'),
    
    # Annotation tool
    path('annotate/', views.annotation_tool, name='annotation_tool'),
    path('annotate/<int:scan_id>/', views.annotation_tool, name='annotate_scan'),
    path('annotation/<int:pk>/', views.AnnotationDetailView.as_view(), name='annotation_detail'),
    
    # Reports
    path('scan/<int:scan_id>/report/', views.generate_scan_report, name='scan_report'),
]