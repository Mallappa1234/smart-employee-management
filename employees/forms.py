
from django import forms
from .models import EmployeeDocument


class EmployeeDocumentForm(forms.ModelForm):

    class Meta:
        model = EmployeeDocument

        fields = [
            'document_type',
            'document_file',
            'description',
            'expiry_date',
        ]

        widgets = {
            'document_type': forms.Select(
                attrs={'class': 'form-select'}
            ),

            'document_file': forms.ClearableFileInput(
                attrs={'class': 'form-control'}
            ),

            'description': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Enter document description'
                }
            ),

            'expiry_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date'
                }
            ),
        }


class RenewalDocumentForm(forms.ModelForm):

    class Meta:
        model = EmployeeDocument

        fields = [
            'document_file',
            'description',
            'expiry_date',
        ]

        widgets = {
            'document_file': forms.ClearableFileInput(
                attrs={'class': 'form-control'}
            ),

            'description': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Enter renewal description'
                }
            ),

            'expiry_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date'
                }
            ),
        }
