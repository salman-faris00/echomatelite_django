# EchoMateLite (Django Edition)

A lightweight social media web application built with Django, featuring user authentication, profile customization with avatar uploads, text & photo/video posts, likes, and a paginated reverse-chronological global feed.

## Features
- **User Authentication**: Sign up (`username`, `email`, `password`), Sign in, and Logout with secure password hashing.
- **Profile Management**: Edit display name, bio, location, and upload a profile picture.
- **Text & Media Posts**: Create posts (up to 280 characters) with uploaded photos/videos or external media URLs.
- **Interactive Feed**: Reverse-chronological feed (`5 posts per page`) with Likes, post deletion for authors, and Dark/Light theme toggle.

---

## Setup & Installation Instructions

### 1. Extract the ZIP archive
```bash
unzip echomatelite_django.zip
cd echomatelite_django
```

### 2. Create and activate a virtual environment
**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows (Command Prompt / PowerShell):**
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Apply database migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. (Optional) Create an admin superuser
```bash
python manage.py createsuperuser
```

### 6. Run the development server
```bash
python manage.py runserver
```

Open **http://127.0.0.1:8000/** in your browser, create an account, customize your profile, and start posting!
