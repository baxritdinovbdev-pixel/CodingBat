# CodingBat — Python Practice Platform

A full-stack web application for practicing Python programming problems, built with Django. Users can solve coding challenges across multiple categories, track their progress, and verify solutions against automated test cases.

## Features

- **Email registration** with OTP verification via Gmail SMTP
- **Google OAuth** login via django-allauth
- **Code editor** with tab indentation and auto-indent on Enter
- **Automated test runner** that executes and validates user solutions
- **Progress tracking** per category with visual progress bars
- **Admin dashboard** for managing categories, problems, and test cases
- **Dark terminal-themed UI** consistent across all pages

## Tech Stack

- **Backend:** Django 6, PostgreSQL, Redis
- **Auth:** django-allauth (email + Google OAuth)
- **Frontend:** Vanilla HTML/CSS/JS with JetBrains Mono font
- **Session/OTP storage:** Redis

## Getting Started

### Prerequisites

- Python 3.12+
- PostgreSQL
- Redis

### Installation

**1. Clone the repo**
```bash
git clone https://github.com/your-username/CodingBat.git
cd CodingBat
```

**2. Create and activate a virtual environment**
```bash
python -m venv .venv
source .venv/bin/activate
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Set up environment variables**

Copy the example env file and fill in your values:
```bash
cp .env.example .env
```

Edit `.env`:
```env
SECRET_KEY=your_django_secret_key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=codingbat
DB_USER=postgres
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432

GMAIL_SENDER_EMAIL=your_email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password

GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
```

**5. Apply migrations**
```bash
python manage.py migrate
```

**6. Create a superuser**
```bash
python manage.py createsuperuser
```

**7. Seed the database with sample problems**
```bash
python manage.py shell
```
Then paste the contents of `seed_data.py` (included in the repo).

**8. Run the development server**
```bash
python manage.py runserver
```

Visit `http://localhost:8000`

### Google OAuth Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create an OAuth 2.0 Client ID
3. Add `http://localhost:8000/accounts/google/login/callback/` to authorized redirect URIs
4. Copy the client ID and secret into your `.env`
5. In Django admin (`/admin/`):
   - Under **Sites**, change `example.com` to `localhost:8000`
   - Under **Social Applications**, add a Google entry and attach it to the site

### Gmail App Password

1. Enable 2-Step Verification on your Google account
2. Go to [myaccount.google.com](https://myaccount.google.com) → Security → App passwords
3. Generate a new app password and paste it into `.env` as `GMAIL_APP_PASSWORD`

## Project Structure

```
CodingBat/
├── apps/
│   ├── models.py          # User, Category, Problem, Testcase, Solution, UserProblemStatus
│   ├── views.py           # All views including auth, admin, and user flows
│   └── urls.py            # URL patterns
├── CodingBat/
│   ├── settings.py        # Django settings (reads from .env)
│   └── urls.py            # Root URL config
├── templates/
│   ├── landing.html
│   ├── login.html
│   ├── register.html
│   ├── verify_email.html
│   └── account/
│       └── account.html   # Categories, problem list, and code editor
├── .env.example
├── manage.py
└── requirements.txt
```

## Environment Variables

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `True` for development, `False` for production |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hosts |
| `DB_NAME` | PostgreSQL database name |
| `DB_USER` | PostgreSQL user |
| `DB_PASSWORD` | PostgreSQL password |
| `DB_HOST` | Database host |
| `DB_PORT` | Database port |
| `GMAIL_SENDER_EMAIL` | Gmail address used to send OTP emails |
| `GMAIL_APP_PASSWORD` | Gmail app password (16 chars, no spaces) |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret |

## Security Notes

- Never commit `.env` to version control
- Rotate any credentials that were previously exposed in source code
- The code execution engine uses plain `exec()` — suitable for development only. Add a sandbox before deploying to production with real users.

## License

MIT