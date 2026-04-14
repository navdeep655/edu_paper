from django import forms

class PDFUploadForm(forms.Form):
    pdf_file = forms.FileField(
        label='Upload PDF',
        help_text='Upload a PDF file containing questions'
    )