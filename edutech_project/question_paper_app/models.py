from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator

class Question(models.Model):
    ANSWER_CHOICES = [
        ('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D'),
    ]
    QUESTION_TYPE_CHOICES = [
        ('mcq', 'Multiple Choice'),
        ('descriptive', 'Descriptive'),
        ('solve', 'Solve')
    ]
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    question_text = models.TextField(
        help_text='Supports LaTeX equations wrapped in $..$ or $$..$$'
    )
    question_type = models.CharField(
        max_length=25,
        choices=QUESTION_TYPE_CHOICES,
        default='mcq'
    )
    question_number = models.IntegerField(blank=True, null=True)
    marks = models.IntegerField(
        blank=True, null=True,
        validators=[MinValueValidator(1)]
    )
    correct_answer = models.CharField(
        max_length=1,
        choices=ANSWER_CHOICES
    )
    difficulty = models.CharField(
        max_length=10,
        choices=DIFFICULTY_CHOICES,
        default='medium'
    )
    words_count = models.IntegerField(blank=True, null=True)
    image = models.ImageField(
        upload_to='question_images/',
        blank=True, null=True
    )
    time_limit = models.IntegerField(blank=True, null=True)
    subject = models.CharField(max_length=100, blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='created_questions'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Question'
        verbose_name_plural = 'Questions'

    def __str__(self):
        return f"Question {self.id} - {self.question_text[:50]}"


class Options(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options'
    )
    option_label = models.CharField(max_length=1)
    option_text = models.TextField(
        help_text='Supports LaTeX equations wrapped in $..$ or $$..$$'
    )

    class Meta:
        ordering = ['option_label']
        verbose_name = 'Option'
        verbose_name_plural = 'Options'

    def __str__(self):
        return f"Option {self.option_label} for Question {self.question.id}"


class Quiz(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    questions = models.ManyToManyField(Question, related_name='quizzes')
    duration = models.IntegerField(help_text='Total duration in minutes')
    total_marks = models.IntegerField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_quizzes'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
