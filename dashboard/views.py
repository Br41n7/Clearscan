from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.views.generic import TemplateView
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
import json

from scanner.models import ScanResult, Detection, AIModel
from training.models import TrainingJob, Dataset, EvaluationResult
from accounts.models import User


@login_required
def dashboard_home(request):
    """Main dashboard view"""
    user = request.user
    
    if user.user_type == 'admin':
        return admin_dashboard(request)
    elif user.user_type == 'trainer':
        return trainer_dashboard(request)
    else:
        return scanner_dashboard(request)


def scanner_dashboard(request):
    """Scanner user dashboard"""
    user = request.user
    
    # Get recent scans
    recent_scans = ScanResult.objects.filter(
        user=user
    ).order_by('-created_at')[:10]
    
    # Get statistics
    total_scans = ScanResult.objects.filter(user=user).count()
    completed_scans = ScanResult.objects.filter(user=user, status='completed').count()
    
    # Get detection statistics
    instrument_stats = Detection.objects.filter(
        scan_result__user=user
    ).values('instrument_type').annotate(
        count=Count('id'),
        avg_confidence=Avg('confidence_score')
    ).order_by('-count')[:5]
    
    # Get daily scan counts for last 30 days
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)
    
    daily_scans = ScanResult.objects.filter(
        user=user,
        created_at__gte=start_date
    ).extra({
        'date': "date(created_at)"
    }).values('date').annotate(
        count=Count('id')
    ).order_by('date')
    
    context = {
        'user_type': 'scanner',
        'recent_scans': recent_scans,
        'total_scans': total_scans,
        'completed_scans': completed_scans,
        'instrument_stats': list(instrument_stats),
        'daily_scans': list(daily_scans),
        'completion_rate': (completed_scans / total_scans * 100) if total_scans > 0 else 0,
    }
    
    return render(request, 'dashboard/scanner_dashboard.html', context)


def trainer_dashboard(request):
    """AI trainer dashboard"""
    user = request.user
    
    # Get recent training jobs
    recent_jobs = TrainingJob.objects.filter(
        trainer=user
    ).order_by('-created_at')[:10]
    
    # Get training statistics
    total_jobs = TrainingJob.objects.filter(trainer=user).count()
    completed_jobs = TrainingJob.objects.filter(trainer=user, status='completed').count()
    running_jobs = TrainingJob.objects.filter(trainer=user, status='running').count()
    
    # Get datasets
    datasets = Dataset.objects.filter(created_by=user).order_by('-created_at')[:5]
    
    # Get recent evaluations
    recent_evaluations = EvaluationResult.objects.filter(
        evaluator=user
    ).order_by('-created_at')[:5]
    
    # Get training performance trends
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)
    
    monthly_jobs = TrainingJob.objects.filter(
        trainer=user,
        created_at__gte=start_date
    ).extra({
        'month': "date_trunc('month', created_at)"
    }).values('month').annotate(
        count=Count('id')
    ).order_by('month')
    
    context = {
        'user_type': 'trainer',
        'recent_jobs': recent_jobs,
        'total_jobs': total_jobs,
        'completed_jobs': completed_jobs,
        'running_jobs': running_jobs,
        'datasets': datasets,
        'recent_evaluations': recent_evaluations,
        'monthly_jobs': list(monthly_jobs),
        'success_rate': (completed_jobs / total_jobs * 100) if total_jobs > 0 else 0,
    }
    
    return render(request, 'dashboard/trainer_dashboard.html', context)


def admin_dashboard(request):
    """Administrator dashboard"""
    user = request.user
    
    if user.user_type != 'admin':
        return redirect('dashboard_home')
    
    # System-wide statistics
    total_users = User.objects.count()
    total_scans = ScanResult.objects.count()
    total_models = AIModel.objects.count()
    total_jobs = TrainingJob.objects.count()
    
    # User statistics
    user_stats = User.objects.values('user_type').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Recent activity
    recent_scans = ScanResult.objects.order_by('-created_at')[:10]
    recent_jobs = TrainingJob.objects.order_by('-created_at')[:10]
    new_users = User.objects.order_by('-date_joined')[:10]
    
    # Model performance
    model_stats = AIModel.objects.filter(
        accuracy__isnull=False
    ).order_by('-accuracy')[:5]
    
    # System health
    active_jobs = TrainingJob.objects.filter(status='running').count()
    failed_jobs = TrainingJob.objects.filter(status='failed').count()
    
    # Usage trends (last 30 days)
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)
    
    daily_scans = ScanResult.objects.filter(
        created_at__gte=start_date
    ).extra({
        'date': "date(created_at)"
    }).values('date').annotate(
        count=Count('id')
    ).order_by('date')
    
    daily_users = User.objects.filter(
        date_joined__gte=start_date
    ).extra({
        'date': "date(date_joined)"
    }).values('date').annotate(
        count=Count('id')
    ).order_by('date')
    
    # Storage statistics
    storage_stats = {
        'scans': ScanResult.objects.aggregate(
            total_size=Avg('file_size'),
            count=Count('id')
        ),
        'models': AIModel.objects.count(),
        'datasets': Dataset.objects.count()
    }
    
    context = {
        'user_type': 'admin',
        'total_users': total_users,
        'total_scans': total_scans,
        'total_models': total_models,
        'total_jobs': total_jobs,
        'user_stats': list(user_stats),
        'recent_scans': recent_scans,
        'recent_jobs': recent_jobs,
        'new_users': new_users,
        'model_stats': model_stats,
        'active_jobs': active_jobs,
        'failed_jobs': failed_jobs,
        'daily_scans': list(daily_scans),
        'daily_users': list(daily_users),
        'storage_stats': storage_stats,
    }
    
    return render(request, 'dashboard/admin_dashboard.html', context)


@login_required
def system_analytics(request):
    """System-wide analytics view (admin only)"""
    if request.user.user_type != 'admin':
        return redirect('dashboard_home')
    
    # Time range from request
    days = int(request.GET.get('days', 30))
    end_date = timezone.now()
    start_date = end_date - timedelta(days=days)
    
    # Scan analytics
    scan_analytics = {
        'total': ScanResult.objects.filter(created_at__gte=start_date).count(),
        'completed': ScanResult.objects.filter(
            created_at__gte=start_date,
            status='completed'
        ).count(),
        'failed': ScanResult.objects.filter(
            created_at__gte=start_date,
            status='failed'
        ).count(),
        'avg_processing_time': ScanResult.objects.filter(
            created_at__gte=start_date,
            processing_time__isnull=False
        ).aggregate(avg_time=Avg('processing_time'))['avg_time'] or 0
    }
    
    # Detection analytics
    detection_analytics = Detection.objects.filter(
        scan_result__created_at__gte=start_date
    ).values('instrument_type').annotate(
        count=Count('id'),
        avg_confidence=Avg('confidence_score')
    ).order_by('-count')
    
    # User activity analytics
    user_activity = User.objects.annotate(
        scan_count=Count('scanresult', filter=Q(scanresult__created_at__gte=start_date)),
        last_login=Max('last_login')
    ).filter(scan_count__gt=0).order_by('-scan_count')[:20]
    
    # Model usage analytics
    model_usage = AIModel.objects.annotate(
        usage_count=Count('scanresult', filter=Q(scanresult__created_at__gte=start_date))
    ).filter(usage_count__gt=0).order_by('-usage_count')
    
    # Training analytics
    training_analytics = {
        'total_jobs': TrainingJob.objects.filter(created_at__gte=start_date).count(),
        'completed_jobs': TrainingJob.objects.filter(
            created_at__gte=start_date,
            status='completed'
        ).count(),
        'avg_accuracy': TrainingJob.objects.filter(
            created_at__gte=start_date,
            final_accuracy__isnull=False
        ).aggregate(avg_acc=Avg('final_accuracy'))['avg_acc'] or 0,
        'total_training_time': TrainingJob.objects.filter(
            created_at__gte=start_date,
            training_time__isnull=False
        ).aggregate(total_time=Sum('training_time'))['total_time'] or 0
    }
    
    context = {
        'days': days,
        'scan_analytics': scan_analytics,
        'detection_analytics': list(detection_analytics),
        'user_activity': user_activity,
        'model_usage': model_usage,
        'training_analytics': training_analytics,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'dashboard/analytics.html', context)


@login_required
def model_performance_dashboard(request):
    """Model performance comparison dashboard"""
    if request.user.user_type not in ['admin', 'trainer']:
        return redirect('dashboard_home')
    
    # Get all models with evaluation results
    models = AIModel.objects.filter(
        evaluationresult__isnull=False
    ).distinct()
    
    model_performance = []
    for model in models:
        latest_eval = model.evaluations.order_by('-created_at').first()
        if latest_eval:
            model_performance.append({
                'model': model,
                'evaluation': latest_eval,
                'usage_count': ScanResult.objects.filter(
                    created_at__gte=timezone.now() - timedelta(days=30)
                ).count(),  # This would need to be model-specific in real implementation
            })
    
    # Get evaluation trends
    evaluation_trends = EvaluationResult.objects.filter(
        created_at__gte=timezone.now() - timedelta(days=90)
    ).extra({
        'date': "date(created_at)"
    }).values('date').annotate(
        avg_map=Avg('map_50'),
        avg_precision=Avg('precision'),
        avg_recall=Avg('recall'),
        count=Count('id')
    ).order_by('date')
    
    context = {
        'model_performance': model_performance,
        'evaluation_trends': list(evaluation_trends),
    }
    
    return render(request, 'dashboard/model_performance.html', context)


@login_required
def user_activity_dashboard(request):
    """User activity dashboard (admin only)"""
    if request.user.user_type != 'admin':
        return redirect('dashboard_home')
    
    # Get user statistics
    user_stats = {
        'total': User.objects.count(),
        'active_last_30d': User.objects.filter(
            last_login__gte=timezone.now() - timedelta(days=30)
        ).count(),
        'new_last_30d': User.objects.filter(
            date_joined__gte=timezone.now() - timedelta(days=30)
        ).count(),
        'by_type': list(User.objects.values('user_type').annotate(
            count=Count('id')
        ).order_by('-count'))
    }
    
    # Get most active users
    most_active = User.objects.annotate(
        scan_count=Count('scanresult'),
        training_count=Count('trainingjob')
    ).filter(
        Q(scan_count__gt=0) | Q(training_count__gt=0)
    ).order_by('-scan_count')[:20]
    
    # Get user registration trends
    registration_trends = User.objects.extra({
        'month': "date_trunc('month', date_joined)"
    }).values('month').annotate(
        count=Count('id')
    ).order_by('month')[:12]
    
    context = {
        'user_stats': user_stats,
        'most_active': most_active,
        'registration_trends': list(registration_trends),
    }
    
    return render(request, 'dashboard/user_activity.html', context)


@login_required
def api_dashboard_stats(request):
    """API endpoint for dashboard statistics"""
    user = request.user
    
    if user.user_type == 'admin':
        # Admin stats
        stats = {
            'total_users': User.objects.count(),
            'total_scans': ScanResult.objects.count(),
            'total_models': AIModel.objects.count(),
            'active_jobs': TrainingJob.objects.filter(status='running').count(),
            'failed_jobs': TrainingJob.objects.filter(status='failed').count(),
        }
    
    elif user.user_type == 'trainer':
        # Trainer stats
        stats = {
            'total_jobs': TrainingJob.objects.filter(trainer=user).count(),
            'completed_jobs': TrainingJob.objects.filter(trainer=user, status='completed').count(),
            'running_jobs': TrainingJob.objects.filter(trainer=user, status='running').count(),
            'datasets': Dataset.objects.filter(created_by=user).count(),
        }
    
    else:
        # Scanner stats
        stats = {
            'total_scans': ScanResult.objects.filter(user=user).count(),
            'completed_scans': ScanResult.objects.filter(user=user, status='completed').count(),
            'total_detections': Detection.objects.filter(scan_result__user=user).count(),
        }
    
    return JsonResponse(stats)


@login_required
def api_real_time_activity(request):
    """API endpoint for real-time activity feed"""
    user = request.user
    
    if user.user_type == 'admin':
        # Admin can see all activity
        recent_scans = ScanResult.objects.order_by('-created_at')[:5]
        recent_jobs = TrainingJob.objects.order_by('-created_at')[:5]
        
        activity = []
        
        for scan in recent_scans:
            activity.append({
                'type': 'scan',
                'message': f"New scan by {scan.user.username}",
                'timestamp': scan.created_at.isoformat(),
                'status': scan.status,
            })
        
        for job in recent_jobs:
            activity.append({
                'type': 'training',
                'message': f"Training job '{job.name}' by {job.trainer.username}",
                'timestamp': job.created_at.isoformat(),
                'status': job.status,
            })
    
    else:
        # User-specific activity
        activity = []
        
        recent_scans = ScanResult.objects.filter(user=user).order_by('-created_at')[:5]
        for scan in recent_scans:
            activity.append({
                'type': 'scan',
                'message': f"Your scan completed",
                'timestamp': scan.created_at.isoformat(),
                'status': scan.status,
            })
        
        if user.user_type == 'trainer':
            recent_jobs = TrainingJob.objects.filter(trainer=user).order_by('-created_at')[:5]
            for job in recent_jobs:
                activity.append({
                    'type': 'training',
                    'message': f"Training job '{job.name}'",
                    'timestamp': job.created_at.isoformat(),
                    'status': job.status,
                })
    
    # Sort by timestamp
    activity.sort(key=lambda x: x['timestamp'], reverse=True)
    
    return JsonResponse({'activity': activity[:10]})