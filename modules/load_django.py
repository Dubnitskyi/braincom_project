import sys
import os
import django

# Додаємо шлях до проекту Django
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'braincom_project.settings')
django.setup()