from django.urls import path
from . import api_views

urlpatterns = [
    # Scan API endpoints
    path('scans/', api_views.ScanListAPI.as_view(), name='api_scan_list'),
    path('scans/<int:pk>/', api_views.ScanDetailAPI.as_view(), name='api_scan_detail'),
    
    # Detection API endpoints
    path('detections/', api_views.DetectionListAPI.as_view(), name='api_detection_list'),
    path('detections/<int:pk>/', api_views.DetectionDetailAPI.as_view(), name='api_detection_detail'),
    
    # Model API endpoints
    path('models/', api_views.ModelListAPI.as_view(), name='api_model_list'),
    path('models/<int:pk>/', api_views.ModelDetailAPI.as_view(), name='api_model_detail'),
    path('models/<int:pk>/download/', api_views.ModelDownloadAPI.as_view(), name='api_model_download'),
    
    # Annotation API endpoints
    path('annotations/', api_views.AnnotationListAPI.as_view(), name='api_annotation_list'),
    path('annotations/<int:pk>/', api_views.AnnotationDetailAPI.as_view(), name='api_annotation_detail'),
    
    # Statistics API
    path('statistics/', api_views.StatisticsAPI.as_view(), name='api_statistics'),
    
    # Real-time detection
    path('detect/', api_views.RealTimeDetectionAPI.as_view(), name='api_realtime_detect'),
]<int:pk>/', api_views.ScanDetailAPI.as_view(), name='api_scan_detail'),
    path('scans/upload/', api_views.ScanUploadAPI.as_view(), name='api_scan_upload'),
    
    # Detection API endpoints
    path('detect/', api_views.DetectionAPI.as_view(), name='api_detect'),
    path('detections/', api_views.DetectionListAPI.as_view(), name='api_detection_list'),
    
    # Model API endpoints
    path('models/', api_views.ModelListAPI.as_view(), name='api_model_list'),
    path('models/<int:pk>/', api_views.ModelDetailAPI.as_view(), name='api_model_detail'),
    path('models/upload/', api_views.ModelUploadAPI.as_view(), name='api_model_upload'),
    
    # Annotation API endpoints
    path('annotations/', api_views.AnnotationListAPI.as_view(), name='api_annotation_list'),
    path('annotations/<int:pk>/', api_views.AnnotationDetailAPI.as_view(), name='api_annotation_detail'),
    
    # Statistics API endpoints
    path('statistics/', api_views.StatisticsAPI.as_view(), name='api_statistics'),
]
</create_file>