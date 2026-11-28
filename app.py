import os
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "ganti-kunci-rahasia-ini-sebelum-online")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "laporwarga.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Silakan masuk terlebih dahulu."
login_manager.login_message_category = "warning"

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
STATUS = ["Menunggu", "Diproses", "Selesai", "Ditolak"]
IMPACTS = ["Positif", "Negatif", "Belum dinilai"]

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="warga", nullable=False)
    dibuat = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Laporan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judul = db.Column(db.String(160), nullable=False)
    kategori = db.Column(db.String(60), nullable=False)
    lokasi = db.Column(db.String(180), nullable=False)
    deskripsi = db.Column(db.Text, nullable=False)
    foto = db.Column(db.String(255))
    status = db.Column(db.String(30), default="Menunggu")
    dampak = db.Column(db.String(30), default="Belum dinilai")
    catatan_admin = db.Column(db.Text)
    dibuat = db.Column(db.DateTime, default=datetime.utcnow)
    diperbarui = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    pelapor = db.relationship("User", backref=db.backref("laporan", lazy=True))

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def admin_required(func):
    @wraps(func)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return func(*args, **kwargs)
    return wrapper

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.context_processor
def inject_globals():
    return {"tahun_sekarang": datetime.now().year}

@app.route("/")
def index():
    total = Laporan.query.count()
    selesai = Laporan.query.filter_by(status="Selesai").count()
    proses = Laporan.query.filter_by(status="Diproses").count()
    menunggu = Laporan.query.filter_by(status="Menunggu").count()
    dinilai = Laporan.query.filter(Laporan.dampak.in_(["Positif", "Negatif"])).count()
    positif = Laporan.query.filter_by(dampak="Positif").count()
    negatif = Laporan.query.filter_by(dampak="Negatif").count()
    persen_positif = round(positif / dinilai * 100) if dinilai else 0
    persen_negatif = round(negatif / dinilai * 100) if dinilai else 0
    terbaru = Laporan.query.order_by(Laporan.dibuat.desc()).limit(6).all()
    return render_template("index.html", total=total, selesai=selesai, proses=proses,
        menunggu=menunggu, terbaru=terbaru, dinilai=dinilai,
        persen_positif=persen_positif, persen_negatif=persen_negatif)

@app.route("/daftar", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not nama or not email or len(password) < 8:
            flash("Lengkapi semua data. Kata sandi minimal 8 karakter.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("Email sudah terdaftar. Silakan masuk.", "warning")
        else:
            user = User(nama=nama, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Akun berhasil dibuat. Selamat datang!", "success")
            return redirect(url_for("dashboard"))
    return render_template("auth.html", mode="register")

@app.route("/masuk", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Berhasil masuk. Selamat datang kembali.", "success")
            return redirect(url_for("admin_dashboard" if user.role == "admin" else "dashboard"))
        flash("Email atau kata sandi tidak sesuai.", "danger")
    return render_template("auth.html", mode="login")

@app.route("/keluar")
@login_required
def logout():
    logout_user()
    flash("Anda telah keluar dari akun.", "success")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "admin":
        return redirect(url_for("admin_dashboard"))
    laporan = Laporan.query.filter_by(user_id=current_user.id).order_by(Laporan.dibuat.desc()).all()
    return render_template("citizen_dashboard.html", laporan=laporan)

@app.route("/lapor", methods=["GET", "POST"])
@login_required
def new_report():
    if request.method == "POST":
        judul = request.form.get("judul", "").strip()
        kategori = request.form.get("kategori", "").strip()
        lokasi = request.form.get("lokasi", "").strip()
        deskripsi = request.form.get("deskripsi", "").strip()
        file = request.files.get("foto")
        if not all([judul, kategori, lokasi, deskripsi]):
            flash("Mohon lengkapi seluruh kolom wajib.", "danger")
            return render_template("new_complaint.html")
        filename = None
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Format foto harus PNG, JPG, JPEG, atau WEBP.", "danger")
                return render_template("new_complaint.html")
            safe = secure_filename(file.filename)
            filename = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{safe}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
        laporan = Laporan(judul=judul, kategori=kategori, lokasi=lokasi,
            deskripsi=deskripsi, foto=filename, user_id=current_user.id)
        db.session.add(laporan)
        db.session.commit()
        flash("Laporan berhasil dikirim. Terima kasih sudah peduli.", "success")
        return redirect(url_for("dashboard"))
    return render_template("new_complaint.html")

@app.route("/laporan/<int:report_id>")
@login_required
def report_detail(report_id):
    laporan = db.get_or_404(Laporan, report_id)
    if current_user.role != "admin" and laporan.user_id != current_user.id:
        abort(403)
    return render_template("complaint_detail.html", laporan=laporan)

@app.route("/admin")
@admin_required
def admin_dashboard():
    laporan = Laporan.query.order_by(Laporan.dibuat.desc()).all()
    total = len(laporan)
    counts = {s: Laporan.query.filter_by(status=s).count() for s in STATUS}
    dinilai = Laporan.query.filter(Laporan.dampak.in_(["Positif", "Negatif"])).count()
    positif = Laporan.query.filter_by(dampak="Positif").count()
    negatif = Laporan.query.filter_by(dampak="Negatif").count()
    users = User.query.filter_by(role="warga").count()
    return render_template("admin_dashboard.html", laporan=laporan, total=total,
        counts=counts, dinilai=dinilai, positif=round(positif/dinilai*100) if dinilai else 0,
        negatif=round(negatif/dinilai*100) if dinilai else 0, users=users)

@app.route("/admin/laporan/<int:report_id>/update", methods=["POST"])
@admin_required
def update_report(report_id):
    laporan = db.get_or_404(Laporan, report_id)
    status = request.form.get("status")
    dampak = request.form.get("dampak")
    if status in STATUS:
        laporan.status = status
    if dampak in IMPACTS:
        laporan.dampak = dampak
    laporan.catatan_admin = request.form.get("catatan", "").strip()
    db.session.commit()
    flash("Pembaruan laporan berhasil disimpan.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/laporan/<int:report_id>/hapus", methods=["POST"])
@admin_required
def delete_report(report_id):
    laporan = db.get_or_404(Laporan, report_id)
    if laporan.foto:
        path = os.path.join(app.config["UPLOAD_FOLDER"], laporan.foto)
        if os.path.exists(path):
            os.remove(path)
    db.session.delete(laporan)
    db.session.commit()
    flash("Laporan telah dihapus.", "success")
    return redirect(url_for("admin_dashboard"))

@app.errorhandler(403)
def forbidden(error):
    return render_template("error.html", code=403, message="Anda tidak memiliki izin untuk membuka halaman ini."), 403

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404, message="Halaman atau laporan yang dicari tidak ditemukan."), 404

with app.app_context():
    db.create_all()
    # Akun demo dibuat otomatis hanya jika belum ada.
    if not User.query.filter_by(email="admin@laporwarga.local").first():
        admin = User(nama="Administrator", email="admin@laporwarga.local", role="admin")
        admin.set_password("Admin123!")
        db.session.add(admin)
        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)
