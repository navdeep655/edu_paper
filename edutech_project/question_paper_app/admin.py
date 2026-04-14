from django.contrib import admin
from django.contrib import admin
from .models import Question, Options, Quiz

admin.site.register(Question)
admin.site.register(Options)
admin.site.register(Quiz)
