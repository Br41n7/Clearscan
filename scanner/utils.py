import os
import json
import time
from datetime import datetime
from django.conf import settings
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from PIL import Image as PILImage
import io
import logging

logger = logging.getLogger('clearscan')


def generate_report(scan_result):
    """
    Generate a PDF report for a scan result
    
    Args:
        scan_result: ScanResult instance
        
    Returns:
        Path to generated PDF file
    """
    try:
        # Create reports directory if it doesn't exist
        reports_dir = os.path.join(settings.MEDIA_ROOT, 'reports')
        os.makedirs(reports_dir, exist_ok=True)
        
        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"scan_report_{scan_result.id}_{timestamp}.pdf"
        filepath = os.path.join(reports_dir, filename)
        
        # Create PDF document
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        story = []
        
        # Get styles
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=12,
            textColor=colors.darkblue
        )
        
        # Title
        story.append(Paragraph("ClearScan - Surgical Instrument Detection Report", title_style))
        story.append(Spacer(1, 20))
        
        # Scan Information
        scan_info = [
            ['Scan ID:', str(scan_result.id)],
            ['Patient/User:', scan_result.user.username],
            ['Scan Date:', scan_result.created_at.strftime('%Y-%m-%d %H:%M:%S')],
            ['Status:', scan_result.get_status_display()],
            ['Detection Count:', str(scan_result.detection_count)],
            ['Processing Time:', f"{scan_result.processing_time:.2f} seconds" if scan_result.processing_time else 'N/A'],
            ['Confidence Threshold:', str(scan_result.confidence_threshold)],
            ['Image Dimensions:', f"{scan_result.image_width}x{scan_result.image_height}" if scan_result.image_width else 'N/A'],
        ]
        
        scan_table = Table(scan_info, colWidths=[2*inch, 4*inch])
        scan_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (1, 0), (1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(Paragraph("Scan Information", heading_style))
        story.append(scan_table)
        story.append(Spacer(1, 20))
        
        # Detection Results
        if scan_result.detections.exists():
            story.append(Paragraph("Detection Results", heading_style))
            
            detection_data = [['Instrument Type', 'Confidence', 'Position (X, Y)', 'Size (W x H)', 'Area (px²)']]
            
            for detection in scan_result.detections.all():
                bbox = detection.bounding_box
                detection_data.append([
                    detection.get_instrument_type_display(),
                    f"{detection.confidence_score:.3f}",
                    f"({bbox['x']}, {bbox['y']})",
                    f"{bbox['width']} x {bbox['height']}",
                    f"{detection.area or 0:.0f}"
                ])
            
            detection_table = Table(detection_data, colWidths=[1.5*inch, 1*inch, 1.2*inch, 1.2*inch, 1*inch])
            detection_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
            ]))
            
            story.append(detection_table)
            story.append(Spacer(1, 20))
        else:
            story.append(Paragraph("No instruments detected.", heading_style))
            story.append(Spacer(1, 20))
        
        # Images
        # Original Image
        if scan_result.original_image and os.path.exists(scan_result.original_image.path):
            story.append(Paragraph("Original Image", heading_style))
            
            # Resize image for PDF
            try:
                img = PILImage.open(scan_result.original_image.path)
                img.thumbnail((4*inch, 4*inch))
                
                img_buffer = io.BytesIO()
                img.save(img_buffer, format='JPEG')
                img_buffer.seek(0)
                
                original_img = Image(img_buffer, width=4*inch, height=4*inch)
                story.append(original_img)
            except Exception as e:
                logger.error(f"Error adding original image to report: {str(e)}")
                story.append(Paragraph("Original image could not be displayed.", styles['Normal']))
            
            story.append(Spacer(1, 20))
        
        # Processed Image (if available)
        if scan_result.processed_image and os.path.exists(scan_result.processed_image.path):
            story.append(Paragraph("Processed Image (with Detections)", heading_style))
            
            try:
                img = PILImage.open(scan_result.processed_image.path)
                img.thumbnail((4*inch, 4*inch))
                
                img_buffer = io.BytesIO()
                img.save(img_buffer, format='JPEG')
                img_buffer.seek(0)
                
                processed_img = Image(img_buffer, width=4*inch, height=4*inch)
                story.append(processed_img)
            except Exception as e:
                logger.error(f"Error adding processed image to report: {str(e)}")
                story.append(Paragraph("Processed image could not be displayed.", styles['Normal']))
            
            story.append(Spacer(1, 20))
        
        # Footer
        footer_text = f"Report generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} by ClearScan AI"
        story.append(Paragraph(footer_text, styles['Normal']))
        
        # Build PDF
        doc.build(story)
        
        logger.info(f"Report generated successfully: {filepath}")
        return filepath
        
    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")
        raise


def validate_image_file(file):
    """
    Validate uploaded image file
    
    Args:
        file: Uploaded file object
        
    Returns:
        tuple: (is_valid, error_message)
    """
    try:
        # Check file size (max 50MB)
        if file.size > 50 * 1024 * 1024:
            return False, "File size cannot exceed 50MB"
        
        # Check file extension
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.dcm']
        file_extension = os.path.splitext(file.name)[1].lower()
        if file_extension not in allowed_extensions:
            return False, f"Invalid file format. Allowed formats: {', '.join(allowed_extensions)}"
        
        # Try to open the image
        if file_extension != '.dcm':
            from PIL import Image
            img = Image.open(file)
            img.verify()
        
        return True, ""
        
    except Exception as e:
        return False, f"Invalid image file: {str(e)}"


def calculate_image_statistics(image_path):
    """
    Calculate basic image statistics
    
    Args:
        image_path: Path to image file
        
    Returns:
        dict: Image statistics
    """
    try:
        from PIL import Image
        import numpy as np
        
        img = Image.open(image_path)
        img_array = np.array(img)
        
        stats = {
            'width': img.width,
            'height': img.height,
            'channels': len(img_array.shape) if len(img_array.shape) == 2 else img_array.shape[2],
            'mean_brightness': float(np.mean(img_array)),
            'std_brightness': float(np.std(img_array)),
            'min_pixel': int(np.min(img_array)),
            'max_pixel': int(np.max(img_array)),
            'file_size': os.path.getsize(image_path)
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Error calculating image statistics: {str(e)}")
        return {}


def export_annotations_to_yolo(annotations, output_dir):
    """
    Export annotations to YOLO format for training
    
    Args:
        annotations: QuerySet of Annotation objects
        output_dir: Directory to save YOLO format files
        
    Returns:
        list: Paths to generated label files
    """
    label_paths = []
    
    # Instrument types mapping
    instrument_types = {
        'scalpel': 0,
        'forceps': 1,
        'scissors': 2,
        'retractor': 3,
        'needle_holder': 4,
        'suction': 5,
        'clamp': 6,
        'other': 7
    }
    
    os.makedirs(output_dir, exist_ok=True)
    
    for annotation in annotations:
        try:
            # Get image dimensions
            if annotation.image and os.path.exists(annotation.image.path):
                from PIL import Image
                img = Image.open(annotation.image.path)
                img_width, img_height = img.size
                
                # Create label file
                label_filename = os.path.splitext(os.path.basename(annotation.image.name))[0] + '.txt'
                label_path = os.path.join(output_dir, label_filename)
                
                with open(label_path, 'w') as f:
                    for bbox in annotation.bounding_boxes.all():
                        if bbox.instrument_type in instrument_types:
                            class_id = instrument_types[bbox.instrument_type]
                            
                            # Convert to YOLO format (normalized)
                            x_center = (bbox.x + bbox.width / 2) / img_width
                            y_center = (bbox.y + bbox.height / 2) / img_height
                            width = bbox.width / img_width
                            height = bbox.height / img_height
                            
                            f.write(f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}\n")
                
                label_paths.append(label_path)
                
        except Exception as e:
            logger.error(f"Error exporting annotation {annotation.id}: {str(e)}")
    
    return label_paths


def create_training_config(output_dir, params):
    """
    Create YOLOv5 training configuration file
    
    Args:
        output_dir: Directory to save config file
        params: Training parameters dictionary
        
    Returns:
        str: Path to config file
    """
    config = {
        'train': os.path.join(output_dir, 'images/train'),
        'val': os.path.join(output_dir, 'images/val'),
        'test': os.path.join(output_dir, 'images/test'),
        'nc': 8,  # Number of classes
        'names': ['scalpel', 'forceps', 'scissors', 'retractor', 'needle_holder', 'suction', 'clamp', 'other']
    }
    
    config_path = os.path.join(output_dir, 'dataset.yaml')
    
    with open(config_path, 'w') as f:
        import yaml
        yaml.dump(config, f, default_flow_style=False)
    
    return config_path


def backup_model_files(model, backup_dir):
    """
    Create backup of model files
    
    Args:
        model: AIModel instance
        backup_dir: Directory to save backup
        
    Returns:
        str: Path to backup archive
    """
    try:
        import zipfile
        
        os.makedirs(backup_dir, exist_ok=True)
        
        backup_filename = f"model_backup_{model.id}_{int(time.time())}.zip"
        backup_path = os.path.join(backup_dir, backup_filename)
        
        with zipfile.ZipFile(backup_path, 'w') as zipf:
            if model.model_file and os.path.exists(model.model_file.path):
                zipf.write(model.model_file.path, os.path.basename(model.model_file.name))
            
            if model.config_file and os.path.exists(model.config_file.path):
                zipf.write(model.config_file.path, os.path.basename(model.config_file.name))
        
        return backup_path
        
    except Exception as e:
        logger.error(f"Error creating model backup: {str(e)}")
        return None


def calculate_model_metrics(predictions, ground_truth):
    """
    Calculate model performance metrics
    
    Args:
        predictions: List of predicted bounding boxes
        ground_truth: List of ground truth bounding boxes
        
    Returns:
        dict: Performance metrics
    """
    try:
        import numpy as np
        
        # Calculate IoU (Intersection over Union)
        def calculate_iou(box1, box2):
            x1 = max(box1['x'], box2['x'])
            y1 = max(box1['y'], box2['y'])
            x2 = min(box1['x'] + box1['width'], box2['x'] + box2['width'])
            y2 = min(box1['y'] + box1['height'], box2['y'] + box2['height'])
            
            if x2 <= x1 or y2 <= y1:
                return 0.0
            
            intersection = (x2 - x1) * (y2 - y1)
            area1 = box1['width'] * box1['height']
            area2 = box2['width'] * box2['height']
            union = area1 + area2 - intersection
            
            return intersection / union if union > 0 else 0.0
        
        # Calculate precision, recall, F1
        iou_threshold = 0.5
        true_positives = 0
        false_positives = 0
        false_negatives = 0
        
        for pred in predictions:
            best_iou = 0
            best_match = None
            
            for gt in ground_truth:
                iou = calculate_iou(pred, gt)
                if iou > best_iou:
                    best_iou = iou
                    best_match = gt
            
            if best_iou >= iou_threshold:
                true_positives += 1
                ground_truth.remove(best_match)
            else:
                false_positives += 1
        
        false_negatives = len(ground_truth)
        
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        return {
            'true_positives': true_positives,
            'false_positives': false_positives,
            'false_negatives': false_negatives,
            'precision': precision,
            'recall': recall,
            'f1_score': f1_score
        }
        
    except Exception as e:
        logger.error(f"Error calculating model metrics: {str(e)}")
        return {
            'precision': 0,
            'recall': 0,
            'f1_score': 0
        }