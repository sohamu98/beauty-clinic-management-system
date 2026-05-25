from datetime import datetime

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash


db = SQLAlchemy()


class PasswordMixin:
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class User(UserMixin, PasswordMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30))
    role = db.Column(db.String(20), default="user", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    appointments = db.relationship("Appointment", backref="user", lazy=True)

    def get_id(self):
        return f"user:{self.id}"


class Admin(UserMixin, PasswordMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    role = db.Column(db.String(20), default="admin", nullable=False)

    def get_id(self):
        return f"admin:{self.id}"


class Doctor(UserMixin, PasswordMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    specialty = db.Column(db.String(120), nullable=False)
    bio = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(255), nullable=False)
    available_days = db.Column(db.String(120), nullable=False)
    available_times = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    can_login = db.Column(db.Boolean, default=True, nullable=False)
    role = db.Column(db.String(20), default="doctor", nullable=False)
    appointments = db.relationship("Appointment", backref="doctor", lazy=True)

    def get_id(self):
        return f"doctor:{self.id}"


class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="Aesthetic Care")
    appointments = db.relationship("Appointment", backref="service", lazy=True)
    devices = db.relationship("Device", backref="service", lazy=True, cascade="all, delete-orphan")


class Device(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    related_service_id = db.Column(db.Integer, db.ForeignKey("service.id"), nullable=False)
    image_url = db.Column(db.String(255), nullable=False)


class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor.id"), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey("service.id"), nullable=False)
    patient_name = db.Column(db.String(120), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    appointment_date = db.Column(db.Date, nullable=False)
    appointment_time = db.Column(db.String(20), nullable=False)
    selected_body_area_or_treatment_area = db.Column(db.Text)
    notes = db.Column(db.Text)
    secretary_status = db.Column(db.String(40), default="Pending Secretary Review", nullable=False)
    doctor_status = db.Column(db.String(30), default="Not Sent", nullable=False)
    doctor_rejection_reason = db.Column(db.Text)
    final_status = db.Column(db.String(30), default="Pending", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
