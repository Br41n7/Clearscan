from django.urls import path
from . import views

urlpatterns = [
    # Training dashboard
    path('', views.trainer_dashboard, name='trainer_dashboard'),
    
    # Dataset management
    path('datasets/', views.DatasetListView.as_view(), name='dataset_list'),
    path('datasets/<int:pk>/', views.DatasetDetailView.as_view(), name='dataset_detail'),
    path('datasets/create/', views.DatasetCreateView.as_view(), name='dataset_create'),
    path('datasets/<int:dataset_id>/upload/', views.upload_dataset_files, name='dataset_upload'),
    path('datasets/create-dummy/', views.create_dummy_dataset, name='create_dummy_dataset'),
    
    # Training jobs
    path('jobs/', views.TrainingJobListView.as_view(), name='job_list'),
    path('jobs/<int:pk>/', views.TrainingJobDetailView.as_view(), name='job_detail'),
    path('jobs/create/', views.TrainingJobCreateView.as_view(), name='job_create'),
    path('jobs/<int:job_id>/start/', views.start_training_job, name='start_job'),
    path('jobs/<int:job_id>/stop/', views.stop_training_job, name='stop_job'),
    path('jobs/<int:job_id>/logs/', views.training_logs, name='job_logs'),
    path('jobs/<int:checkpoint_id>/download/', views.download_model_checkpoint, name='download_checkpoint'),
    
    # Training templates
    path('templates/', views.TrainingTemplateListView.as_view(), name='template_list'),
    path('templates/create/', views.TrainingTemplateCreateView.as_view(), name='template_create'),
    
    # Model evaluation
    path('evaluate/', views.model_evaluation, name='model_evaluation'),
    path('evaluation-results/', views.evaluation_results, name='evaluation_results'),
    
    # API endpoints
    path('api/jobs/<int:job_id>/progress/', views.api_job_progress, name='api_job_progress'),
    path('api/jobs/<int:job_id>/logs/', views.api_job_logs, name='api_job_logs'),
]