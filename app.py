# app.py
import os
import sqlite3
from flask import Flask, request, redirect, url_for, render_template, flash, session, send_from_directory, jsonify
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from sms_email import send_sms_twilio, send_email_smtp
from dotenv import load_dotenv

load_dotenv()

UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "static/uploads")
DATABASE = os.getenv("DATABASE", "mia_cente.db")
SECRET_KEY = os.getenv("SECRET_KEY", "devkey")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = SECRET_KEY

# --- DB helpers ---
def get_db():
    conn = sqlite3.connect(DATABASE, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        phone TEXT,
        password TEXT,
        national_id TEXT,
        home_address TEXT,
        passport_photo TEXT,
        is_admin INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS subscriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount REAL,
        paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS loans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name TEXT,
        contact TEXT,
        amount REAL,
        purpose TEXT,
        collateral TEXT,
        home_address TEXT,
        national_id TEXT,
        duration_months INTEGER,
        principal REAL,
        interest REAL,
        status TEXT DEFAULT 'pending',
        applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        approved_at TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        action TEXT,
        details TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()
    conn.close()

init_db()

# --- helpers ---
def log_action(user_id, action, details=""):
    conn = get_db()
    conn.execute("INSERT INTO audit_logs (user_id, action, details) VALUES (?, ?, ?)", (user_id, action, details))
    conn.commit()
    conn.close()

def calc_interest(amount, months, annual_rate=0.10):
    interest = amount * annual_rate * (months/12.0)
    return round(interest, 2)

# --- routes ---
@app.route('/')
def index():
    return render_template('base.html', logged_in=('user_id' in session))

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        password = generate_password_hash(request.form['password'])
        national_id = request.form.get('national_id','')
        home_address = request.form.get('home_address','')
        photo = request.files.get('passport_photo')

        filename = None
        if photo:
            filename = secure_filename(f"{email}_{photo.filename}")
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        conn = get_db()
        try:
            conn.execute("INSERT INTO users (name,email,phone,password,national_id,home_address,passport_photo) VALUES (?,?,?,?,?,?,?)",
                         (name,email,phone,password,national_id,home_address,filename))
            conn.commit()
            user_id = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()['id']
            log_action(user_id, "register", f"User {email} registered")
            flash("Account created. Please login.", "success")
            # optional: notify
            send_sms_twilio(phone, f"Welcome {name} to MIA_CENTE. Your account is created.")
            send_email_smtp(email, "Welcome to MIA_CENTE", f"Hello {name}, your account is ready.")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("Email already exists", "danger")
        finally:
            conn.close()
    return render_template('register.html')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        email = request.form['email']
        password = request.form['password']
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            flash("Logged in", "success")
            log_action(user['id'], "login", f"{email} logged in")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials", "danger")
    return render_template('login.html')

@app.route('/logout')
def logout():
    user_id = session.pop('user_id', None)
    if user_id:
        log_action(user_id, "logout", "")
    flash("Logged out", "info")
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    loans = conn.execute("SELECT * FROM loans WHERE user_id=? ORDER BY applied_at DESC", (user_id,)).fetchall()
    subscriptions = conn.execute("SELECT SUM(amount) as total FROM subscriptions WHERE user_id=?", (user_id,)).fetchone()['total'] or 0
    conn.close()
    return render_template('dashboard.html', user=user, loans=loans, subscriptions=subscriptions)

@app.route('/apply_loan', methods=['GET','POST'])
def apply_loan():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method=='POST':
        user_id = session['user_id']
        name = request.form['name']
        contact = request.form['contact']
        amount = float(request.form['amount'])
        purpose = request.form['purpose']
        collateral = request.form['collateral']
        home_address = request.form['home_address']
        national_id = request.form['national_id']
        duration_months = int(request.form['duration_months'])

        interest = calc_interest(amount, duration_months)
        principal = amount

        conn = get_db()
        conn.execute("""INSERT INTO loans
            (user_id,name,contact,amount,purpose,collateral,home_address,national_id,duration_months,principal,interest,status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (user_id,name,contact,amount,purpose,collateral,home_address,national_id,duration_months,principal,interest,'pending'))
        conn.commit()
        log_action(user_id, "apply_loan", f"Applied for {amount}")
        conn.close()
        flash("Loan application submitted. You will receive notification.", "success")
        return redirect(url_for('dashboard'))

    return render_template('apply_loan.html')

# Admin API to list pending loans (used by admin GUI)
@app.route('/admin/pending_loans')
def pending_loans():
    conn = get_db()
    rows = conn.execute("SELECT loans.*, users.email, users.phone, users.name FROM loans JOIN users ON loans.user_id=users.id WHERE loans.status='pending'").fetchall()
    conn.close()
    loans = [dict(r) for r in rows]
    return jsonify(loans)

# Admin API to approve/reject a loan
@app.route('/admin/loan_action', methods=['POST'])
def loan_action():
    data = request.json
    loan_id = data.get('loan_id')
    action = data.get('action')  # 'approve' or 'reject'
    admin_user_id = data.get('admin_user_id')  # for audit logs

    conn = get_db()
    loan = conn.execute("SELECT loans.*, users.email, users.phone, users.name FROM loans JOIN users ON loans.user_id=users.id WHERE loans.id=?", (loan_id,)).fetchone()
    if not loan:
        return jsonify({"error":"not found"}), 404

    if action == 'approve':
        conn.execute("UPDATE loans SET status='approved', approved_at=? WHERE id=?", (datetime.utcnow(), loan_id))
        conn.commit()
        phone = loan['phone']
        email = loan['email']
        name = loan['name']
        msg = f"Hello {name}, your loan #{loan_id} for {loan['amount']} has been APPROVED. Principal: {loan['principal']}, Interest: {loan['interest']}"
        send_sms_twilio(phone, msg)
        send_email_smtp(email, "Loan Approved", msg)
        log_action(admin_user_id or 0, "approve_loan", f"Loan {loan_id} approved")
        conn.close()
        return jsonify({"status":"approved"})
    elif action == 'reject':
        conn.execute("UPDATE loans SET status='rejected' WHERE id=?", (loan_id,))
        conn.commit()
        phone = loan['phone']; email = loan['email']; name = loan['name']
        msg = f"Hello {name}, your loan #{loan_id} for {loan['amount']} has been REJECTED. Contact admin."
        send_sms_twilio(phone, msg)
        send_email_smtp(email, "Loan Rejected", msg)
        log_action(admin_user_id or 0, "reject_loan", f"Loan {loan_id} rejected")
        conn.close()
        return jsonify({"status":"rejected"})
    else:
        conn.close()
        return jsonify({"error":"invalid action"}), 400

# Mobile money repayment endpoint (placeholder)
@app.route('/repay', methods=['POST'])
def repay():
    data = request.json
    loan_id = data.get('loan_id')
    amount = float(data.get('amount',0))
    payer = data.get('payer')
    conn = get_db()
    conn.execute("INSERT INTO subscriptions (user_id, amount) VALUES ((SELECT user_id FROM loans WHERE id=?), ?)", (loan_id, amount))
    conn.commit()
    conn.close()
    return jsonify({"status":"ok"})

# Password reset (very basic prototype)
@app.route('/reset_password', methods=['POST'])
def reset_password():
    email = request.form['email']
    new_password = request.form['new_password']
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if not user:
        flash("No such account", "danger")
        return redirect(url_for('login'))
    conn.execute("UPDATE users SET password=? WHERE email=?", (generate_password_hash(new_password), email))
    conn.commit()
    log_action(user['id'], "reset_password", "")
    send_email_smtp(email, "Password Reset", "Your password has been reset.")
    flash("Password reset, please login", "success")
    return redirect(url_for('login'))

# --- Admin extra API endpoints ---
@app.route('/admin/audit_logs')
def admin_audit_logs():
    conn = get_db()
    rows = conn.execute("""
        SELECT a.id, u.email, a.action, a.details, a.created_at
        FROM audit_logs a
        LEFT JOIN users u ON a.user_id = u.id
        ORDER BY a.created_at DESC
        LIMIT 200
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/admin/users')
def admin_users():
    conn = get_db()
    rows = conn.execute("SELECT id, name, email, phone, created_at FROM users ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/admin/delete_user', methods=['POST'])
def admin_delete_user():
    data = request.json
    user_id = data.get('user_id')
    admin_user_id = data.get('admin_user_id')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400
    conn = get_db()
    conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.execute("DELETE FROM loans WHERE user_id=?", (user_id,))
    conn.execute("DELETE FROM audit_logs WHERE user_id=?", (user_id,))
    conn.commit()
    log_action(admin_user_id or 0, "delete_user", f"Deleted user {user_id}")
    conn.close()
    return jsonify({'status': 'deleted'})

# Admin login endpoint and summary
@app.route('/admin/login', methods=['POST'])
def admin_login():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    conn = get_db()
    admin = conn.execute("SELECT * FROM users WHERE email=? AND is_admin=1", (email,)).fetchone()
    conn.close()
    if admin and check_password_hash(admin['password'], password):
        log_action(admin['id'], "admin_login", "Admin logged in")
        return jsonify({'status': 'ok', 'admin_id': admin['id'], 'name': admin['name']})
    else:
        return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/admin/dashboard_summary')
def admin_dashboard_summary():
    conn = get_db()
    total_users = conn.execute("SELECT COUNT(*) FROM users WHERE is_admin=0").fetchone()[0]
    total_loans = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
    approved = conn.execute("SELECT COUNT(*) FROM loans WHERE status='approved'").fetchone()[0]
    rejected = conn.execute("SELECT COUNT(*) FROM loans WHERE status='rejected'").fetchone()[0]
    pending = conn.execute("SELECT COUNT(*) FROM loans WHERE status='pending'").fetchone()[0]
    recent_logs = conn.execute("""
        SELECT a.id, u.email, a.action, a.created_at
        FROM audit_logs a LEFT JOIN users u ON a.user_id = u.id
        ORDER BY a.created_at DESC LIMIT 5
    """).fetchall()
    conn.close()
    return jsonify({
        'users': total_users,
        'loans': total_loans,
        'approved': approved,
        'rejected': rejected,
        'pending': pending,
        'recent_logs': [dict(r) for r in recent_logs]
    })

if __name__ == '__main__':
    app.run(debug=True)