from django import forms

from .models import SiteSettings, GalleryImage


class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = '__all__'
        widgets = {
            'about_text': forms.Textarea(attrs={'rows': 3}),
            'opening_hours': forms.TextInput(attrs={'placeholder': 'e.g. Mon - Sat: 9:00 AM - 8:00 PM'}),
            'address': forms.TextInput(attrs={'placeholder': 'Shop no., street, area, city, state - PIN'}),
            'phone': forms.TextInput(attrs={'placeholder': '+91 98xxx xxxxx'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            is_file = isinstance(field.widget, forms.ClearableFileInput)
            field.widget.attrs.setdefault('class', 'form-control-file' if is_file else 'form-control')
            if is_file:
                field.widget.attrs.setdefault('accept', 'image/*')


class GalleryImageForm(forms.ModelForm):
    class Meta:
        model = GalleryImage
        fields = ['image', 'caption', 'order']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image'].widget.attrs.update({'class': 'form-control-file', 'accept': 'image/*'})
        self.fields['caption'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Optional, e.g. Bruno after his bath'})
        self.fields['order'].widget.attrs.update({'class': 'form-control', 'style': 'max-width:120px'})
