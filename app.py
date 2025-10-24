from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory, g, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, FileField, TextAreaField, FloatField, IntegerField
from wtforms.validators import DataRequired, Length, Email, Optional, URL, ValidationError, NumberRange
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime, timezone
import os
import uuid
import json
import sqlite3
import smtplib
from email.mime.text import MIMEText
from paynow import Paynow
from dotenv import load_dotenv
import logging
from logging.handlers import RotatingFileHandler
import zipfile

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# Production configuration
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(app.instance_path, "softmarket.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Production settings
app.config['DEBUG'] = os.environ.get('FLASK_ENV') == 'development'
app.config['TESTING'] = False
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('FLASK_ENV') == 'production'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# Configure logging
if not app.debug:
    # Production logging
    if not os.path.exists('logs'):
        os.mkdir('logs')
    file_handler = RotatingFileHandler('logs/softhub.log', maxBytes=10240, backupCount=10)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info('SoftHub startup')

# Paynow Configuration
PAYNOW_ID = os.environ.get("PAYNOW_INTEGRATION_ID", "your_integration_id")
PAYNOW_KEY = os.environ.get("PAYNOW_INTEGRATION_KEY", "your_integration_key")

db = SQLAlchemy(app)

# --- Paynow Database helpers ---
def get_paynow_db():
    db_path = os.path.join(app.root_path, 'paynow_transactions.db')
    db = getattr(g, "_paynow_database", None)
    if db is None:
        db = g._paynow_database = sqlite3.connect(db_path)
        db.row_factory = sqlite3.Row
    return db

def init_paynow_db():
    db = get_paynow_db()
    db.execute("""
    CREATE TABLE IF NOT EXISTS paynow_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reference TEXT UNIQUE,
        software_id TEXT,
        amount REAL,
        currency TEXT,
        status TEXT,
        paynow_reference TEXT,
        payment_url TEXT,
        poll_url TEXT,
        user_id TEXT,
        payment_method TEXT,
        mobile_number TEXT,
        mobile_network TEXT,
        created_at TEXT,
        updated_at TEXT,
        metadata TEXT
    )
    """)
    db.commit()

@app.teardown_appcontext
def close_paynow_connection(exception):
    db = getattr(g, "_paynow_database", None)
    if db is not None:
        db.close()

def save_paynow_transaction(reference, software_id, amount, currency, status="initiated", metadata=None,
                           payment_method=None, mobile_number=None, mobile_network=None, user_id=None,
                           payment_url=None, poll_url=None, paynow_reference=None):
    db = get_paynow_db()
    now = datetime.now(timezone.utc).isoformat()
    db.execute(
        """INSERT OR REPLACE INTO paynow_transactions \
           (reference, software_id, amount, currency, status, payment_method, mobile_number, mobile_network, user_id, payment_url, poll_url, paynow_reference, created_at, updated_at, metadata)\
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (reference, software_id, amount, currency, status, payment_method, mobile_number, mobile_network,
         user_id, payment_url, poll_url, paynow_reference, now, now, json.dumps(metadata or {}))
    )
    db.commit()

def update_paynow_transaction(reference, **fields):
    db = get_paynow_db()
    sets = []
    params = []
    for k, v in fields.items():
        sets.append(f"{k} = ?")
        params.append(v)
    now = datetime.now(timezone.utc).isoformat()
    sets.append("updated_at = ?")
    params.append(now)
    params.append(reference)
    sql = f"UPDATE paynow_transactions SET {', '.join(sets)} WHERE reference = ?"
    db.execute(sql, params)
    db.commit()

def get_paynow_transaction(reference):
    if not reference:
        return None
    db = get_paynow_db()
    cur = db.execute("SELECT * FROM paynow_transactions WHERE reference = ?", (reference,))
    row = cur.fetchone()
    return dict(row) if row else None

def password_strength(form, field):
    password = field.data
    if len(password) < 8:
        raise ValidationError('Password must be at least 8 characters long.')
    if not any(char.isupper() for char in password):
        raise ValidationError('Password must contain at least one uppercase letter.')
    if not any(char.islower() for char in password):
        raise ValidationError('Password must contain at least one lowercase letter.')
    if not any(char.isdigit() for char in password):
        raise ValidationError('Password must contain at least one digit.')

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if role and session.get('role') != role:
                flash('Access denied.', 'danger')
                return redirect(url_for('home'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# User model with role
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    paynow_number = db.Column(db.String(20), nullable=True)  # For developers to receive payments

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# Software model
class Software(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    file_path = db.Column(db.String(256), nullable=False)
    image_path = db.Column(db.String(256), nullable=True)
    category = db.Column(db.String(100), nullable=True)
    developer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    developer = db.relationship('User', backref='software')
    download_count = db.Column(db.Integer, default=0)
    reviews = db.relationship('Review', backref='software', lazy=True, cascade='all, delete-orphan')

# Review model
class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.now())
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    software_id = db.Column(db.Integer, db.ForeignKey('software.id'), nullable=False)
    user = db.relationship('User', backref='reviews')

# Combined auth form
class AuthForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=13)])
    email = StringField('Email', validators=[Optional(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    role = SelectField('Role', choices=[('user', 'User'), ('developer', 'Developer'), ('admin', 'Admin')], default='user')
    paynow_number = StringField('Paynow Number (for developers)', validators=[Optional(), Length(min=10, max=20)])

# Allowed file extensions for software uploads
ALLOWED_EXTENSIONS = {'exe', 'msi', 'dmg', 'pkg', 'deb', 'rpm', 'app', 'jar', 'zip', 'rar', '7z', 'tar.gz', 'tar.bz2', 'tar.xz'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Software upload form
class SoftwareUploadForm(FlaskForm):
    name = StringField('Software Name', validators=[DataRequired(), Length(max=150)])
    description = TextAreaField('Description', validators=[DataRequired()])
    price = FloatField('Price', validators=[Optional()])
    category = StringField('Category', validators=[Optional(), Length(max=100)])
    file = FileField('Software File', validators=[DataRequired()])
    image = FileField('Software Image', validators=[Optional()])

# Review form
class ReviewForm(FlaskForm):
    rating = IntegerField('Rating', validators=[DataRequired(), NumberRange(min=1, max=5)])
    comment = TextAreaField('Comment', validators=[Optional(), Length(max=500)])
    submit = SubmitField('Submit Review')

# Payment form
class PaymentForm(FlaskForm):
    payment_method = SelectField('Payment Method',
                                choices=[('paynow', 'Paynow'), ('ecocash', 'EcoCash'),
                                        ('onemoney', 'OneMoney'), ('telecash', 'TeleCash')],
                                validators=[DataRequired()])
    phone_number = StringField('Phone Number',
                              validators=[DataRequired(), Length(min=10, max=15)])
    submit = SubmitField('Process Payment')

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/stats')
def get_stats():
    """API endpoint to fetch real statistics from the database"""
    try:
        # Get active users count
        active_users = User.query.count()

        # Get software titles count
        software_titles = Software.query.count()

        # Get developers count
        developers = User.query.filter_by(role='developer').count()

        # Get total downloads
        total_downloads = db.session.query(db.func.sum(Software.download_count)).scalar() or 0

        stats = {
            'active_users': active_users,
            'software_titles': software_titles,
            'developers': developers,
            'total_downloads': total_downloads
        }

        return jsonify(stats)
    except Exception as e:
        app.logger.error(f'Stats API error: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/health')
def health_check():
    """Health check endpoint for load balancers and monitoring"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now(timezone.utc).isoformat()})

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')
        # Send email
        try:
            msg = MIMEText(f"Name: {name}\nEmail: {email}\nMessage:\n{message}")
            msg['Subject'] = 'New Contact Us Message from SoftHub'
            msg['From'] = 'chikwanhabrandon0@gmail.com'
            msg['To'] = 'chikwanhabrandon0@gmail.com'

            smtp_server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
            smtp_server.login('chikwanhabrandon0@gmail.com', 'tmqhpogojoliqelk')
            smtp_server.send_message(msg)
            smtp_server.quit()
            flash('Your message has been sent. Thank you!', 'success')
        except Exception as e:
            flash(f'Failed to send message: {str(e)}', 'danger')
        return redirect(url_for('contact'))
    return render_template('contact.html')

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')


@app.route('/developer', methods=['GET', 'POST'])
def developer():
    if not session.get('user_id') or session.get('role') != 'developer':
        return redirect(url_for('login'))
    form = SoftwareUploadForm()
    if form.validate_on_submit():
        file = form.file.data
        image = form.image.data

        # Validate price field
        price_value = form.price.data
        if price_value is not None and price_value < 0:
            flash('Price cannot be negative.', 'danger')
            return render_template('developer.html', form=form, software_count=software_count, total_downloads=total_downloads, software_list=software_list)

        if file:
            # Validate file extension
            if not allowed_file(file.filename):
                flash('Invalid file type. Allowed types: exe, msi, dmg, pkg, deb, rpm, app, jar, zip, rar, 7z, tar.gz, tar.bz2, tar.xz', 'danger')
                return render_template('developer.html', form=form, software_count=software_count, total_downloads=total_downloads, software_list=software_list)

            try:
                filename = secure_filename(file.filename)
                unique_filename = str(uuid.uuid4()) + '_' + filename
                upload_folder = os.path.join(app.root_path, 'static', 'uploads')
                os.makedirs(upload_folder, exist_ok=True)
                file_path = os.path.join(upload_folder, unique_filename)
                file.save(file_path)

                # Validate zip files for security
                if filename.lower().endswith('.zip'):
                    try:
                        with zipfile.ZipFile(file_path, 'r') as zip_ref:
                            # Check for potentially dangerous files
                            for file_info in zip_ref.filelist:
                                if '..' in file_info.filename or file_info.filename.startswith('/'):
                                    raise ValueError("Potentially dangerous path in zip file")
                                # Check file size (max 100MB per file)
                                if file_info.file_size > 100 * 1024 * 1024:
                                    raise ValueError("File too large in zip archive")
                    except Exception as e:
                        os.remove(file_path)  # Remove the uploaded file
                        flash(f'Invalid zip file: {str(e)}', 'danger')
                        return render_template('developer.html', form=form, software_count=software_count, total_downloads=total_downloads, software_list=software_list)
                image_filename = None
                if image:
                    image_filename = secure_filename(image.filename)
                    unique_image_filename = str(uuid.uuid4()) + '_' + image_filename
                    image_path = os.path.join(upload_folder, unique_image_filename)
                    image.save(image_path)
                software = Software(
                    name=form.name.data,
                    description=form.description.data,
                    price=price_value if price_value is not None else 0.0,
                    category=form.category.data,
                    file_path=unique_filename,
                    image_path=unique_image_filename if image else None,
                    developer_id=session['user_id']
                )
                db.session.add(software)
                db.session.commit()
                flash('Software uploaded successfully.', 'success')
            except Exception as e:
                db.session.rollback()
                flash(f'Failed to upload software: {str(e)}', 'danger')
            return redirect(url_for('developer'))
    # Query stats for the developer
    software_count = Software.query.filter_by(developer_id=session['user_id']).count()
    total_downloads = db.session.query(db.func.sum(Software.download_count)).filter_by(developer_id=session['user_id']).scalar() or 0
    software_list = Software.query.filter_by(developer_id=session['user_id']).all()
    # Get all reviews for the developer's software
    all_reviews = []
    for software in software_list:
        reviews = Review.query.filter_by(software_id=software.id).all()
        for review in reviews:
            all_reviews.append({
                'software_name': software.name,
                'rating': review.rating,
                'comment': review.comment,
                'created_at': review.created_at,
                'user': review.user.username if review.user else 'Anonymous'
            })
    return render_template('developer.html', form=form, software_count=software_count, total_downloads=total_downloads, software_list=software_list, all_reviews=all_reviews)

@app.route('/browse')
@login_required()
def browse():
    software = Software.query.options(
        db.joinedload(Software.developer),
        db.joinedload(Software.reviews)
    ).all()
    return render_template('browse.html', software=software)

@app.route('/software/<int:software_id>', methods=['GET', 'POST'])
@login_required()
def software_detail(software_id):
    software = Software.query.options(
        db.joinedload(Software.developer),
        db.joinedload(Software.reviews)
    ).filter_by(id=software_id).first_or_404()
    form = ReviewForm()

    # Check if user already reviewed this software
    existing_review = Review.query.filter_by(user_id=session['user_id'], software_id=software_id).first()

    if form.validate_on_submit() and not existing_review:
        review = Review(
            rating=form.rating.data,
            comment=form.comment.data,
            user_id=session['user_id'],
            software_id=software_id
        )
        db.session.add(review)
        db.session.commit()
        flash('Review submitted successfully!', 'success')
        return redirect(url_for('software_detail', software_id=software_id))

    # Calculate average rating
    reviews = Review.query.filter_by(software_id=software_id).all()
    avg_rating = 0
    if reviews:
        avg_rating = sum(review.rating for review in reviews) / len(reviews)

    return render_template('software_detail.html', software=software, form=form,
                         reviews=reviews, avg_rating=avg_rating, existing_review=existing_review)

@app.route('/download/<int:software_id>')
@login_required()
def download(software_id):
    software = Software.query.get_or_404(software_id)
    # Increment download count
    software.download_count = software.download_count + 1
    db.session.commit()
    # Send file for download
    return send_from_directory(
        directory=os.path.join(app.root_path, 'static', 'uploads'),
        path=software.file_path,
        as_attachment=True
    )

@app.route('/buy/<int:software_id>')
@login_required()
def buy(software_id):
    software = Software.query.options(db.joinedload(Software.developer)).filter_by(id=software_id).first_or_404()
    if software.price == 0:
        # Free software, allow direct download
        return redirect(url_for('download', software_id=software_id))
    else:
        # Paid software, show payment page
        form = PaymentForm()
        return render_template('payment.html', software=software, form=form)

@app.route('/process_payment/<int:software_id>', methods=['GET', 'POST'])
@login_required()
def process_payment(software_id):
    software = Software.query.options(db.joinedload(Software.developer)).filter_by(id=software_id).first_or_404()
    form = PaymentForm()

    if form.validate_on_submit():
        # Validate phone number format for Zimbabwe
        phone = form.phone_number.data.strip()
        if not phone.startswith(('263', '0', '+263')) or len(phone) < 10:
            flash('Please enter a valid Zimbabwe phone number (e.g., 263772123456, 0772123456)', 'danger')
            return render_template('payment.html', software=software, form=form)

        # Normalize phone number to start with 263
        if phone.startswith('0'):
            phone = '263' + phone[1:]
        elif phone.startswith('+263'):
            phone = phone[1:]

        reference = str(uuid.uuid4())
        amount = float(software.price)
        currency = "USD"

        # Calculate revenue split
        admin_share = amount * 0.10  # 10% for admin
        developer_share = amount * 0.90  # 90% for developer

        # Map form payment method to mobile network
        payment_method_map = {
            'paynow': 'paynow',
            'ecocash': 'ecocash',
            'onemoney': 'onemoney'
        }

        mobile_network = payment_method_map.get(form.payment_method.data, 'ecocash')

        # Get admin's Paynow number (assuming admin has ID 1, or you can query for admin user)
        admin = User.query.filter_by(role='admin').first()
        admin_paynow = admin.paynow_number if admin else None

        # Get developer's Paynow number
        developer_paynow = software.developer.paynow_number

        if not developer_paynow:
            flash('Developer has not set up their Paynow number. Please contact support.', 'danger')
            return render_template('payment.html', software=software, form=form)

        # Save initial transaction
        save_paynow_transaction(
            reference, str(software_id), amount, currency, status="initiated",
            metadata=json.dumps({
                "software_name": software.name,
                "developer": software.developer.username,
                "admin_share": admin_share,
                "developer_share": developer_share,
                "admin_paynow": admin_paynow,
                "developer_paynow": developer_paynow
            }),
            payment_method=form.payment_method.data,
            mobile_number=phone,
            mobile_network=mobile_network,
            user_id=str(session['user_id'])
        )

        # Prepare return and result URLs
        return_url = url_for("paynow_return", _external=True, reference=reference)
        result_url = url_for("paynow_result", _external=True)

        # Instantiate Paynow with return/result urls
        if not PAYNOW_ID or not PAYNOW_KEY or PAYNOW_ID == "your_integration_id" or PAYNOW_KEY == "your_integration_key" or len(PAYNOW_ID) < 3 or len(PAYNOW_KEY) < 10:
            flash('Paynow integration not properly configured. Please check your .env file and ensure PAYNOW_INTEGRATION_ID and PAYNOW_INTEGRATION_KEY are set correctly.', 'danger')
            return render_template('payment.html', software=software, form=form)

        paynow = Paynow(PAYNOW_ID, PAYNOW_KEY, return_url, result_url)

        # Test credentials by creating a simple payment object
        try:
            test_payment = paynow.create_payment("test_" + reference, "test_user")
            test_payment.add("Test Item", 0.01)
            print(f"DEBUG: Paynow credentials test successful")
        except Exception as e:
            print(f"DEBUG: Paynow credentials test failed: {str(e)}")
            print(f"DEBUG: This might indicate invalid credentials or service unavailability")
            flash(f'Paynow credentials are invalid or service is unavailable: {str(e)}', 'danger')
            return render_template('payment.html', software=software, form=form)

        # Create payment objects for admin and developer
        admin_payment = paynow.create_payment(f"{reference}_admin", "admin")
        developer_payment = paynow.create_payment(f"{reference}_developer", session['username'])

        # Add items to payments
        admin_payment.add(f'Admin share: {software.name}', admin_share)
        developer_payment.add(f'Developer share: {software.name}', developer_share)

        # Set authentication email on payment objects (required for remote transactions)
        user = User.query.get(session['user_id'])
        if user and user.email:
            admin_payment.auth_email = user.email
            developer_payment.auth_email = user.email
        else:
            # Use the merchant's registered email for test mode (must match Paynow registration)
            admin_payment.auth_email = "chikwanhabrandon0@gmail.com"
            developer_payment.auth_email = "chikwanhabrandon0@gmail.com"

        # Send mobile payment requests
        try:
            print(f"DEBUG: Sending admin payment request to Paynow...")
            print(f"DEBUG: Admin amount: {admin_share}, Developer amount: {developer_share}")
            admin_response = paynow.send_mobile(admin_payment, admin_paynow, mobile_network)
            developer_response = paynow.send_mobile(developer_payment, developer_paynow, mobile_network)
            print(f"DEBUG: Paynow responses received")

            # Debug: Log response types for troubleshooting
            print(f"DEBUG: Admin response type: {type(admin_response)}")
            print(f"DEBUG: Developer response type: {type(developer_response)}")

            # Handle response - improved error handling
            def get_response_value(obj, name, default=None):
                """Safely get value from Paynow response object"""
                try:
                    if isinstance(obj, dict):
                        return obj.get(name, default)
                    else:
                        # Handle object attributes
                        value = getattr(obj, name, default)
                        # Convert class types to string representation
                        if isinstance(value, type):
                            return str(value)
                        # Handle string objects that might be class types
                        if hasattr(value, '__class__') and str(value.__class__) == "<class 'str'>":
                            return str(value)
                        return value
                except Exception:
                    return default

            admin_success = get_response_value(admin_response, "success")
            admin_poll_url = get_response_value(admin_response, "poll_url") or get_response_value(admin_response, "pollUrl")
            admin_paynow_ref = get_response_value(admin_response, "payment_reference") or get_response_value(admin_response, "paymentReference")

            developer_success = get_response_value(developer_response, "success")
            developer_poll_url = get_response_value(developer_response, "poll_url") or get_response_value(developer_response, "pollUrl")
            developer_paynow_ref = get_response_value(developer_response, "payment_reference") or get_response_value(developer_response, "paymentReference")

            if admin_success and admin_poll_url and developer_success and developer_poll_url:
                # Update transaction with response details
                update_paynow_transaction(reference,
                                        poll_url=f"{admin_poll_url},{developer_poll_url}",
                                        paynow_reference=f"{admin_paynow_ref},{developer_paynow_ref}",
                                        metadata=json.dumps({
                                            "admin_response": str(admin_response),
                                            "developer_response": str(developer_response),
                                            "admin_share": admin_share,
                                            "developer_share": developer_share
                                        }), status="pending")

                # Store in session for status checking
                session['payment_reference'] = reference
                session['pending_software_id'] = software_id

                flash(f'Payment requests sent. Admin: ${admin_share:.2f}, Developer: ${developer_share:.2f}. Please check your phone and complete the payments.', 'info')
                return redirect(url_for('payment_status'))
            else:
                # Handle Paynow InitResponse objects specifically
                admin_error_msg = None
                developer_error_msg = None

                # Check admin response
                if hasattr(admin_response, 'error'):
                    try:
                        error_attr = getattr(admin_response, 'error')
                        if isinstance(error_attr, type):
                            if hasattr(admin_response, 'data') and isinstance(admin_response.data, dict):
                                admin_error_msg = admin_response.data.get('error', 'Unknown admin error')
                            else:
                                admin_error_msg = "Invalid admin credentials or service unavailable"
                        elif hasattr(error_attr, '__str__'):
                            admin_error_msg = str(error_attr)
                        else:
                            admin_error_msg = str(error_attr) if error_attr else None
                    except Exception as e:
                        print(f"DEBUG: Error accessing admin error attribute: {e}")
                        admin_error_msg = None

                # Check developer response
                if hasattr(developer_response, 'error'):
                    try:
                        error_attr = getattr(developer_response, 'error')
                        if isinstance(error_attr, type):
                            if hasattr(developer_response, 'data') and isinstance(developer_response.data, dict):
                                developer_error_msg = developer_response.data.get('error', 'Unknown developer error')
                            else:
                                developer_error_msg = "Invalid developer credentials or service unavailable"
                        elif hasattr(error_attr, '__str__'):
                            developer_error_msg = str(error_attr)
                        else:
                            developer_error_msg = str(error_attr) if error_attr else None
                    except Exception as e:
                        print(f"DEBUG: Error accessing developer error attribute: {e}")
                        developer_error_msg = None

                # Combine error messages
                error_messages = [msg for msg in [admin_error_msg, developer_error_msg] if msg]
                final_error_msg = " | ".join(error_messages) if error_messages else "Unknown error occurred"

                # Log the actual responses for debugging
                print(f"DEBUG: Admin error response: {admin_error_msg}")
                print(f"DEBUG: Developer error response: {developer_error_msg}")

                update_paynow_transaction(reference, status="error", metadata=json.dumps({
                    "admin_error": admin_error_msg,
                    "developer_error": developer_error_msg,
                    "error_type": "payment_request_failed"
                }))
                flash(f'Payment request failed: {final_error_msg}', 'danger')

        except Exception as e:
            print(f"DEBUG: Payment processing exception: {str(e)}")
            print(f"DEBUG: Exception type: {type(e)}")
            error_details = {
                "error": str(e),
                "error_type": type(e).__name__,
                "error_class": str(type(e))
            }
            update_paynow_transaction(reference, status="error", metadata=json.dumps(error_details))
            flash(f'Payment processing error: {str(e)}', 'danger')

    return render_template('payment.html', software=software, form=form)

@app.route('/payment_status')
@login_required()
def payment_status():
    reference = session.get('payment_reference')
    if not reference:
        flash('No pending payment found.', 'warning')
        return redirect(url_for('home'))

    transaction = get_paynow_transaction(reference)
    return render_template('payment_status.html', transaction=transaction)

@app.route('/paynow_return')
def paynow_return():
    """
    Browser return URL after payment completion.
    """
    reference = request.args.get("reference") or request.args.get("merchant_reference")
    tx = get_paynow_transaction(reference) if reference else None

    if tx and tx.get('status') == 'paid':
        # Payment successful - grant access to software
        software_id = tx.get('software_id')
        if software_id:
            try:
                software = Software.query.get(int(software_id))
                if software:
                    # Add software to user's purchased list or grant download access
                    flash(f'Payment successful! You now have access to {software.name}', 'success')
                    return redirect(url_for('software_detail', software_id=software_id))
            except:
                pass

    return render_template("payment_return.html", transaction=tx)

@app.route("/paynow_result", methods=["POST"])
def paynow_result():
    """
    Server-to-server result URL for payment status updates.
    """
    payload = request.get_json(force=True, silent=True) or request.form.to_dict() or {}
    reference = payload.get("reference") or payload.get("merchant_reference") or payload.get("merchantReference")

    if not reference:
        return "Missing merchant reference", 400

    # Update transaction with result data
    update_paynow_transaction(reference, metadata=json.dumps(dict(payload)))

    # Check if payment was successful
    if payload.get("status") == "paid" or payload.get("paid") == True:
        update_paynow_transaction(reference, status="paid")

        # Grant software access
        tx = get_paynow_transaction(reference)
        if tx:
            software_id = tx.get('software_id')
            if software_id:
                try:
                    software = Software.query.get(int(software_id))
                    if software:
                        # Here you could add logic to track purchases, send confirmation emails, etc.
                        pass
                except:
                    pass

    return "OK", 200

@app.route("/check_payment_status", methods=["POST"])
@login_required()
def check_payment_status():
    """
    AJAX endpoint to check payment status
    """
    reference = session.get('payment_reference')
    if not reference:
        return jsonify({"status": "error", "message": "No payment reference found"})

    transaction = get_paynow_transaction(reference)
    if not transaction:
        return jsonify({"status": "error", "message": "Transaction not found"})

    poll_urls = transaction.get("poll_url", "")
    if not poll_urls:
        return jsonify({"status": "error", "message": "No poll URL available"})

    # Split poll URLs for admin and developer
    admin_poll_url, developer_poll_url = poll_urls.split(",", 1) if "," in poll_urls else (poll_urls, poll_urls)

    # Check status with Paynow
    paynow = Paynow(PAYNOW_ID, PAYNOW_KEY, url_for("paynow_return", _external=True), url_for("paynow_result", _external=True))

    try:
        admin_status = paynow.check_transaction_status(admin_poll_url)
        developer_status = paynow.check_transaction_status(developer_poll_url)

        # Handle status response
        def attr(obj, name):
            return getattr(obj, name, None) if not isinstance(obj, dict) else obj.get(name)

        admin_paid = attr(admin_status, "paid")
        developer_paid = attr(developer_status, "paid")

        if admin_paid and developer_paid:
            update_paynow_transaction(reference, status="paid")
            return jsonify({
                "status": "paid",
                "message": "Both admin and developer payments completed successfully!",
                "redirect": url_for('software_detail', software_id=session.get('pending_software_id'))
            })
        else:
            admin_status_text = attr(admin_status, "status") or ("paid" if admin_paid else "pending")
            developer_status_text = attr(developer_status, "status") or ("paid" if developer_paid else "pending")
            return jsonify({
                "status": "pending",
                "message": f"Admin: {admin_status_text} | Developer: {developer_status_text}"
            })

    except Exception as e:
        return jsonify({"status": "error", "message": f"Status check failed: {str(e)}"})
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = AuthForm()
    if form.validate_on_submit():
        if request.form.get('form_mode') == 'signup':
            # Sign up logic
            # Validate password strength
            try:
                password_strength(None, form.password)
            except ValidationError as e:
                flash(str(e), 'danger')
                return render_template('login.html', form=form)
            if not form.role.data:
                flash('Role is required for sign up.', 'danger')
                return render_template('login.html', form=form)
            if form.role.data == 'user' and not form.email.data:
                flash('Email is required for user registration.', 'danger')
                return render_template('login.html', form=form)
            existing_user = User.query.filter_by(username=form.username.data).first()
            if existing_user:
                flash('Username already exists. Please choose a different one.', 'danger')
                return render_template('login.html', form=form)
            if form.email.data:
                existing_email = User.query.filter_by(email=form.email.data).first()
                if existing_email:
                    flash('Email already exists. Please choose a different one.', 'danger')
                    return render_template('login.html', form=form)
            user = User(username=form.username.data, email=form.email.data, role=form.role.data, paynow_number=form.paynow_number.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash('Registration successful. Please log in.', 'success')
            return redirect(url_for('login'))
        else:
            # Login logic
            user = User.query.filter_by(username=form.username.data).first()
            if user and user.check_password(form.password.data) and user.role == form.role.data:
                session['user_id'] = user.id
                session['username'] = user.username
                session['role'] = user.role
                flash('Logged in successfully.', 'success')
                if user.role == 'developer':
                    return redirect(url_for('developer'))
                elif user.role == 'admin':
                    return redirect(url_for('admin'))
                else:
                    return redirect(url_for('home'))
            else:
                flash('Invalid username, password, or role.', 'danger')
    return render_template('login.html', form=form)

@app.route('/admin')
@login_required(role='admin')
def admin():
    users = User.query.all()
    page = request.args.get('page', 1, type=int)
    software_list = Software.query.paginate(page=page, per_page=5, error_out=False)
    return render_template('admin.html', users=users, software_list=software_list)

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required(role='admin')
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role != 'admin':
        db.session.delete(user)
        db.session.commit()
        flash('User deleted successfully.', 'success')
    else:
        flash('Cannot delete admin user.', 'danger')
    return redirect(url_for('admin'))

@app.route('/admin/delete_software/<int:software_id>', methods=['POST'])
@login_required(role='admin')
def delete_software(software_id):
    software = Software.query.get_or_404(software_id)
    db.session.delete(software)
    db.session.commit()
    flash('Software deleted successfully.', 'success')
    return redirect(url_for('admin'))

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

@app.route('/support')
def support():
    return render_template('support.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        init_paynow_db()
        # Create or update default users
    # Production-ready server configuration
    if os.environ.get('FLASK_ENV') == 'development':
        app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=True)
    else:
        # In production, use gunicorn or similar WSGI server
        from gunicorn.app.wsgiapp import WSGIApplication
        WSGIApplication("%(prog)s [OPTIONS] [APP_MODULE]").run()
