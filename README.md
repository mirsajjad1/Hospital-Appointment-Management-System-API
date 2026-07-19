# Hospital Appointment Management System API

A REST API built with Django REST Framework for managing hospital appointments, doctors, patients, and billing.

---

## Required Packages

```
Django==6.0.7
djangorestframework==3.17.1
djangorestframework_simplejwt==5.5.1
django-filter==26.1
PyJWT==2.13.0
asgiref==3.12.1
sqlparse==0.5.5
tzdata==2026.3
```

---

## Project Setup Instructions

### 1. Clone the repository

```
git clone https://github.com/mirsajjad1/Hospital-Appointment-Management-System-API.git
cd HospitalManagement
```

### 2. Create and activate virtual environment

```
python -m venv env
env\Scripts\activate
```

### 3. Install dependencies

```
pip install Django==6.0.7 djangorestframework==3.17.1 djangorestframework_simplejwt==5.5.1 django-filter==26.1 PyJWT==2.13.0
```

### 4. Run migrations

```
python manage.py makemigrations
python manage.py migrate
```

### Optional: Configure email for password reset

Set these environment variables to enable real email delivery from `/api/forgot-password/`:

```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-smtp-username
EMAIL_HOST_PASSWORD=your-smtp-password
EMAIL_USE_TLS=true
DEFAULT_FROM_EMAIL=no-reply@yourdomain.com
```

### 5. Create a superuser (Admin)

```
python manage.py createsuperuser
```

### 6. Run the development server

```
python manage.py runserver
```

The API will be available at: `http://127.0.0.1:8000/`

---

## Project Structure

```
HospitalManagement/
├── apps/
│   ├── migrations/
│   ├── models.py          # User, Doctor, Appointment, Bill models
│   ├── serializers.py     # All serializers
│   ├── views.py           # All views and viewsets
│   ├── urls.py            # App-level URL routing
│   └── admin.py
├── hospital_core/
│   ├── settings.py        # Project settings
│   ├── urls.py            # Root URL configuration
│   ├── middleware.py      # Custom request logging middleware
│   ├── wsgi.py
│   └── asgi.py
├── manage.py
└── README.md
```

---

## User Roles & Permissions

| Role    | Permission |
|---------|-----------|
| Admin   | Full access to everything |
| Doctor  | View only assigned appointments |
| Patient | Register, manage own appointments and profile |

---

## API Endpoint List

### Authentication

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/api/register/` | Register a new patient | No |
| POST | `/api/login/` | Login and receive JWT token | No |
| POST | `/api/token/refresh/` | Refresh access token | No |
| POST | `/api/forgot-password/` | Request password reset | No |
| POST | `/api/reset-password/` | Reset password | No |

### Profile

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/profile/` | View logged-in user's profile | Yes |
| PUT | `/api/profile/` | Update complete profile | Yes |
| PATCH | `/api/profile/` | Update profile partially | Yes |

### Doctor Management

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/doctors/` | View all doctors | No |
| POST | `/api/doctors/` | Create a doctor | Admin only |
| GET | `/api/doctors/<id>/` | View single doctor | No |
| PUT | `/api/doctors/<id>/` | Update doctor | Admin only |
| PATCH | `/api/doctors/<id>/` | Partial update | Admin only |
| DELETE | `/api/doctors/<id>/` | Delete doctor | Admin only |

**Filtering:** `GET /api/doctors/?department=Cardiology`  
**Searching:** `GET /api/doctors/?search=Rahman`  
**Ordering:** `GET /api/doctors/?ordering=visiting_fee` or `?ordering=-visiting_fee`  
**Pagination:** `GET /api/doctors/?page=2`

### Appointment Management

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/appointments/` | View appointments (role-filtered) | Yes |
| POST | `/api/appointments/` | Book appointment | Patient only |
| GET | `/api/appointments/<id>/` | View appointment | Yes |
| PUT | `/api/appointments/<id>/` | Update appointment | Patient/Admin |
| PATCH | `/api/appointments/<id>/` | Update appointment status/details | Patient/Admin |
| DELETE | `/api/appointments/<id>/` | Cancel/Delete appointment | Patient/Admin |

**Filtering:** `GET /api/appointments/?status=Completed` or `?doctor=2`  
**Searching:** `GET /api/appointments/?search=John`  
**Ordering:** `GET /api/appointments/?ordering=appointment_date` or `?ordering=-appointment_date`  
**Pagination:** `GET /api/appointments/?page=3`

### Billing

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/bills/` | View bills (role-filtered) | Yes |
| POST | `/api/bills/` | Create a bill | Admin only |
| GET | `/api/bills/<id>/` | View bill | Yes |
| PUT | `/api/bills/<id>/` | Update bill | Admin only |
| PATCH | `/api/bills/<id>/` | Partial update | Admin only |
| DELETE | `/api/bills/<id>/` | Delete bill | Admin only |

> Bills are also auto-generated when an appointment status is set to `Completed`.

### Dashboard

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/dashboard/` | Get summary counts | Admin only |

**Example Response:**
```json
{
    "total_patients": 10,
    "total_doctors": 5,
    "total_appointments": 25,
    "pending_appointments": 8,
    "completed_appointments": 12
}
```

---

## Middleware

A custom `RequestLogMiddleware` is registered in `hospital_core/middleware.py`. It prints the HTTP method and URL for every incoming request to the terminal:

```
[REQUEST] GET /api/doctors/
[REQUEST] POST /api/appointments/
```

---

## Validations

- Email must be unique
- Phone number must be unique
- Visiting fee cannot be negative
- Appointment date cannot be in the past
- Discount cannot be greater than consultation fee

---

## Notes

- JWT tokens are required for all protected endpoints. Pass the token in the `Authorization` header as: `Bearer <access_token>`
- The `patient` field on appointments is automatically set to the logged-in user on creation.
- `total_amount` on bills is automatically calculated as `consultation_fee - discount`.
