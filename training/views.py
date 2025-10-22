from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponse
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.db.models import Count, Avg, Q
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.core.paginator import Paginator
from django.conf import settings
import json
import os
import time

from .models import Dataset, TrainingJob, ModelCheckpoint, EvaluationResult, TrainingTemplate
from .forms import (
    DatasetForm, TrainingJobForm, TrainingTemplateForm,
    DatasetUploadForm, TrainingScheduleForm
)
from .tasks import run_training_job, run_model_evaluation
from .utils import prepare_training_data, create_training_script
import logging

logger = logging.getLogger('clearscan')


@login_required
def trainer_dashboard(request):
    """Main trainer dashboard"""
    # Get recent training jobs
    recent_jobs = TrainingJob.objects.filter(
        trainer=request.user
    ).order_by('-created_at')[:10]
    
    # Get statistics
    total_jobs = TrainingJob.objects.filter(trainer=request.user).count()
    completed_jobs = TrainingJob.objects.filter(
        trainer=request.user, 
        status='completed'
    ).count()
    running_jobs = TrainingJob.objects.filter(
        trainer=request.user, 
        status='running'
    ).count()
    
    # Get datasets
    datasets = Dataset.objects.filter(created_by=request.user).order_by('-created_at')[:5]
    
    # Get recent evaluations
    recent_evaluations = EvaluationResult.objects.filter(
        evaluator=request.user
    ).order_by('-created_at')[:5]
    
    context = {
        'recent_jobs': recent_jobs,
        'total_jobs': total_jobs,
        'completed_jobs': completed_jobs,
        'running_jobs': running_jobs,
        'datasets': datasets,
        'recent_evaluations': recent_evaluations,
    }
    
    return render(request, 'training/dashboard.html', context)


class DatasetListView(LoginRequiredMixin, ListView):
    """List view of datasets"""
    model = Dataset
    template_name = 'training/dataset_list.html'
    context_object_name = 'datasets'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Dataset.objects.filter(created_by=self.request.user)
        
        # Filter by status
        is_ready = self.request.GET.get('is_ready')
        if is_ready:
            queryset = queryset.filter(is_ready=is_ready == 'true')
        
        return queryset.order_by('-created_at')


class DatasetDetailView(LoginRequiredMixin, DetailView):
    """Detailed view of a dataset"""
    model = Dataset
    template_name = 'training/dataset_detail.html'
    context_object_name = 'dataset'
    
    def get_queryset(self):
        return Dataset.objects.filter(created_by=self.request.user)


class DatasetCreateView(LoginRequiredMixin, CreateView):
    """Create new dataset"""
    model = Dataset
    form_class = DatasetForm
    template_name = 'training/dataset_form.html'
    success_url = reverse_lazy('dataset_list')
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        
        # Create dataset directory
        dataset_dir = os.path.join(settings.MEDIA_ROOT, 'datasets', f"dataset_{form.instance.id}")
        os.makedirs(dataset_dir, exist_ok=True)
        
        # Create subdirectories
        for subdir in ['images/train', 'images/val', 'images/test', 'labels/train', 'labels/val', 'labels/test']:
            os.makedirs(os.path.join(dataset_dir, subdir), exist_ok=True)
        
        form.instance.data_dir = dataset_dir
        form.instance.save()
        
        messages.success(self.request, 'Dataset created successfully!')
        return response


@login_required
@require_POST
def upload_dataset_files(request, dataset_id):
    """Upload files to dataset"""
    dataset = get_object_or_404(Dataset, id=dataset_id, created_by=request.user)
    
    if request.FILES.get('images_file'):
        images_file = request.FILES['images_file']
        # Process uploaded images file (ZIP or individual files)
        from .utils import process_uploaded_images
        try:
            uploaded_count = process_uploaded_images(dataset, images_file)
            messages.success(request, f'Successfully uploaded {uploaded_count} images')
        except Exception as e:
            messages.error(request, f'Error uploading images: {str(e)}')
    
    if request.FILES.get('labels_file'):
        labels_file = request.FILES['labels_file']
        # Process uploaded labels file (ZIP or individual files)
        from .utils import process_uploaded_labels
        try:
            uploaded_count = process_uploaded_labels(dataset, labels_file)
            messages.success(request, f'Successfully uploaded {uploaded_count} label files')
        except Exception as e:
            messages.error(request, f'Error uploading labels: {str(e)}')
    
    # Update dataset statistics
    dataset.update_statistics()
    
    return redirect('dataset_detail', pk=dataset.id)


class TrainingJobListView(LoginRequiredMixin, ListView):
    """List view of training jobs"""
    model = TrainingJob
    template_name = 'training/job_list.html'
    context_object_name = 'jobs'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = TrainingJob.objects.filter(trainer=self.request.user)
        
        # Filter by status
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset.order_by('-created_at')


class TrainingJobDetailView(LoginRequiredMixin, DetailView):
    """Detailed view of a training job"""
    model = TrainingJob
    template_name = 'training/job_detail.html'
    context_object_name = 'job'
    
    def get_queryset(self):
        return TrainingJob.objects.filter(trainer=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        job = self.get_object()
        
        # Get checkpoints
        checkpoints = job.checkpoints.order_by('-epoch')
        context['checkpoints'] = checkpoints
        
        # Get recent log entries
        recent_logs = []
        if job.log_file and os.path.exists(job.log_file.path):
            with open(job.log_file.path, 'r') as f:
                lines = f.readlines()[-50:]  # Last 50 lines
                recent_logs = [line.strip() for line in lines]
        
        context['recent_logs'] = recent_logs
        return context


class TrainingJobCreateView(LoginRequiredMixin, CreateView):
    """Create new training job"""
    model = TrainingJob
    form_class = TrainingJobForm
    template_name = 'training/job_form.html'
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        form.instance.trainer = self.request.user
        response = super().form_valid(form)
        
        messages.success(self.request, 'Training job created successfully!')
        return response


@login_required
@require_POST
def start_training_job(request, job_id):
    """Start a training job"""
    job = get_object_or_404(TrainingJob, id=job_id, trainer=request.user)
    
    if job.status == 'pending':
        try:
            job.start_training()
            messages.success(request, 'Training job started successfully!')
        except Exception as e:
            messages.error(request, f'Error starting training job: {str(e)}')
    else:
        messages.warning(request, 'This job cannot be started (current status: {})'.format(job.get_status_display()))
    
    return redirect('job_detail', pk=job.id)


@login_required
@require_POST
def stop_training_job(request, job_id):
    """Stop a training job"""
    job = get_object_or_404(TrainingJob, id=job_id, trainer=request.user)
    
    if job.status == 'running':
        try:
            job.status = 'cancelled'
            job.completed_at = models.timezone.now()
            job.append_log("Training job stopped by user")
            job.save()
            messages.success(request, 'Training job stopped successfully!')
        except Exception as e:
            messages.error(request, f'Error stopping training job: {str(e)}')
    else:
        messages.warning(request, 'This job is not currently running')
    
    return redirect('job_detail', pk=job.id)


class TrainingTemplateListView(LoginRequiredMixin, ListView):
    """List view of training templates"""
    model = TrainingTemplate
    template_name = 'training/template_list.html'
    context_object_name = 'templates'
    paginate_by = 20
    
    def get_queryset(self):
        return TrainingTemplate.objects.filter(created_by=self.request.user).order_by('-created_at')


class TrainingTemplateCreateView(LoginRequiredMixin, CreateView):
    """Create new training template"""
    model = TrainingTemplate
    form_class = TrainingTemplateForm
    template_name = 'training/template_form.html'
    success_url = reverse_lazy('template_list')
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, 'Training template created successfully!')
        return response


@login_required
def model_evaluation(request):
    """Model evaluation page"""
    if request.method == 'POST':
        # Get selected model and dataset
        model_id = request.POST.get('model')
        dataset_id = request.POST.get('dataset')
        
        if model_id and dataset_id:
            from scanner.models import AIModel
            model = get_object_or_404(AIModel, id=model_id)
            dataset = get_object_or_404(Dataset, id=dataset_id, created_by=request.user)
            
            try:
                # Start evaluation task
                run_model_evaluation.delay(model.id, dataset.id, request.user.id)
                messages.success(request, 'Model evaluation started! Check the evaluation results page for updates.')
            except Exception as e:
                messages.error(request, f'Error starting evaluation: {str(e)}')
        else:
            messages.error(request, 'Please select both a model and a dataset')
    
    # Get available models and datasets
    from scanner.models import AIModel
    models = AIModel.objects.all().order_by('-created_at')
    datasets = Dataset.objects.filter(created_by=request.user, is_ready=True)
    
    context = {
        'models': models,
        'datasets': datasets,
    }
    
    return render(request, 'training/evaluation.html', context)


@login_required
def evaluation_results(request):
    """View evaluation results"""
    evaluations = EvaluationResult.objects.filter(
        evaluator=request.user
    ).order_by('-created_at')
    
    context = {
        'evaluations': evaluations,
    }
    
    return render(request, 'training/evaluation_results.html', context)


@login_required
def create_dummy_dataset(request):
    """Create dummy dataset for testing"""
    if request.method == 'POST':
        name = request.POST.get('name', 'Dummy Dataset')
        num_images = int(request.POST.get('num_images', 100))
        
        try:
            # Create dataset
            dataset = Dataset.objects.create(
                name=name,
                description=f"Dummy dataset with {num_images} synthetic X-ray images",
                created_by=request.user
            )
            
            # Create dataset directory
            dataset_dir = os.path.join(settings.MEDIA_ROOT, 'datasets', f"dataset_{dataset.id}")
            os.makedirs(dataset_dir, exist_ok=True)
            
            # Create subdirectories
            for subdir in ['images/train', 'images/val', 'images/test', 'labels/train', 'labels/val', 'labels/test']:
                os.makedirs(os.path.join(dataset_dir, subdir), exist_ok=True)
            
            dataset.data_dir = dataset_dir
            
            # Generate dummy data
            from scanner.detection_service import create_dummy_training_data
            annotations = create_dummy_training_data(dataset_dir, num_images)
            
            # Split data into train/val/test (70/20/10)
            train_size = int(num_images * 0.7)
            val_size = int(num_images * 0.2)
            
            # Move files to appropriate directories
            from .utils import split_dataset
            split_dataset(dataset_dir, train_size, val_size)
            
            dataset.update_statistics()
            
            messages.success(request, f'Dummy dataset "{name}" created with {num_images} images!')
            return redirect('dataset_detail', pk=dataset.id)
            
        except Exception as e:
            messages.error(request, f'Error creating dummy dataset: {str(e)}')
    
    return render(request, 'training/create_dummy_dataset.html')


@login_required
def training_logs(request, job_id):
    """View training logs"""
    job = get_object_or_404(TrainingJob, id=job_id, trainer=request.user)
    
    logs = []
    if job.log_file and os.path.exists(job.log_file.path):
        with open(job.log_file.path, 'r') as f:
            logs = f.readlines()
    
    context = {
        'job': job,
        'logs': logs,
    }
    
    return render(request, 'training/logs.html', context)


@login_required
def download_model_checkpoint(request, checkpoint_id):
    """Download model checkpoint"""
    checkpoint = get_object_or_404(ModelCheckpoint, id=checkpoint_id)
    
    if checkpoint.training_job.trainer != request.user:
        return HttpResponse('Unauthorized', status=401)
    
    if checkpoint.weights_file and os.path.exists(checkpoint.weights_file.path):
        with open(checkpoint.weights_file.path, 'rb') as f:
            response = HttpResponse(f.read(), content_type='application/octet-stream')
            response['Content-Disposition'] = f'attachment; filename="{checkpoint.weights_file.name}"'
            return response
    
    return HttpResponse('File not found', status=404)


@csrf_exempt
@login_required
def api_job_progress(request, job_id):
    """API endpoint to get job progress"""
    job = get_object_or_404(TrainingJob, id=job_id, trainer=request.user)
    
    data = {
        'status': job.status,
        'progress': job.progress,
        'current_epoch': job.checkpoints.last().epoch if job.checkpoints.exists() else 0,
        'total_epochs': job.epochs,
        'accuracy': job.checkpoints.last().accuracy if job.checkpoints.exists() else None,
        'loss': job.checkpoints.last().loss if job.checkpoints.exists() else None,
    }
    
    return JsonResponse(data)


@csrf_exempt
@login_required
def api_job_logs(request, job_id):
    """API endpoint to get job logs"""
    job = get_object_or_404(TrainingJob, id=job_id, trainer=request.user)
    
    logs = []
    if job.log_file and os.path.exists(job.log_file.path):
        with open(job.log_file.path, 'r') as f:
            lines = f.readlines()[-100:]  # Last 100 lines
            logs = [line.strip() for line in lines]
    
    return JsonResponse({'logs': logs})