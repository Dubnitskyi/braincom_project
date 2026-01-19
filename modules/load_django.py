import sys
import os
import django

project_path = os.path.join(os.path.dirname(__file__), '..')
sys.path.append(project_path)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'braincom_project.settings')
django.setup()