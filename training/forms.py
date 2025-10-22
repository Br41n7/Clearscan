from django import forms
from django.contrib.auth import get_user_model
from .models import Dataset, TrainingJob, TrainingTemplate
from scanner.models import AIModel

User = get_user_model()


class DatasetForm(forms.ModelForm):
    """Form for creating/editing datasets"""
    
    class Meta:
        model = Dataset
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class DatasetUploadForm(forms.Form):
    """Form for uploading dataset files"""
    
    images_file = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control'}),
        help_text="Upload images (ZIP file or multiple images)"
    )
    
    labels_file = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control'}),
        help_text="Upload label files in YOLO format (ZIP file)"
    )
    
    def clean_images_file(self):
        """Validate images file"""
        file = self.cleaned_data.get('images_file')
        if file:
            # Check file extension
            allowed_extensions = ['.zip', '.jpg', '.jpeg', '.png', '.bmp']
            file_extension = os.path.splitext(file.name)[1].lower()
            if file_extension not in allowed_extensions:
                raise forms.ValidationError(
                    f'Invalid file format. Allowed formats: {", ".join(allowed_extensions)}'
                )
            
            # Check file size (max 1GB)
            if file.size > 1024 * 1024 * 1024:
                raise forms.ValidationError('File size cannot exceed 1GB')
        
        return file


class TrainingJobForm(forms.ModelForm):
    """Form for creating training jobs"""
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if user:
            # Filter datasets to user's datasets only
            self.fields['dataset'].queryset = Dataset.objects.filter(
                created_by=user, 
                is_ready=True
            )
            
            # Filter models to models user has access to
            if user.user_type == 'admin':
                self.fields['model'].queryset = AIModel.objects.all()
            else:
                self.fields['model'].queryset = AIModel.objects.filter(is_active=True)
    
    class Meta:
        model = TrainingJob
        fields = [
            'name', 'description', 'model', 'dataset',
            'epochs', 'batch_size', 'learning_rate', 'image_size',
            'confidence_threshold', 'iou_threshold', 'enable_augmentation'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'model': forms.Select(attrs={'class': 'form-control'}),
            'dataset': forms.Select(attrs={'class': 'form-control'}),
            'epochs': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '1000'}),
            'batch_size': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '64'}),
            'learning_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'image_size': forms.NumberInput(attrs={'class': 'form-control', 'min': '320', 'max': '1024'}),
            'confidence_threshold': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.1', 'max': '1.0'}),
            'iou_threshold': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.1', 'max': '1.0'}),
            'enable_augmentation': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class TrainingTemplateForm(forms.ModelForm):
    """Form for creating training templates"""
    
    class Meta:
        model = TrainingTemplate
        fields = [
            'name', 'description', 'epochs', 'batch_size', 'learning_rate', 'image_size',
            'confidence_threshold', 'iou_threshold', 'enable_augmentation',
            'backbone', 'pretrained', 'freeze_backbone', 'optimizer', 'weight_decay',
            'momentum', 'lr_scheduler', 'warmup_epochs', 'validation_split',
            'save_best_only', 'early_stopping_patience'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'epochs': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '1000'}),
            'batch_size': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '64'}),
            'learning_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'image_size': forms.NumberInput(attrs={'class': 'form-control', 'min': '320', 'max': '1024'}),
            'confidence_threshold': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.1', 'max': '1.0'}),
            'iou_threshold': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.1', 'max': '1.0'}),
            'enable_augmentation': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'backbone': forms.Select(attrs={'class': 'form-control'}),
            'pretrained': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'freeze_backbone': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'optimizer': forms.Select(attrs={'class': 'form-control'}),
            'weight_decay': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'momentum': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '1.0'}),
            'lr_scheduler': forms.Select(attrs={'class': 'form-control'}),
            'warmup_epochs': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '10'}),
            'validation_split': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.1', 'max': '0.5'}),
            'save_best_only': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'early_stopping_patience': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '50'}),
        }


class TrainingScheduleForm(forms.ModelForm):
    """Form for scheduling training jobs"""
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if user:
            # Filter datasets to user's datasets only
            self.fields['dataset'].queryset = Dataset.objects.filter(
                created_by=user, 
                is_ready=True
            )
            
            # Filter models to models user has access to
            if user.user_type == 'admin':
                self.fields['model_template'].queryset = AIModel.objects.all()
            else:
                self.fields['model_template'].queryset = AIModel.objects.filter(is_active=True)
    
    class Meta:
        model = TrainingSchedule
        fields = [
            'name', 'description', 'schedule_type', 'schedule_interval', 'schedule_time',
            'model_template', 'dataset', 'default_epochs', 'default_batch_size', 'default_learning_rate'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'schedule_type': forms.Select(attrs={'class': 'form-control'}),
            'schedule_interval': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'schedule_time': forms.TimeInput(attrs={'class': 'form-control'}),
            'model_template': forms.Select(attrs={'class': 'form-control'}),
            'dataset': forms.Select(attrs={'class': 'form-control'}),
            'default_epochs': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '1000'}),
            'default_batch_size': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '64'}),
            'default_learning_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
        }


class JobFilterForm(forms.Form):
    """Form for filtering training jobs"""
    
    status = forms.ChoiceField(
        choices=[('', 'All Status')] + TrainingJob.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    model = forms.ModelChoiceField(
        queryset=AIModel.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    dataset = forms.ModelChoiceField(
        queryset=Dataset.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )


class EvaluationForm(forms.Form):
    """Form for model evaluation"""
    
    model = forms.ModelChoiceField(
        queryset=AIModel.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        required=True
    )
    
    dataset = forms.ModelChoiceField(
        queryset=Dataset.objects.filter(is_ready=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        required=True
    )
    
    confidence_threshold = forms.FloatField(
        initial=0.5,
        min_value=0.1,
        max_value=1.0,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        required=False
    )
    
    iou_threshold = forms.FloatField(
        initial=0.45,
        min_value=0.1,
        max_value=1.0,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        required=False
    )


class DatasetSplitForm(forms.Form):
    """Form for splitting datasets"""
    
    train_ratio = forms.FloatField(
        initial=0.7,
        min_value=0.5,
        max_value=0.9,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        help_text="Ratio for training set (0.5-0.9)"
    )
    
    val_ratio = forms.FloatField(
        initial=0.2,
        min_value=0.1,
        max_value=0.3,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        help_text="Ratio for validation set (0.1-0.3)"
    )
    
    shuffle = forms.BooleanField(
        initial=True,
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    random_seed = forms.IntegerField(
        initial=42,
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        required=False,
        help_text="Random seed for reproducible splits"
    )
    
    def clean(self):
        cleaned_data = super().clean()
        train_ratio = cleaned_data.get('train_ratio', 0.7)
        val_ratio = cleaned_data.get('val_ratio', 0.2)
        
        if train_ratio + val_ratio > 0.95:
            raise forms.ValidationError("Training and validation ratios must sum to less than 0.95")
        
        return cleaned_data


class ModelUploadForm(forms.ModelForm):
    """Form for uploading trained models"""
    
    class Meta:
        model = AIModel
        fields = ['name', 'version', 'model_file', 'config_file', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'version': forms.TextInput(attrs={'class': 'form-control'}),
            'model_file': forms.FileInput(attrs={'class': 'form-control'}),
            'config_file': forms.FileInput(attrs={'class': 'form-control', 'required': False}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4})
        }
    
    def clean_model_file(self):
        """Validate model file"""
        model_file = self.cleaned_data.get('model_file')
        if model_file:
            # Check file extension
            allowed_extensions = ['.pt', '.pth', '.onnx', '.h5', '.weights']
            file_extension = os.path.splitext(model_file.name)[1].lower()
            if file_extension not in allowed_extensions:
                raise forms.ValidationError(
                    f'Invalid file format. Allowed formats: {", ".join(allowed_extensions)}'
                )
            
            # Check file size (max 2GB)
            if model_file.size > 2 * 1024 * 1024 * 1024:
                raise forms.ValidationError('Model file size cannot exceed 2GB')
        
        return model_file