import torch
from PIL import Image
import os

# Load model once
model = torch.hub.load('ultralytics/yolov5', 'custom', path='models/rsi.pt')

def detect_rsi(image_path):
    results = model(image_path)
    results.render()  # Annotate image in-place
    result_image_path = image_path.replace("xray_uploads", "static/results")

    # Save annotated result
    Image.fromarray(results.ims[0]).save(result_image_path)
    return os.path.basename(result_image_path)
