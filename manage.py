#!/usr/bin/env python
import os
import sys
from pathlib import Path

def main():
    """Run administrative tasks."""
    # Ensure local virtual environment site-packages is in sys.path
    base_dir = Path(__file__).resolve().parent
    venv_site_packages = base_dir / 'venv' / 'Lib' / 'site-packages'
    if venv_site_packages.exists() and str(venv_site_packages) not in sys.path:
        sys.path.insert(0, str(venv_site_packages))

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kidvive_school.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)

if __name__ == '__main__':
    main()

