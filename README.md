# Daanan – Kilalanin bago tawirin

Daanan is a web-based accessibility platform designed to help users discover and evaluate places based on accessibility information. Users can explore shared places, view accessibility details, and contribute information to help others make more informed decisions before visiting a location.

## Features

- User registration and authentication
- User dashboard
- Place discovery and browsing
- Place submission and management
- Accessibility features and ratings
- User profile management
- Role-based administrative permissions

## Technology Stack

- **Backend:** Python, Django
- **Database:** PostgreSQL
- **Frontend:** Django Templates, HTML, CSS
- **Static Files:** WhiteNoise
- **Production Server:** Gunicorn
- **Database Hosting:** Supabase PostgreSQL

## Requirements

- Python (use a version supported by the project's dependencies)
- pip
- PostgreSQL database
- Git

## Local Development Setup

### 1. Clone the Repository

```bash
git clone https://github.com/JunwelConson/Daanan-Conson-Junwel-G05.git
cd Daanan-Conson-Junwel-G05
```

### 2. Create and Activate a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a local `.env` file from the example:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux/macOS:**

```bash
cp .env.example .env
```

Open `.env` and configure the required values. Provide your own Django secret key and PostgreSQL connection details.

### 5. Apply Database Migrations

```bash
python manage.py migrate
```

### 6. Start the Development Server

```bash
python manage.py runserver
```

### 7. Open the Application

Visit:

http://127.0.0.1:8000/

## Environment Variables

The application uses environment variables to configure Django and its PostgreSQL database connection.

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | Enables or disables Django debug mode |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hostnames |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated list of trusted origins |
| `DB_NAME` | PostgreSQL database name |
| `DB_USER` | PostgreSQL username |
| `DB_PASSWORD` | PostgreSQL password |
| `DB_HOST` | PostgreSQL server hostname |
| `DB_PORT` | PostgreSQL port, usually 5432 |

Never commit your actual `.env` file or expose production credentials in source code.

## Production Deployment

Daanan is configured for deployment using a hosted PostgreSQL database and a production WSGI server.

### Production Requirements

Configure the following environment variables in your hosting provider:

- `SECRET_KEY`: A secure production Django secret key.
- `DEBUG=False`: Disables debug mode.
- `ALLOWED_HOSTS`: Your deployed application's hostname.
- `CSRF_TRUSTED_ORIGINS`: Your application's HTTPS origin.
- `DB_NAME`: Hosted PostgreSQL database name.
- `DB_USER`: Database username.
- `DB_PASSWORD`: Database password.
- `DB_HOST`: Database hostname.
- `DB_PORT`: Database port.

### Build and Start Commands

Install project dependencies:

```bash
pip install -r requirements.txt
```

Collect static files:

```bash
python manage.py collectstatic --noinput
```

Apply database migrations:

```bash
python manage.py migrate
```

Start the production application using Gunicorn:

```bash
gunicorn Daanan.wsgi:application
```

### Static Files and HTTPS

WhiteNoise is configured to serve collected static files in production.

The application also enables production security settings when `DEBUG=False`, including:

- HTTPS redirection
- Secure session cookies
- Secure CSRF cookies
- HTTP Strict Transport Security (HSTS)

Make sure your hosting provider supports HTTPS and forwards the original request protocol correctly.

## Testing

Run the automated test suite:

```bash
python manage.py test
```

To reuse an existing Django test database:

```bash
python manage.py test --keepdb
```

Run Django's system checks:

```bash
python manage.py check
```

Check for uncreated migrations:

```bash
python manage.py makemigrations --check --dry-run
```

## Project Documentation

Refer to the `docs/` directory for the project's Software Requirements Specification (SRS), Software Design Document (SDD), and other supporting project documentation.

## Security Notes

- Keep `.env` private and excluded from version control.
- Never commit database passwords, secret keys, or other sensitive credentials.
- Use HTTPS in production.
- Set `DEBUG=False` in production.
- Configure `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` with the correct deployed domain.
- Do not use development credentials in a public deployment.
- Do not expose administrative credentials or database connection details.

## Project Information

**Project:** Daanan – Kilalanin bago tawirin

**Repository:** [Daanan-Conson-Junwel-G05](https://github.com/JunwelConson/Daanan-Conson-Junwel-G05)
