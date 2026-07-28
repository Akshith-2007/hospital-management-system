from django import forms

from .models import LabResult


class LabOrderForm(forms.Form):
    tests = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 5, 'placeholder': 'One test per line, e.g.\nCBC\nBlood Sugar (Fasting)\nChest X-Ray'}),
        label='Tests to order (one per line)',
    )


class LabResultForm(forms.ModelForm):
    class Meta:
        model = LabResult
        fields = ['result_text', 'result_file']
        widgets = {'result_text': forms.Textarea(attrs={'rows': 5})}
