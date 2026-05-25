<<<<<<< HEAD

# Luméa Aesthetic Clinic

## Demo Video

https://youtu.be/PpIzI6NeLQU

A complete Flask graduation-project website and appointment management system for a luxury aesthetic clinic. The app includes patient registration, protected appointment booking, secretary/admin workflow tools, doctor login, doctor approval/rejection, search, device management, and a small rule-based clinic chatbot.

## Features

- Modern responsive clinic homepage with services, doctors, about, testimonials, and contact footer.
- User registration and login with Flask-Login.
- Booking requires a user account.
- Dynamic treatment-area fields for Laser Hair Removal, Botox, Fillers, Skin Care, and Hair Treatment.
- Patient dashboard with appointment details and final status.
- Admin/secretary dashboard with statistics, appointment filters, status badges, and delete actions.
- Approval workflow: user books, secretary sends to doctor, doctor approves/rejects, secretary sets final status.
- Doctor login and dashboard for assigned appointment requests and schedule.
- Admin doctor account management with email/password login credentials.
- Device management and search across doctors, specialties, services, and devices.
- Limited rule-based chatbot for doctors, services, appointment times, booking, and contact information.
- SQLite database with SQLAlchemy models and automatic seed data.

## Tech Stack

- Python Flask
- Flask Blueprints
- Jinja2 templates
- SQLite
- SQLAlchemy ORM
- Flask-Login
- HTML5, CSS3, Bootstrap 5
- JavaScript

## Installation

```bash
cd beauty_clinic_management_system
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

The database tables and seed data are created automatically when the app starts.

## Default Accounts

Admin / Secretary:

```text
Email: admin@lumea.com
Password: admin123
```

Seeded doctors:

```text
Email examples: maya@lumea.com, karim@lumea.com, lina@lumea.com
Password: doctor123
```

Normal users create accounts from the Register page.

## Replacing Images

Images are stored in `static/images`.

Replace files with your own clinic images while keeping the same names, or update image paths in the database/admin forms:

```text
static/images/clinic-hero.jpg
static/images/about-clinic.jpg
static/images/auth-bg.jpg
static/images/services/skin-care.jpg
static/images/services/laser.jpg
static/images/services/botox.jpg
static/images/services/fillers.jpg
static/images/services/dental.jpg
static/images/services/surgery.jpg
static/images/services/dermatology.jpg
static/images/services/hair.jpg
static/images/doctors/doctor1.jpg
...
static/images/doctors/doctor10.jpg
```

## Project Structure

```text
beauty_clinic_management_system/
├── app.py
├── config.py
├── models.py
├── requirements.txt
├── README.md
├── instance/
├── static/
│   ├── css/
│   ├── js/
│   └── images/
└── templates/
    ├── base.html
    ├── index.html
    ├── doctors.html
    ├── booking.html
    ├── confirmation.html
    ├── login.html
    ├── register.html
    ├── search.html
    ├── user_appointments.html
    ├── appointment_detail.html
    ├── admin/
    └── doctor/
```

=======

# beauty-clinic-management-system

> > > > > > > 29ff7dea42deb8cae27af93f69bcc370011f0d76
