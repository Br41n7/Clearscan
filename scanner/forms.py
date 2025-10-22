from django import forms
from .models import ScanResult, Annotation, AIModel


class ScanForm(forms.ModelForm):
    """Form for uploading scan images"""
    
    class Meta:
        model = ScanResult
        fields = ['original_image', 'confidence_threshold']
        widgets = {
            'original_image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                'required': True
            }),
            'confidence_threshold': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0.1',
                'max': '1.0',
                'step': '0.05',
                'value': '0.5'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['confidence_threshold'].label = 'Confidence Threshold (0.1 - 1.0)'
        self.fields['original_image'].label = 'Upload Radiography Image'
        self.fields['original_image'].help_text = 'Supported formats: JPG, PNG, DICOM (converted)'


class AnnotationForm(forms.ModelForm):
    """Form for creating annotations"""
    
    class Meta:
        model = Annotation
        fields = ['image', 'scan_result', 'notes']
        widgets = {
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'scan_result': forms.Select(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Add any notes about this annotation...'
            })
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            # Filter scan results to user's scans only
            self.fields['scan_result'].queryset = ScanResult.objects.filter(
                user=user, 
                status='completed'
            )


class ModelUploadForm(forms.ModelForm):
    """Form for uploading AI models"""
    
    class Meta:
        model = AIModel
        fields = ['name', 'version', 'model_file', 'config_file', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'version': forms.TextInput(attrs={'class': 'form-control'}),
            'model_file': forms.FileInput(attrs={'class': 'form-control'}),
            'config_file': forms.FileInput(attrs={
                'class': 'form-control',
                'required': False
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4
            })
        }
    
    def clean_model_file(self):
        """Validate model file"""
        model_file = self.cleaned_data.get('model_file')
        if model_file:
            # Check file extension
            allowed_extensions = ['.pt', '.pth', '.onnx', '.h5']
            file_extension = os.path.splitext(model_file.name)[1].lower()
            if file_extension not in allowed_extensions:
                raise forms.ValidationError(
                    f'Invalid file format. Allowed formats: {", ".join(allowed_extensions)}'
                )
            
            # Check file size (max 500MB)
            if model_file.size > 500 * 1024 * 1024:
                raise forms.ValidationError('Model file size cannot exceed 500MB')
        
        return model_file


class ScanFilterForm(forms.Form):
    """Form for filtering scan results"""
    
    status = forms.ChoiceField(
        choices=[('', 'All Status')] + ScanResult.SCAN_STATUS,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    instrument_type = forms.ChoiceField(
        choices=[('', 'All Instruments')] + Detection.INSTRUMENT_TYPES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )


class BulkAnnotationForm(forms.Form):
    """Form for bulk annotation operations"""
    
    action = forms.ChoiceField(
        choices=[
            ('verify', 'Verify Annotations'),
            ('delete', 'Delete Annotations'),
            ('export', 'Export Annotations')
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    annotation_ids = forms.CharField(
        widget=forms.HiddenInput()
    )
    
    def clean_annotation_ids(self):
        """Parse annotation IDs"""
        ids_str = self.cleaned_data.get('annotation_ids')
        if ids_str:
            try:
                return [int(id.strip()) for id in ids_str.split(',') if id.strip()]
            except ValueError:
                raise forms.ValidationError('Invalid annotation IDs')
        return []


class TrainingParametersForm(forms.Form):
    """Form for training parameters"""
    
    epochs = forms.IntegerField(
        min_value=1,
        max_value=1000,
        initial=100,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    batch_size = forms.IntegerField(
        min_value=1,
        max_value=64,
        initial=16,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    learning_rate = forms.FloatField(
        min_value=0.0001,
        max_value=0.1,
        initial=0.001,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.0001'
        })
    )
    
    image_size = forms.ChoiceField(
        choices=[
            ('320', '320x320'),
            ('416', '416x416'),
            ('512', '512x512'),
            ('640', '640x640'),
        ],
        initial='640',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    augment_data = forms.BooleanField(
        initial=True,
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )