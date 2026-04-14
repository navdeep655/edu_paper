import fitz
import pdfplumber
import os
import re
from PIL import Image
from pix2tex.cli import LatexOCR
from django.shortcuts import render
from django.conf import settings
from .forms import PDFUploadForm
from .models import Question, Options

# Initialize pix2tex model once
latex_model = LatexOCR()

def upload_pdf(request):
    form = PDFUploadForm()
    if request.method == 'POST':
        form = PDFUploadForm(request.POST, request.FILES)
        if form.is_valid():
            pdf_file = request.FILES['pdf_file']
            pdf_path = os.path.join(settings.MEDIA_ROOT, pdf_file.name)
            os.makedirs(settings.MEDIA_ROOT, exist_ok=True)

            with open(pdf_path, 'wb') as f:
                for chunk in pdf_file.chunks():
                    f.write(chunk)

            questions = extract_all(pdf_path)
            save_to_database(questions, request.user)

            return render(request, 'upload_success.html', {
                'questions': questions,
                'count': len(questions)
            })

    return render(request, 'upload_pdf.html', {'form': form})


def get_subject(q_num):
    """Detect subject based on question number"""
    q_num = int(q_num)
    if 1 <= q_num <= 25:
        return 'Physics'
    elif 26 <= q_num <= 50:
        return 'Chemistry'
    elif 51 <= q_num <= 75:
        return 'Mathematics'
    return 'General'


def get_question_type(q_num):
    """Detect question type based on number"""
    q_num = int(q_num)
    if q_num in range(21, 26) or \
       q_num in range(46, 51) or \
       q_num in range(71, 76):
        return 'solve'
    return 'mcq'


def extract_images_from_page(pdf_path, page_num, q_num):
    """Extract images from a specific page"""
    doc = fitz.open(pdf_path)
    page = doc[page_num]
    image_paths = []

    image_dir = os.path.join(
        settings.MEDIA_ROOT,
        'question_images'
    )
    os.makedirs(image_dir, exist_ok=True)

    for img_index, img in enumerate(page.get_images()):
        xref = img[0]
        base_image = doc.extract_image(xref)
        image_bytes = base_image["image"]
        image_ext = base_image["ext"]

        image_name = f"q{q_num}_p{page_num}_i{img_index}.{image_ext}"
        image_path = os.path.join(image_dir, image_name)

        with open(image_path, 'wb') as img_file:
            img_file.write(image_bytes)

        # Try to convert image to LaTeX using pix2tex
        try:
            pil_img = Image.open(image_path)
            latex = latex_model(pil_img)
            if latex and len(latex) > 3:
                image_paths.append({
                    'path': f'question_images/{image_name}',
                    'latex': f'$${latex}$$',
                    'type': 'equation'
                })
            else:
                image_paths.append({
                    'path': f'question_images/{image_name}',
                    'latex': None,
                    'type': 'diagram'
                })
        except:
            image_paths.append({
                'path': f'question_images/{image_name}',
                'latex': None,
                'type': 'diagram'
            })

    return image_paths


def extract_all(pdf_path):
    """Main extraction function"""
    questions = []
    seen_numbers = set()

    with pdfplumber.open(pdf_path) as pdf:
        full_text = ""
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                full_text += text + "\n"

    # Clean text
    full_text = re.sub(r'Pioneer Education.*?\n', '', full_text)
    full_text = re.sub(r'www\..*?\n', '', full_text)
    full_text = re.sub(r'Page \d+ of \d+.*?\n', '', full_text)

    # Split into question blocks
    pattern = re.compile(r'(?<!\d)(\d{1,2})\.\s+(?!\d)')
    matches = list(pattern.finditer(full_text))

    for i, match in enumerate(matches):
        q_num = int(match.group(1))

        # Skip invalid numbers
        if q_num < 1 or q_num > 75:
            continue

        # Skip duplicates - keep first occurrence
        if q_num in seen_numbers:
            continue
        seen_numbers.add(q_num)

        # Get block text
        start = match.start()
        end = matches[i+1].start() \
            if i+1 < len(matches) else len(full_text)
        block = full_text[start:end].strip()

        # Remove question number prefix
        block = re.sub(r'^\d{1,2}\.\s+', '', block)

        # Extract options
        options = extract_options(block)

        # Clean question text
        q_text = clean_question_text(block)

        # Skip if too short
        if len(q_text) < 15:
            continue

        subject = get_subject(q_num)
        q_type = get_question_type(q_num)

        questions.append({
            'number': q_num,
            'text': q_text,
            'subject': subject,
            'type': q_type,
            'options': options,
            'images': []
        })

    # Sort by question number
    questions.sort(key=lambda x: x['number'])

    # Extract images page by page
    doc = fitz.open(pdf_path)
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()

        # Find which questions are on this page
        q_nums_on_page = re.findall(
            r'(?<!\d)(\d{1,2})\.\s+', text
        )

        for q_num_str in q_nums_on_page:
            q_num = int(q_num_str)
            images = extract_images_from_page(
                pdf_path, page_num, q_num
            )

            # Add images to matching question
            for q in questions:
                if q['number'] == q_num:
                    q['images'].extend(images)
                    break

    return questions


def extract_options(block):
    """Extract A B C D options"""
    options = {}
    labels = ['A', 'B', 'C', 'D']
    patterns = [
        r'\(a\)\s*(.*?)(?=\(b\)|\Z)',
        r'\(b\)\s*(.*?)(?=\(c\)|\Z)',
        r'\(c\)\s*(.*?)(?=\(d\)|\Z)',
        r'\(d\)\s*(.*?)(?=\n\d+\.|\Z)',
    ]

    for i, pattern in enumerate(patterns):
        match = re.search(
            pattern, block,
            re.DOTALL | re.IGNORECASE
        )
        if match:
            text = match.group(1).strip()
            text = re.sub(r'\s+', ' ', text)
            options[labels[i]] = text[:300]

    return options


def clean_question_text(block):
    """Remove options from question"""
    cleaned = re.split(
        r'\(a\)', block,
        flags=re.IGNORECASE
    )[0]
    cleaned = cleaned.strip()
    cleaned = re.sub(r'\s+', ' ', cleaned)
    return cleaned


def save_to_database(questions, user):
    """Save extracted questions to database"""
    for q_data in questions:
        # Check if question already exists
        if Question.objects.filter(
            question_number=q_data['number']
        ).exists():
            continue

        # Create question
        question = Question.objects.create(
            question_number=q_data['number'],
            question_text=q_data['text'],
            subject=q_data['subject'],
            question_type=q_data['type'],
            difficulty='medium',
            marks=4,
            correct_answer='A',
            created_by=user if user.is_authenticated else None
        )

        # Save options
        for label, text in q_data['options'].items():
            Options.objects.create(
                question=question,
                option_label=label,
                option_text=text
            )

        print(f"✓ Saved Q{q_data['number']} - {q_data['subject']}")