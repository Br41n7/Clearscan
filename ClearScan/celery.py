import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'clearscan.settings')

app = Celery('clearscan')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Configure periodic tasks
app.conf.beat_schedule = {
    # Clean up old training logs every day at midnight
    'cleanup-old-logs': {
        'task': 'training.tasks.cleanup_old_logs',
        'schedule': crontab(hour=0, minute=0),
    },
    
    # Update system statistics every hour
    'update-system-stats': {
        'task': 'dashboard.tasks.update_system_statistics',
        'schedule': crontab(minute=0),
    },
    
    # Backup important data every day at 2 AM
    'backup-database': {
        'task': 'clearscan.tasks.backup_database',
        'schedule': crontab(hour=2, minute=0),
    },
}

# Task configuration
app.conf.task_routes = {
    'scanner.tasks.*': {'queue': 'scanner'},
    'training.tasks.*': {'queue': 'training'},
    'dashboard.tasks.*': {'queue': 'dashboard'},
}

# Task time limits
app.conf.task_time_limit = 3600  # 1 hour
app.conf.task_soft_time_limit = 3000  # 50 minutes

# Worker settings
app.conf.worker_prefetch_multiplier = 1
app.conf.task_acks_late = True
app.conf.worker_max_tasks_per_child = 1000

# Result backend settings
app.conf.result_expires = 3600  # Results expire after 1 hour
app.conf.result_compression = 'gzip'

# Security
app.conf.worker_send_task_events = True
app.conf.task_send_sent_event = True


@app.task(bind=True)
def debug_task(self):
    """Debug task to test Celery connection"""
    print(f'Request: {self.request!r}')


@app.task
def test_task():
    """Simple test task"""
    return 'Celery is working!'