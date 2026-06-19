#!/bin/sh

python manage.py migrate

python manage.py shell << EOF
from django.contrib.auth import get_user_model

User = get_user_model()

email = "admin@gmail.com"

if not User.objects.filter(email=email).exists():
    User.objects.create_superuser(
        email=email,
        password="Pass123456789"
    )
    print("Superuser created")
else:
    print("Superuser already exists")
EOF

python manage.py runserver 0.0.0.0:8000