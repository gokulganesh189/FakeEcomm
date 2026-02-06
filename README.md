# Fake Ecomm App
This application stores Product details and retrive them from cache and db

## Tech Stack

- Python 3.10+
- Django
- Django REST Framework (DRF)
- Simple JWT (Authentication)
- PostgreSQL / SQLite (for local testing)
- cryptography (Fernet encryption)

## Setup Instructions
- python3 -m venv env
- cd env
- pip install --upgrade pip
- pip install -r requirements.txt

### Clone Repository / Unzip Project

```bash
git clone https://github.com/gokulganesh189/FakeEcomm.git
cd Ecomm
```
# commands to setup server
- python manage.py makemigrations
- python manage.py migrate
- python manage.py createsuperuser
- python manage.py runserver


