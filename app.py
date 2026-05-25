from datetime import datetime
from functools import wraps

from flask import (
    Blueprint,
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from sqlalchemy import or_, inspect

from config import Config
from models import Admin, Appointment, Device, Doctor, Service, User, db


login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"

public_bp = Blueprint("public", __name__)
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
user_bp = Blueprint("user", __name__, url_prefix="/user")
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
doctor_bp = Blueprint("doctor", __name__, url_prefix="/doctor")


@login_manager.user_loader
def load_user(user_id):
    try:
        role, raw_id = user_id.split(":", 1)
        models = {"user": User, "admin": Admin, "doctor": Doctor}
        model = models.get(role)
        return model.query.get(int(raw_id)) if model else None
    except (ValueError, TypeError):
        return None


def role_required(model, endpoint, message):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated or not isinstance(current_user, model):
                flash(message, "warning")
                return redirect(url_for(endpoint, next=request.path))
            return view(*args, **kwargs)

        return wrapped

    return decorator


admin_required = role_required(Admin, "auth.admin_login", "Please login as admin to access this page.")
user_required = role_required(User, "auth.login", "Please login as a user to continue.")
doctor_required = role_required(Doctor, "auth.doctor_login", "Please login as a doctor to continue.")


def redirect_after_login(default_endpoint):
    next_url = request.args.get("next")
    return redirect(next_url or url_for(default_endpoint))


def treatment_options():
    return {
        "Laser Hair Removal": ["Face", "Arms", "Legs", "Underarms", "Bikini", "Back", "Chest", "Full body"],
        "Botox": ["Forehead", "Frown lines", "Crow's feet", "Jawline", "Neck", "Underarms sweating treatment"],
        "Fillers": ["Lips", "Cheeks", "Chin", "Jawline", "Under eyes", "Nose correction"],
        "Skin Care": ["Acne treatment", "Hydration facial", "Pigmentation treatment", "Bridal glow", "Anti-aging treatment"],
        "Hair Treatment": ["Scalp treatment", "PRP", "Hair loss consultation", "Dandruff treatment"],
    }


@public_bp.route("/")
def index():
    services = Service.query.all()
    doctors = Doctor.query.limit(4).all()
    return render_template("index.html", services=services, doctors=doctors)


@public_bp.route("/doctors")
def doctors():
    return render_template("doctors.html", doctors=Doctor.query.order_by(Doctor.name).all())


@public_bp.route("/search")
def search():
    query = request.args.get("q", "").strip()
    doctors = services = devices = []
    if query:
        like = f"%{query}%"
        doctors = Doctor.query.filter(or_(Doctor.name.ilike(like), Doctor.specialty.ilike(like))).all()
        services = Service.query.filter(or_(Service.name.ilike(like), Service.description.ilike(like))).all()
        devices = Device.query.filter(or_(Device.name.ilike(like), Device.description.ilike(like))).all()
    return render_template("search.html", query=query, doctors=doctors, services=services, devices=devices)


@public_bp.route("/chatbot", methods=["POST"])
def chatbot():
    message = (request.json or {}).get("message", "").lower()
    if "doctor" in message:
        names = ", ".join(doctor.name for doctor in Doctor.query.order_by(Doctor.name).all())
        answer = f"Our available doctors include {names}."
    elif "service" in message or "treatment" in message:
        names = ", ".join(service.name for service in Service.query.order_by(Service.name).all())
        answer = f"Luméa offers {names}."
    elif "time" in message or "appointment" in message:
        answer = "Appointments are available during each doctor's listed schedule. Login, choose a service and doctor, then select your preferred date and time."
    elif "book" in message:
        answer = "Create a user account or login, then click Book Appointment and submit the appointment form."
    elif "contact" in message or "phone" in message or "email" in message:
        answer = "You can contact reception at +963 11 555 2200 or hello@lumea.com."
    else:
        answer = "Please contact the clinic reception for more details."
    return jsonify({"answer": answer})


@public_bp.route("/book", methods=["GET", "POST"])
@login_required
@user_required
def book():
    services = Service.query.order_by(Service.name).all()
    doctors = Doctor.query.order_by(Doctor.name).all()

    if request.method == "POST":
        selected_areas = ", ".join(request.form.getlist("treatment_areas"))
        appointment = Appointment(
            user_id=current_user.id,
            patient_name=request.form["patient_name"].strip(),
            age=int(request.form["age"]),
            gender=request.form["gender"],
            phone=request.form["phone"].strip(),
            email=request.form["email"].strip().lower(),
            service_id=int(request.form["service_id"]),
            doctor_id=int(request.form["doctor_id"]),
            appointment_date=datetime.strptime(request.form["appointment_date"], "%Y-%m-%d").date(),
            appointment_time=request.form["appointment_time"],
            selected_body_area_or_treatment_area=selected_areas,
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(appointment)
        db.session.commit()
        flash("Your appointment is pending secretary review.", "success")
        return redirect(url_for("public.confirmation", appointment_id=appointment.id))

    return render_template("booking.html", services=services, doctors=doctors, options=treatment_options())


@public_bp.route("/confirmation/<int:appointment_id>")
@login_required
@user_required
def confirmation(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.user_id != current_user.id:
        flash("You can only view your own appointment confirmations.", "warning")
        return redirect(url_for("user.appointments"))
    return render_template("confirmation.html", appointment=appointment)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("public.index"))
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        if User.query.filter_by(email=email).first():
            flash("This email is already registered.", "danger")
            return redirect(url_for("auth.register"))
        user = User(full_name=request.form["full_name"].strip(), email=email, phone=request.form.get("phone", "").strip())
        user.set_password(request.form["password"])
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Welcome to Luméa. You can now book appointments.", "success")
        return redirect(url_for("public.book"))
    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("public.index"))
    if request.method == "POST":
        user = User.query.filter_by(email=request.form["email"].strip().lower()).first()
        if user and user.check_password(request.form["password"]):
            login_user(user)
            flash("You are now logged in.", "success")
            return redirect_after_login("user.appointments")
        flash("Invalid user email or password.", "danger")
    return render_template("login.html", login_type="user")


@auth_bp.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        admin = Admin.query.filter_by(email=request.form["email"].strip().lower()).first()
        if admin and admin.check_password(request.form["password"]):
            login_user(admin)
            flash("Welcome back to the secretary dashboard.", "success")
            return redirect_after_login("admin.dashboard")
        flash("Invalid admin email or password.", "danger")
    return render_template("login.html", login_type="admin")


@auth_bp.route("/doctor-login", methods=["GET", "POST"])
def doctor_login():
    if request.method == "POST":
        doctor = Doctor.query.filter_by(email=request.form["email"].strip().lower(), can_login=True).first()
        if doctor and doctor.check_password(request.form["password"]):
            login_user(doctor)
            flash("Welcome to your doctor dashboard.", "success")
            return redirect_after_login("doctor.dashboard")
        flash("Invalid doctor email or password.", "danger")
    return render_template("login.html", login_type="doctor")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("public.index"))


@user_bp.route("/appointments")
@login_required
@user_required
def appointments():
    items = Appointment.query.filter_by(user_id=current_user.id).order_by(Appointment.created_at.desc()).all()
    return render_template("user_appointments.html", appointments=items)


@user_bp.route("/appointments/<int:appointment_id>")
@login_required
@user_required
def appointment_detail(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.user_id != current_user.id:
        flash("You can only view your own appointments.", "warning")
        return redirect(url_for("user.appointments"))
    return render_template("appointment_detail.html", appointment=appointment)


@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    stats = {
        "total": Appointment.query.count(),
        "pending": Appointment.query.filter_by(final_status="Pending").count(),
        "confirmed": Appointment.query.filter_by(final_status="Confirmed").count(),
        "cancelled": Appointment.query.filter_by(final_status="Cancelled").count(),
        "doctors": Doctor.query.count(),
    }
    recent = Appointment.query.order_by(Appointment.created_at.desc()).limit(6).all()
    return render_template("admin/dashboard.html", stats=stats, recent=recent)


@admin_bp.route("/appointments", methods=["GET", "POST"])
@login_required
@admin_required
def appointments_admin():
    if request.method == "POST":
        appointment = Appointment.query.get_or_404(int(request.form["appointment_id"]))
        appointment.secretary_status = request.form["secretary_status"]
        appointment.final_status = request.form["final_status"]
        db.session.commit()
        flash("Appointment workflow status updated.", "success")
        return redirect(url_for("admin.appointments_admin", **request.args))

    query = Appointment.query
    doctor_id = request.args.get("doctor_id")
    service_id = request.args.get("service_id")
    date = request.args.get("date")
    if doctor_id:
        query = query.filter_by(doctor_id=int(doctor_id))
    if service_id:
        query = query.filter_by(service_id=int(service_id))
    if date:
        query = query.filter_by(appointment_date=datetime.strptime(date, "%Y-%m-%d").date())
    return render_template(
        "admin/appointments.html",
        appointments=query.order_by(Appointment.created_at.desc()).all(),
        doctors=Doctor.query.order_by(Doctor.name).all(),
        services=Service.query.order_by(Service.name).all(),
        selected_doctor=doctor_id,
        selected_service=service_id,
        selected_date=date,
    )


@admin_bp.route("/appointments/<int:appointment_id>/send", methods=["POST"])
@login_required
@admin_required
def send_to_doctor(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    appointment.secretary_status = "Sent to Doctor"
    appointment.doctor_status = "Pending Doctor Review"
    db.session.commit()
    flash("Appointment request sent to the selected doctor.", "success")
    return redirect(url_for("admin.appointments_admin"))


@admin_bp.route("/appointments/<int:appointment_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_appointment(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    db.session.delete(appointment)
    db.session.commit()
    flash("Appointment deleted.", "info")
    return redirect(url_for("admin.appointments_admin"))


@admin_bp.route("/doctors")
@login_required
@admin_required
def doctors_admin():
    return render_template("admin/doctors.html", doctors=Doctor.query.order_by(Doctor.name).all())


@admin_bp.route("/doctors/new", methods=["GET", "POST"])
@login_required
@admin_required
def add_doctor():
    if request.method == "POST":
        doctor = Doctor()
        try:
            fill_doctor_from_form(doctor, require_password=True)
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("admin/doctor_form.html", doctor=doctor)
        db.session.add(doctor)
        db.session.commit()
        flash("Doctor profile and login account created.", "success")
        return redirect(url_for("admin.doctors_admin"))
    return render_template("admin/doctor_form.html", doctor=None)


@admin_bp.route("/doctors/<int:doctor_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    if request.method == "POST":
        try:
            fill_doctor_from_form(doctor)
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("admin/doctor_form.html", doctor=doctor)
        db.session.commit()
        flash("Doctor profile updated.", "success")
        return redirect(url_for("admin.doctors_admin"))
    return render_template("admin/doctor_form.html", doctor=doctor)


@admin_bp.route("/doctors/<int:doctor_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    db.session.delete(doctor)
    db.session.commit()
    flash("Doctor account deleted.", "info")
    return redirect(url_for("admin.doctors_admin"))


@admin_bp.route("/devices", methods=["GET", "POST"])
@login_required
@admin_required
def devices_admin():
    if request.method == "POST":
        device = Device(
            name=request.form["name"].strip(),
            description=request.form["description"].strip(),
            related_service_id=int(request.form["related_service_id"]),
            image_url=request.form["image_url"].strip(),
        )
        db.session.add(device)
        db.session.commit()
        flash("Device added.", "success")
        return redirect(url_for("admin.devices_admin"))
    return render_template(
        "admin/devices.html",
        devices=Device.query.order_by(Device.name).all(),
        services=Service.query.order_by(Service.name).all(),
    )


@admin_bp.route("/devices/<int:device_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_device(device_id):
    device = Device.query.get_or_404(device_id)
    db.session.delete(device)
    db.session.commit()
    flash("Device deleted.", "info")
    return redirect(url_for("admin.devices_admin"))


@doctor_bp.route("/")
@login_required
@doctor_required
def dashboard():
    requests = Appointment.query.filter_by(doctor_id=current_user.id, doctor_status="Pending Doctor Review").count()
    approved = Appointment.query.filter_by(doctor_id=current_user.id, doctor_status="Approved").count()
    rejected = Appointment.query.filter_by(doctor_id=current_user.id, doctor_status="Rejected").count()
    upcoming = Appointment.query.filter_by(doctor_id=current_user.id).order_by(Appointment.appointment_date.asc()).limit(6).all()
    return render_template("doctor/dashboard.html", requests=requests, approved=approved, rejected=rejected, upcoming=upcoming)


@doctor_bp.route("/requests", methods=["GET", "POST"])
@login_required
@doctor_required
def requests_view():
    if request.method == "POST":
        appointment = Appointment.query.get_or_404(int(request.form["appointment_id"]))
        if appointment.doctor_id != current_user.id:
            flash("You can only respond to your own appointment requests.", "warning")
            return redirect(url_for("doctor.requests_view"))
        action = request.form["action"]
        rejection_reason = request.form.get("doctor_rejection_reason", "").strip()
        if action == "reject" and not rejection_reason:
            flash("Please write a rejection reason before rejecting.", "warning")
            return redirect(url_for("doctor.requests_view"))
        appointment.doctor_status = "Approved" if action == "approve" else "Rejected"
        appointment.doctor_rejection_reason = rejection_reason if action == "reject" else ""
        db.session.commit()
        flash("Your response was saved for the secretary.", "success")
        return redirect(url_for("doctor.requests_view"))
    requests = Appointment.query.filter_by(doctor_id=current_user.id).order_by(Appointment.created_at.desc()).all()
    return render_template("doctor/requests.html", appointments=requests)


def fill_doctor_from_form(doctor, require_password=False):
    email = request.form["email"].strip().lower()
    existing = Doctor.query.filter(Doctor.email == email, Doctor.id != (doctor.id or 0)).first()
    if existing:
        raise ValueError("Doctor email must be unique.")
    doctor.name = request.form["name"].strip()
    doctor.specialty = request.form["specialty"].strip()
    doctor.bio = request.form["bio"].strip()
    doctor.image_url = request.form["image_url"].strip()
    doctor.available_days = request.form["available_days"].strip()
    doctor.available_times = request.form["available_times"].strip()
    doctor.email = email
    doctor.can_login = bool(request.form.get("can_login"))
    password = request.form.get("password", "").strip()
    if password:
        doctor.set_password(password)
    elif require_password:
        doctor.set_password("doctor123")


def seed_data():
    if not Admin.query.filter_by(email="admin@lumea.com").first():
        admin = Admin(full_name="Luméa Reception Admin", email="admin@lumea.com")
        admin.set_password("admin123")
        db.session.add(admin)

    services = [
        ("Skin Care", "Personalized facials, peels, and glow plans for healthy luminous skin.", "images/services/skin-care.jpg", "Facial"),
        ("Laser Hair Removal", "Comfortable laser sessions using modern protocols for smooth skin.", "images/services/laser.jpg", "Laser"),
        ("Botox", "Natural-looking wrinkle softening by trained aesthetic specialists.", "images/services/botox.jpg", "Injectables"),
        ("Fillers", "Subtle facial contouring, lip enhancement, and volume restoration.", "images/services/fillers.jpg", "Injectables"),
        ("Dental Aesthetics", "Smile design, whitening, and cosmetic dental care.", "images/services/dental.jpg", "Dental"),
        ("Plastic Surgery Consultation", "Professional consultation for aesthetic surgical planning.", "images/services/surgery.jpg", "Surgery"),
        ("Dermatology", "Medical dermatology for acne, pigmentation, sensitivity, and skin health.", "images/services/dermatology.jpg", "Medical"),
        ("Hair Treatment", "Scalp analysis, PRP guidance, and hair restoration support.", "images/services/hair.jpg", "Hair"),
    ]
    for name, description, image_url, category in services:
        service = Service.query.filter_by(name=name).first()
        if not service:
            db.session.add(Service(name=name, description=description, image_url=image_url, category=category))

    doctors = [
        ("Dr. Maya Haddad", "Dermatologist", "Expert in acne, pigmentation, and medical skin care with a gentle patient-first approach.", "images/doctors/doctor1.jpg", "Sunday, Tuesday, Thursday", "09:00 - 14:00", "maya@lumea.com"),
        ("Dr. Karim Mansour", "Plastic Surgeon", "Specializes in aesthetic consultation, facial harmony, and safe surgical planning.", "images/doctors/doctor2.jpg", "Monday, Wednesday", "10:00 - 16:00", "karim@lumea.com"),
        ("Dr. Lina Farah", "Laser Specialist", "Experienced in laser hair removal and skin rejuvenation protocols for many skin types.", "images/doctors/doctor3.jpg", "Saturday, Monday, Wednesday", "11:00 - 18:00", "lina@lumea.com"),
        ("Dr. Samer Nassar", "Cosmetic Dentist", "Creates elegant smile designs, whitening plans, and natural cosmetic restorations.", "images/doctors/doctor4.jpg", "Sunday, Wednesday, Thursday", "09:30 - 15:30", "samer@lumea.com"),
        ("Dr. Rania Karam", "Botox and Filler Specialist", "Known for refined injectable work that keeps facial expression soft and balanced.", "images/doctors/doctor5.jpg", "Monday, Tuesday, Thursday", "12:00 - 18:00", "rania@lumea.com"),
        ("Dr. Omar Saleh", "Hair Treatment Specialist", "Focuses on scalp health, PRP treatment plans, and early hair-loss management.", "images/doctors/doctor6.jpg", "Saturday, Tuesday", "10:00 - 14:00", "omar@lumea.com"),
        ("Dr. Nour Ibrahim", "Skin Care Specialist", "Designs customized facial programs for bridal glow, hydration, and barrier repair.", "images/doctors/doctor7.jpg", "Sunday, Monday, Wednesday", "13:00 - 19:00", "nour@lumea.com"),
        ("Dr. Hala Youssef", "Nutrition and Beauty Consultant", "Combines nutrition, lifestyle, and beauty routines for sustainable aesthetic results.", "images/doctors/doctor8.jpg", "Tuesday, Thursday", "09:00 - 13:00", "hala@lumea.com"),
        ("Dr. Tarek Alami", "Dermatologist", "Treats sensitive skin, rosacea, moles, and chronic dermatology concerns.", "images/doctors/doctor9.jpg", "Saturday, Sunday, Wednesday", "10:00 - 17:00", "tarek@lumea.com"),
        ("Dr. Sara Rahal", "Plastic Surgeon", "Provides careful facial and body aesthetic consultations with clear treatment education.", "images/doctors/doctor10.jpg", "Monday, Thursday", "11:00 - 16:00", "sara@lumea.com"),
    ]
    for name, specialty, bio, image_url, days, times, email in doctors:
        if not Doctor.query.filter_by(email=email).first():
            doctor = Doctor(name=name, specialty=specialty, bio=bio, image_url=image_url, available_days=days, available_times=times, email=email)
            doctor.set_password("doctor123")
            db.session.add(doctor)
    db.session.flush()

    device_rows = [
        ("Candela GentleMax Pro", "Dual wavelength laser platform for hair removal and skin rejuvenation.", "Laser Hair Removal", "images/services/laser.jpg"),
        ("HydraFacial Syndeo", "Hydration, exfoliation, and glow treatment for personalized skin care.", "Skin Care", "images/services/skin-care.jpg"),
        ("PRP Centrifuge System", "Platelet-rich plasma preparation device for hair and skin protocols.", "Hair Treatment", "images/services/hair.jpg"),
        ("Digital Smile Scanner", "Modern scanner used for cosmetic smile planning.", "Dental Aesthetics", "images/services/dental.jpg"),
    ]
    for name, description, service_name, image_url in device_rows:
        service = Service.query.filter_by(name=service_name).first()
        if service and not Device.query.filter_by(name=name).first():
            db.session.add(Device(name=name, description=description, related_service_id=service.id, image_url=image_url))

    db.session.commit()


def reset_if_schema_changed(app):
    inspector = inspect(db.engine)
    if not inspector.has_table("appointment"):
        return
    appointment_columns = {column["name"] for column in inspector.get_columns("appointment")}
    doctor_columns = {column["name"] for column in inspector.get_columns("doctor")}
    if "final_status" not in appointment_columns or "email" not in doctor_columns:
        db.drop_all()
        db.create_all()
        seed_data()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(doctor_bp)

    with app.app_context():
        db.create_all()
        reset_if_schema_changed(app)
        seed_data()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
