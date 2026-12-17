# EchoMateLite

EchoMateLite is a lightweight social networking application built with Django. Users can create profiles, publish text and media posts, follow other users, browse global or personalized feeds, and like posts without reloading the page.

## Project Report

### Purpose

The project demonstrates a full-stack Django application with authentication, relational data models, media upload validation, paginated feeds, user-to-user relationships, and a PostgreSQL-backed Docker deployment option.

### Features

- Account registration, login, and logout using Django authentication.
- Automatically created user profiles with display name, biography, location, and avatar.
- Text posts up to 280 characters, uploaded images/videos, and external media URLs.
- Upload validation: profile images up to 5 MB; post media up to 10 MB; image format and pixel-count checks.
- Direct image/video URL previews and YouTube embeds for supported YouTube URL formats.
- Global and Following feeds, ordered newest first, five posts per page.
- Follow/unfollow controls on posts from other users.
- Like/unlike actions updated asynchronously, without a full page refresh; regular form submission remains as a fallback.
- Post deletion restricted to the post author.
- Dark/light theme preference stored in the browser.
- Responsive shared navigation with a slide-out sidebar.

## Technology Stack

| Area | Technology |
| --- | --- |
| Language | Python 3.12 in the Docker image |
| Web framework | Django 5.x |
| Database for Docker/deployment | PostgreSQL 16 |
| Local development database fallback | SQLite when `DB_HOST` is not set |
| ORM and migrations | Django ORM and Django migrations |
| Image validation | Pillow |
| Production application server | Gunicorn |
| Static asset serving | WhiteNoise |
| Frontend | Django templates, HTML, Tailwind CSS CDN, and JavaScript |
| Containerization | Docker and Docker Compose |

Dependencies and supported version ranges are listed in `requirements.txt`.

## Project Structure

```text
config/
  settings.py       Django settings, database selection, static and media paths
  urls.py           Root URL configuration and admin route
  asgi.py           ASGI application entry point
  wsgi.py           WSGI application entry point used by Gunicorn
core/
  admin.py          Django admin registrations for profiles and posts
  apps.py           Django application configuration
  forms.py          Signup, profile, and post forms with validation
  models.py         Profile and Post data models and YouTube URL parsing
  urls.py           Application route table
  views.py          Request handling and feed/business logic
  migrations/       Database schema history
  tests.py          Tests for media, YouTube, follows, and likes
templates/core/
  base.html         Shared layout, theme control, and slide-out navigation
  feed.html         Post composer, feed, previews, likes, and pagination
  login.html        Login page
  profile.html      Profile editor and profile posts
  signup.html       Registration page
Dockerfile          Django/Gunicorn application image
docker-compose.yml  Django app and PostgreSQL services with persistent volumes
.env.example       Example environment variables for Docker Compose
```

### Module Responsibilities

| Module | Responsibility |
| --- | --- |
| `config/settings.py` | Loads environment settings, selects PostgreSQL when `DB_HOST` exists, otherwise uses local SQLite, configures authentication, templates, static files, and media paths. |
| `config/urls.py` | Mounts the Django admin and includes `core.urls`; local media URLs are served by Django only when debug mode is enabled. |
| `core/models.py` | Defines `Profile` and `Post`; creates profiles for new users; provides post media helpers and validates YouTube hosts/video IDs when forming embed URLs. |
| `core/forms.py` | Defines signup/profile/post forms; validates required post content, upload limits/types, image readability, and HTTP/HTTPS media URLs. |
| `core/views.py` | Implements signup, feed filtering, post creation, follows, likes, author-only deletion, and profile editing. |
| `core/urls.py` | Maps named URLs to application views and Django's login/logout views. |
| `core/admin.py` | Makes profiles and posts manageable through Django admin. |
| `core/tests.py` | Exercises important media validation and social interaction behavior. |
| `templates/core/` | Implements the browser UI using Django template rendering, Tailwind classes, and small JavaScript interactions. |

### Important Functions

- `get_youtube_embed_url(url)` in `core/models.py`: checks the URL scheme and recognized YouTube hostname, extracts a valid video ID, and returns a privacy-enhanced embed URL.
- `create_or_save_user_profile(...)` in `core/models.py`: creates a profile when a Django user is created and saves the profile when its user is saved.
- `detect_media_type(file_obj, url_str)` in `core/views.py`: determines whether a post has no media, image media, or video media.
- `signup_view(request)` in `core/views.py`: validates and saves registration, logs the new user in, and redirects to the feed.
- `feed_view(request)` in `core/views.py`: handles post submissions, chooses global or following feed data, and paginates it.
- `toggle_follow_view(request, user_id)` in `core/views.py`: adds or removes a follow relationship and redirects to the current feed mode.
- `toggle_like_view(request, post_id)` in `core/views.py`: toggles a like and returns JSON for AJAX requests or a redirect for standard form requests.
- `delete_post_view(request, post_id)` in `core/views.py`: deletes a post only when the signed-in user owns it.
- `profile_view(request)` in `core/views.py`: validates and saves profile changes and avatar uploads.
- `ProfileForm.clean_avatar()` and `PostForm.clean_media_file()`, `clean_media_url()`, and `clean()` in `core/forms.py`: enforce upload, URL, and post-content rules.
- `Post.active_media_src` and `Post.youtube_embed_url` in `core/models.py`: expose the selected media source and normalized YouTube embed URL to templates.
- `toggleTheme()`, `setSidebarOpen()`, `showMediaUrlPreview()`, and `getYoutubeEmbedUrl()` in the templates: implement theme persistence, accessible drawer behavior, and client-side media previews.

## Data Model

### Django User

The built-in `django.contrib.auth.models.User` stores the username, email, password hash, and authentication state. Django's `UserCreationForm` applies password validation and hashing.

### Profile

Each user has one `Profile` through a one-to-one relationship. It stores display name, bio, location, and avatar. A many-to-many relationship from a profile to users stores who that profile follows. A `post_save` signal creates a profile when a user is created.

### Post

Each post belongs to one author and can contain text, an uploaded media file, or an external media URL. The model stores a media type, creation time, and a many-to-many set of users who liked the post. Its default ordering is newest first.

## Main Application Logic

### Registration and Profiles

`signup_view` validates `SignUpForm`, saves the Django user, and logs the new user in. The user-created signal creates the corresponding profile. `profile_view` binds `ProfileForm` to the current user's profile and saves edited fields or an uploaded avatar.

### Post Creation and Media

The feed accepts multipart form submissions. `PostForm` rejects empty posts, requests that submit both a file and URL, non-HTTP(S) URLs, oversized files, unsupported extensions, and invalid or oversized images. Supported uploaded image formats are JPG/JPEG, PNG, GIF, and WebP; supported video extensions are MP4, WebM, and MOV.

After validation, `detect_media_type` identifies video uploads from their content type or extension, recognizes supported YouTube links, and identifies direct video URLs by extension. Other valid media URLs are treated as images. The browser previews selected files and pasted links before submission.

YouTube links are accepted only from recognized YouTube hostnames and only when a valid 11-character video ID is found. They are normalized to a `youtube-nocookie.com` embed URL for the preview and feed player.

### Global and Following Feeds

`feed_view` defaults to the global feed. When the query parameter is `feed=following`, it filters posts to authors followed by the current user's profile. Posts are ordered newest first and paginated at five per page. `select_related` and `prefetch_related` reduce repeated database lookups for author profiles and likes.

### Follows, Likes, and Deletion

The follow endpoint accepts POST requests and adds or removes the selected user from the current user's `Profile.following` relation. Users cannot follow themselves.

The like endpoint accepts POST requests. Requests marked as AJAX receive JSON containing the updated liked state and total like count; ordinary form submissions receive a redirect. The feed JavaScript uses `fetch` to update the button state and count without reloading the page.

Post deletion is scoped by both post ID and the current user as author, preventing users from deleting another user's post through the normal application route.

### Theme and Navigation

The shared base template contains the brand, sidebar, and theme control. JavaScript saves the selected theme in `localStorage`; the slide-out sidebar contains feed/profile navigation and logout for authenticated users.

## URL Routes

| URL | Method | Purpose | Access |
| --- | --- | --- | --- |
| `/` | GET, POST | View global/following feed and create a post | Login required |
| `/signup/` | GET, POST | Register an account | Logged-out users |
| `/login/` | GET, POST | Sign in | Django authentication |
| `/logout/` | POST | Sign out | Authenticated users |
| `/profile/` | GET, POST | View and edit the current profile | Login required |
| `/user/<user_id>/follow/` | POST | Follow or unfollow a user | Login required |
| `/post/<post_id>/like/` | POST | Toggle a like; AJAX requests receive JSON | Login required |
| `/post/<post_id>/delete/` | POST | Delete the current user's post | Login required; author only |
| `/admin/` | GET | Django administration | Staff/superuser account |

## Database and Storage

The Docker Compose configuration runs PostgreSQL 16. Django connects to it using `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`. When `DB_HOST` is unset, Django uses the root-level `db.sqlite3` file for convenient local development.

The Compose file persists PostgreSQL data in the `postgres_data` named volume and uploaded media in the `media_data` named volume mounted at `/app/media`. Local development stores uploads under the project `media/` directory. Do not use `docker compose down -v` unless you intend to delete these volumes and their data.

Static files are collected to `staticfiles/` and served by WhiteNoise. Uploaded media is not served by WhiteNoise. In the current configuration Django serves media URLs only with debug enabled; production deployments need a media-serving web server or object storage such as S3. A Docker volume preserves uploaded files on the Docker host, but is not shared durable storage across replaced EC2 instances.

## Local Development

### Windows PowerShell

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
$env:DJANGO_DEBUG = "True"
python manage.py runserver
```

By default, this uses SQLite because `DB_HOST` is not set. Debug mode is enabled for local media serving. Open `http://127.0.0.1:8000/`.

### macOS/Linux

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
export DJANGO_DEBUG=True
python manage.py runserver
```

## Docker: Django and PostgreSQL

1. Copy `.env.example` to `.env` and replace the example database password and Django secret key with strong values.

	```powershell
	Copy-Item .env.example .env
	```

2. Build and start the application and database:

	```powershell
	docker compose up --build
	```

	The application container runs migrations and collects static files before starting Gunicorn. The app is available at `http://localhost:8000/` by default.

3. Create an administrator account:

	```powershell
	docker compose exec app python manage.py createsuperuser
	```

4. Stop containers without removing persistent volumes:

	```powershell
	docker compose down
	```

Set `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, and `APP_PORT` in `.env` as needed for a deployment. Never commit `.env` or use the example secret values in production.

## Tests

Run the app tests with:

```powershell
python manage.py test core
```

The suite covers post media validation, YouTube URL parsing and rendering, follow/unfollow behavior, following-feed filtering, and AJAX/standard like behavior.

## Production Considerations

- Use PostgreSQL and a strong secret key supplied through a secret manager or environment variables.
- Keep `DJANGO_DEBUG=False` and set allowed hosts and trusted CSRF origins to the deployed domains.
- Use S3 or equivalent object storage for durable uploaded media in a multi-instance deployment.
- Configure HTTPS, database backups, monitoring, and restricted network access to PostgreSQL.
- The Django development server is for local use only; the Docker image runs Gunicorn.
