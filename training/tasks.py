from celery import shared_task
from django.core.files.base import ContentFile
from django.conf import settings
from django.utils import timezone
import os
import json
import time
import subprocess
import yaml
import torch
import logging

from .models import TrainingJob, ModelCheckpoint, EvaluationResult, Dataset
from .utils import prepare_training_data, create_training_script, evaluate_model
from scanner.models import AIModel
from scanner.detection_service import YOLOv5Detector

logger = logging.getLogger('clearscan')


@shared_task
def run_training_job(job_id):
    """Run training job in background"""
    try:
        job = TrainingJob.objects.get(id=job_id)
        job.update_progress(0, "Starting training job...")
        
        # Prepare training data
        job.update_progress(5, "Preparing training data...")
        prepare_training_data(job)
        
        # Create training script
        job.update_progress(10, "Creating training script...")
        script_path = create_training_script(job)
        
        # Create checkpoints directory
        checkpoints_dir = os.path.join(settings.MEDIA_ROOT, 'training', 'checkpoints', f'job_{job_id}')
        os.makedirs(checkpoints_dir, exist_ok=True)
        job.checkpoints_dir = checkpoints_dir
        job.save()
        
        # Run training
        job.update_progress(15, "Starting YOLOv5 training...")
        
        # Training command
        cmd = [
            'python', '-m', 'torch.distributed.launch',
            '--nproc_per_node', '1',
            '--master_port', str(12345 + job_id % 1000),
            script_path,
            '--img', str(job.image_size),
            '--batch', str(job.batch_size),
            '--epochs', str(job.epochs),
            '--data', os.path.join(job.dataset.data_dir, 'dataset.yaml'),
            '--weights', job.model.model_file.path if job.model.model_file else 'yolov5s.pt',
            '--project', checkpoints_dir,
            '--name', f'run_{job_id}',
            '--exist-ok',
            '--device', '0' if torch.cuda.is_available() else 'cpu'
        ]
        
        # Add additional parameters
        if job.learning_rate != 0.001:
            cmd.extend(['--lr', str(job.learning_rate)])
        
        if job.confidence_threshold != 0.5:
            cmd.extend(['--conf-thres', str(job.confidence_threshold)])
        
        if job.iou_threshold != 0.45:
            cmd.extend(['--iou-thres', str(job.iou_threshold)])
        
        if job.enable_augmentation:
            cmd.extend(['--augment'])
        
        # Log training command
        job.append_log(f"Running command: {' '.join(cmd)}")
        
        # Start training process
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            cwd=os.path.join(settings.BASE_DIR, 'yolov5') if os.path.exists(os.path.join(settings.BASE_DIR, 'yolov5')) else settings.BASE_DIR
        )
        
        # Monitor training progress
        epoch = 0
        while process.poll() is None:
            # Read output
            line = process.stdout.readline()
            if line:
                job.append_log(line.strip())
                
                # Parse progress from output
                if 'Epoch' in line and '/' in line:
                    try:
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if part == 'Epoch' and i + 1 < len(parts):
                                epoch_part = parts[i + 1].replace('/', '')
                                epoch = int(epoch_part)
                                progress = (epoch / job.epochs) * 100
                                job.update_progress(progress, f"Training epoch {epoch}/{job.epochs}")
                                break
                    except (ValueError, IndexError):
                        pass
                
                # Check for checkpoint creation
                if 'Saving' in line and '.pt' in line:
                    # Parse metrics from output
                    try:
                        # Extract metrics like mAP, precision, recall
                        if 'mAP' in line:
                            job.append_log(f"Checkpoint saved at epoch {epoch}")
                    except:
                        pass
            
            time.sleep(1)
        
        # Get remaining output
        remaining_output = process.stdout.read()
        if remaining_output:
            job.append_log(remaining_output)
        
        # Check training result
        if process.returncode == 0:
            job.complete_training()
            
            # Find best weights file
            best_weights_path = os.path.join(checkpoints_dir, f'run_{job_id}', 'weights', 'best.pt')
            if os.path.exists(best_weights_path):
                # Save final model
                with open(best_weights_path, 'rb') as f:
                    job.weights_file.save(f'job_{job_id}_best.pt', ContentFile(f.read()))
            
            job.append_log("Training completed successfully!")
            logger.info(f"Training job {job_id} completed successfully")
            
        else:
            job.fail_training("Training process failed with non-zero exit code")
            logger.error(f"Training job {job_id} failed")
        
    except Exception as e:
        logger.error(f"Error in training job {job_id}: {str(e)}")
        try:
            job = TrainingJob.objects.get(id=job_id)
            job.fail_training(str(e))
        except:
            pass


@shared_task
def run_model_evaluation(model_id, dataset_id, evaluator_id):
    """Run model evaluation in background"""
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        model = AIModel.objects.get(id=model_id)
        dataset = Dataset.objects.get(id=dataset_id)
        evaluator = User.objects.get(id=evaluator_id)
        
        # Create evaluation result
        evaluation = EvaluationResult.objects.create(
            model=model,
            dataset=dataset,
            evaluator=evaluator
        )
        
        # Load model
        detector = YOLOv5Detector(
            model_path=model.model_file.path if model.model_file else None
        )
        
        # Run evaluation
        metrics = evaluate_model(detector, dataset)
        
        # Save results
        evaluation.precision = metrics.get('precision', 0)
        evaluation.recall = metrics.get('recall', 0)
        evaluation.f1_score = metrics.get('f1_score', 0)
        evaluation.map_50 = metrics.get('map_50', 0)
        evaluation.map_50_95 = metrics.get('map_50_95', 0)
        evaluation.per_class_metrics = metrics.get('per_class_metrics', {})
        evaluation.confusion_matrix = metrics.get('confusion_matrix', [])
        evaluation.test_images_count = metrics.get('test_images', 0)
        evaluation.test_detections_count = metrics.get('total_detections', 0)
        evaluation.evaluation_log = metrics.get('log', '')
        
        evaluation.save()
        
        logger.info(f"Model evaluation completed: Model {model_id}, Dataset {dataset_id}")
        
    except Exception as e:
        logger.error(f"Error in model evaluation: {str(e)}")
        raise


@shared_task
def schedule_training_jobs():
    """Schedule recurring training jobs"""
    from .models import TrainingSchedule
    
    schedules = TrainingSchedule.objects.filter(
        is_active=True,
        next_run__lte=timezone.now()
    )
    
    for schedule in schedules:
        try:
            # Create new training job from schedule
            job = TrainingJob.objects.create(
                name=f"Scheduled: {schedule.name}",
                description=f"Automatically created from schedule: {schedule.description}",
                model=schedule.model_template,
                dataset=schedule.dataset,
                trainer=schedule.trainer,
                epochs=schedule.default_epochs,
                batch_size=schedule.default_batch_size,
                learning_rate=schedule.default_learning_rate
            )
            
            # Start the training job
            job.start_training()
            
            # Update schedule
            schedule.last_run = timezone.now()
            schedule.calculate_next_run()
            
            logger.info(f"Scheduled training job created: {job.name}")
            
        except Exception as e:
            logger.error(f"Error creating scheduled training job: {str(e)}")


@shared_task
def cleanup_old_checkpoints():
    """Clean up old model checkpoints to save disk space"""
    from datetime import timedelta
    
    # Delete checkpoints older than 30 days
    cutoff_date = timezone.now() - timedelta(days=30)
    
    old_checkpoints = ModelCheckpoint.objects.filter(
        created_at__lt=cutoff_date,
        is_best=False
    )
    
    for checkpoint in old_checkpoints:
        try:
            # Delete file
            if checkpoint.weights_file and os.path.exists(checkpoint.weights_file.path):
                os.remove(checkpoint.weights_file.path)
            
            # Delete database record
            checkpoint.delete()
            
        except Exception as e:
            logger.error(f"Error deleting checkpoint {checkpoint.id}: {str(e)}")
    
    logger.info(f"Cleaned up {old_checkpoints.count()} old checkpoints")


@shared_task
def generate_model_report(model_id):
    """Generate comprehensive model performance report"""
    try:
        model = AIModel.objects.get(id=model_id)
        
        # Collect statistics
        from scanner.models import ScanResult, Detection
        from django.db.models import Count, Avg
        
        # Get recent scan results using this model
        recent_scans = ScanResult.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=30),
            status='completed'
        ).annotate(
            detection_count=Count('detections'),
            avg_confidence=Avg('detections__confidence_score')
        )
        
        # Generate report
        report_data = {
            'model_info': {
                'name': model.name,
                'version': model.version,
                'accuracy': model.accuracy,
                'precision': model.precision,
                'recall': model.recall,
                'f1_score': model.f1_score
            },
            'usage_stats': {
                'total_scans': recent_scans.count(),
                'total_detections': Detection.objects.filter(
                    scan_result__in=recent_scans
                ).count(),
                'avg_confidence': Detection.objects.filter(
                    scan_result__in=recent_scans
                ).aggregate(avg_conf=Avg('confidence_score'))['avg_conf'] or 0
            },
            'performance_trends': list(recent_scans.values(
                'created_at__date'
            ).annotate(
                scans_count=Count('id'),
                avg_confidence=Avg('detections__confidence_score')
            ).order_by('created_at__date'))
        }
        
        # Save report
        report_filename = f"model_report_{model_id}_{int(time.time())}.json"
        report_path = os.path.join(settings.MEDIA_ROOT, 'reports', report_filename)
        
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        with open(report_path, 'w') as f:
            json.dump(report_data, f, indent=2, default=str)
        
        logger.info(f"Generated model report: {report_path}")
        
    except Exception as e:
        logger.error(f"Error generating model report: {str(e)}")


@shared_task
def backup_training_data():
    """Backup training data and models"""
    try:
        import shutil
        from datetime import datetime
        
        backup_dir = os.path.join(
            settings.MEDIA_ROOT, 'backups', 
            f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )
        os.makedirs(backup_dir, exist_ok=True)
        
        # Backup models
        models_dir = os.path.join(settings.MEDIA_ROOT, 'models')
        if os.path.exists(models_dir):
            shutil.copytree(models_dir, os.path.join(backup_dir, 'models'), dirs_exist_ok=True)
        
        # Backup training checkpoints
        training_dir = os.path.join(settings.MEDIA_ROOT, 'training')
        if os.path.exists(training_dir):
            shutil.copytree(training_dir, os.path.join(backup_dir, 'training'), dirs_exist_ok=True)
        
        # Backup datasets
        datasets_dir = os.path.join(settings.MEDIA_ROOT, 'datasets')
        if os.path.exists(datasets_dir):
            shutil.copytree(datasets_dir, os.path.join(backup_dir, 'datasets'), dirs_exist_ok=True)
        
        logger.info(f"Training data backed up to: {backup_dir}")
        
    except Exception as e:
        logger.error(f"Error backing up training data: {str(e)}")


@shared_task
def validate_dataset(dataset_id):
    """Validate dataset integrity and format"""
    try:
        dataset = Dataset.objects.get(id=dataset_id)
        
        # Check if required directories exist
        required_dirs = [
            'images/train', 'images/val', 'images/test',
            'labels/train', 'labels/val', 'labels/test'
        ]
        
        missing_dirs = []
        for dir_path in required_dirs:
            full_path = os.path.join(dataset.data_dir, dir_path)
            if not os.path.exists(full_path):
                missing_dirs.append(dir_path)
        
        if missing_dirs:
            dataset.is_ready = False
            dataset.save()
            raise ValueError(f"Missing directories: {', '.join(missing_dirs)}")
        
        # Check for matching image and label files
        from .utils import validate_dataset_files
        validation_results = validate_dataset_files(dataset.data_dir)
        
        if validation_results['errors']:
            dataset.is_ready = False
            dataset.save()
            raise ValueError(f"Dataset validation errors: {validation_results['errors']}")
        
        dataset.is_ready = True
        dataset.update_statistics()
        
        logger.info(f"Dataset {dataset_id} validated successfully")
        
    except Exception as e:
        logger.error(f"Error validating dataset {dataset_id}: {str(e)}")
        raise