from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponse
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.contrib import messages
from django.db.models import Count, Avg
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.conf import settings
import json
import time
import os
from datetime import datetime, timedelta

from .models import ScanResult, Detection, AIModel, Annotation, BoundingBox
from .forms import ScanForm, AnnotationForm
from .detection_service import detector
from .utils import generate_report
import logging

logger = logging.getLogger('clearscan')


@login_required
def scanner_dashboard(request):
    """Main scanner dashboard view"""
    # Get recent scans
    recent_scans = ScanResult.objects.filter(
        user=request.user
    ).order_by('-created_at')[:10]
    
    # Get statistics
    total_scans = ScanResult.objects.filter(user=request.user).count()
    completed_scans = ScanResult.objects.filter(
        user=request.user, 
        status='completed'
    ).count()
    
    # Get instrument detection statistics
    instrument_stats = Detection.objects.filter(
        scan_result__user=request.user
    ).values('instrument_type').annotate(
        count=Count('id'),
        avg_confidence=Avg('confidence_score')
    ).order_by('-count')
    
    context = {
        'recent_scans': recent_scans,
        'total_scans': total_scans,
        'completed_scans': completed_scans,
        'instrument_stats': instrument_stats,
    }
    
    return render(request, 'scanner/dashboard.html', context)


@login_required
def upload_scan(request):
    """Upload and process scan image"""
    if request.method == 'POST':
        form = ScanForm(request.POST, request.FILES)
        if form.is_valid():
            scan_result = form.save(commit=False)
            scan_result.user = request.user
            scan_result.status = 'pending'
            
            # Get image metadata
            image_file = request.FILES['original_image']
            scan_result.file_size = image_file.size
            
            # Save the scan
            scan_result.save()
            
            # Process the scan asynchronously (for now, process synchronously)
            try:
                process_scan(scan_result)
                messages.success(request, 'Scan processed successfully!')
            except Exception as e:
                scan_result.status = 'failed'
                scan_result.save()
                messages.error(request, f'Error processing scan: {str(e)}')
            
            return redirect('scan_detail', pk=scan_result.pk)
    else:
        form = ScanForm()
    
    return render(request, 'scanner/upload.html', {'form': form})


def process_scan(scan_result):
    """Process a scan image and detect instruments"""
    try:
        scan_result.status = 'processing'
        scan_result.save()
        
        start_time = time.time()
        
        # Get image path
        image_path = scan_result.original_image.path
        
        # Get image dimensions
        from PIL import Image
        with Image.open(image_path) as img:
            scan_result.image_width = img.width
            scan_result.image_height = img.height
        
        # Perform detection
        detections = detector.detect_instruments(
            image_path, 
            confidence_threshold=scan_result.confidence_threshold
        )
        
        # Save detections
        detection_objects = []
        for det in detections:
            detection_obj = Detection.objects.create(
                scan_result=scan_result,
                instrument_type=det['instrument_type'],
                confidence_score=det['confidence_score'],
                bounding_box=det['bounding_box']
            )
            detection_objects.append(detection_obj)
        
        # Draw detections on image
        if detections:
            processed_image = detector.draw_detections(image_path, detections)
            if processed_image:
                # Save processed image
                processed_filename = f"processed_{scan_result.id}.jpg"
                processed_path = os.path.join(settings.MEDIA_ROOT, 'scans/processed/', processed_filename)
                
                # Ensure directory exists
                os.makedirs(os.path.dirname(processed_path), exist_ok=True)
                
                processed_image.save(processed_path)
                
                # Update scan result
                scan_result.processed_image.name = f"scans/processed/{processed_filename}"
        
        # Update scan result
        scan_result.detection_count = len(detections)
        scan_result.processing_time = time.time() - start_time
        scan_result.status = 'completed'
        scan_result.save()
        
        logger.info(f"Scan {scan_result.id} processed successfully: {len(detections)} detections")
        
    except Exception as e:
        logger.error(f"Error processing scan {scan_result.id}: {str(e)}")
        scan_result.status = 'failed'
        scan_result.save()
        raise


class ScanDetailView(LoginRequiredMixin, DetailView):
    """Detailed view of a scan result"""
    model = ScanResult
    template_name = 'scanner/scan_detail.html'
    context_object_name = 'scan'
    
    def get_queryset(self):
        return ScanResult.objects.filter(user=self.request.user)


class ScanListView(LoginRequiredMixin, ListView):
    """List view of all scans"""
    model = ScanResult
    template_name = 'scanner/scan_list.html'
    context_object_name = 'scans'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = ScanResult.objects.filter(user=self.request.user)
        
        # Filter by status
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by date range
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        
        return queryset.order_by('-created_at')


@csrf_exempt
@login_required
@require_POST
def api_detect(request):
    """API endpoint for real-time detection"""
    try:
        if 'image' not in request.FILES:
            return JsonResponse({'error': 'No image provided'}, status=400)
        
        # Save uploaded file temporarily
        image_file = request.FILES['image']
        temp_path = default_storage.save(f'temp/{image_file.name}', ContentFile(image_file.read()))
        full_temp_path = os.path.join(settings.MEDIA_ROOT, temp_path)
        
        # Get confidence threshold
        confidence = float(request.POST.get('confidence', 0.5))
        
        # Perform detection
        detections = detector.detect_instruments(full_temp_path, confidence_threshold=confidence)
        
        # Draw detections
        processed_image = detector.draw_detections(full_temp_path, detections)
        processed_url = None
        if processed_image:
            processed_filename = f"processed_api_{int(time.time())}.jpg"
            processed_path = os.path.join(settings.MEDIA_ROOT, 'temp', processed_filename)
            os.makedirs(os.path.dirname(processed_path), exist_ok=True)
            processed_image.save(processed_path)
            processed_url = settings.MEDIA_URL + f'temp/{processed_filename}'
        
        # Clean up temporary files
        default_storage.delete(temp_path)
        
        response_data = {
            'success': True,
            'detections': detections,
            'detection_count': len(detections),
            'processed_image_url': processed_url,
            'processing_time': sum(d.get('inference_time', 0) for d in detections)
        }
        
        return JsonResponse(response_data)
        
    except Exception as e:
        logger.error(f"API detection error: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def annotation_tool(request, scan_id=None):
    """Annotation tool for creating training data"""
    scan = None
    if scan_id:
        scan = get_object_or_404(ScanResult, id=scan_id, user=request.user)
    
    if request.method == 'POST':
        form = AnnotationForm(request.POST, request.FILES)
        if form.is_valid():
            annotation = form.save(commit=False)
            annotation.annotator = request.user
            
            # Save the annotation
            annotation.save()
            
            # Process bounding boxes
            bounding_boxes_data = json.loads(request.POST.get('bounding_boxes', '[]'))
            for bbox_data in bounding_boxes_data:
                BoundingBox.objects.create(
                    annotation=annotation,
                    instrument_type=bbox_data['instrument_type'],
                    x=bbox_data['x'],
                    y=bbox_data['y'],
                    width=bbox_data['width'],
                    height=bbox_data['height']
                )
            
            messages.success(request, 'Annotation saved successfully!')
            return redirect('annotation_detail', pk=annotation.pk)
    else:
        form = AnnotationForm(initial={'scan_result': scan})
    
    # Get existing annotations
    user_annotations = Annotation.objects.filter(annotator=request.user).order_by('-created_at')
    
    context = {
        'form': form,
        'scan': scan,
        'annotations': user_annotations,
    }
    
    return render(request, 'scanner/annotation_tool.html', context)


class AnnotationDetailView(LoginRequiredMixin, DetailView):
    """Detailed view of an annotation"""
    model = Annotation
    template_name = 'scanner/annotation_detail.html'
    context_object_name = 'annotation'
    
    def get_queryset(self):
        return Annotation.objects.filter(annotator=self.request.user)


@login_required
def generate_scan_report(request, scan_id):
    """Generate and download scan report"""
    scan = get_object_or_404(ScanResult, id=scan_id, user=request.user)
    
    try:
        report_path = generate_report(scan)
        
        # Return the report file
        with open(report_path, 'rb') as f:
            response = HttpResponse(f.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="scan_report_{scan.id}.pdf"'
            return response
            
    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")
        messages.error(request, 'Error generating report')
        return redirect('scan_detail', pk=scan_id)


@login_required
def statistics_view(request):
    """Statistics and analytics view"""
    # Get date range from request
    days = int(request.GET.get('days', 30))
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    # Basic statistics
    total_scans = ScanResult.objects.filter(
        user=request.user,
        created_at__gte=start_date
    ).count()
    
    completed_scans = ScanResult.objects.filter(
        user=request.user,
        status='completed',
        created_at__gte=start_date
    ).count()
    
    # Detection statistics
    detection_stats = Detection.objects.filter(
        scan_result__user=request.user,
        scan_result__created_at__gte=start_date
    ).values('instrument_type').annotate(
        count=Count('id'),
        avg_confidence=Avg('confidence_score')
    ).order_by('-count')
    
    # Daily scan counts
    daily_scans = ScanResult.objects.filter(
        user=request.user,
        created_at__gte=start_date
    ).extra({
        'date': "date(created_at)"
    }).values('date').annotate(
        count=Count('id')
    ).order_by('date')
    
    # Processing time statistics
    avg_processing_time = ScanResult.objects.filter(
        user=request.user,
        status='completed',
        processing_time__isnull=False,
        created_at__gte=start_date
    ).aggregate(avg_time=Avg('processing_time'))['avg_time']
    
    context = {
        'total_scans': total_scans,
        'completed_scans': completed_scans,
        'detection_stats': detection_stats,
        'daily_scans': list(daily_scans),
        'avg_processing_time': avg_processing_time,
        'days': days,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'scanner/statistics.html', context)