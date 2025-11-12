# 🌾 MIA_CENTE — Farmers Group Loan & Subscription System

A minimal, full-stack system for **Ajalo Farmers Group** to manage:
- Member registration & subscriptions
- Passport photo upload
- Loan application and 10% interest calculation
- Admin approval (via Tkinter GUI) with **SMS & Email** notifications
- Mobile money repayment placeholders (M-Pesa / Africa’s Talking)
- Audit logs (user actions tracking)
- Admin user management
- Password reset and authentication

---

## 🧩 Tech Stack

| Component | Technology |
|------------|-------------|
| Frontend (Members) | HTML + CSS + Flask Templates |
| Backend | Flask (Python) |
| Database | SQLite |
| Admin UI | Tkinter |
| Notifications | Twilio (SMS), Gmail SMTP (Email) |
| Payments (optional) | M-Pesa Daraja / Africa’s Talking MOMO |
| Packaging | PyInstaller |
| Testing | pytest |
| Version Control | Git |

---

## ⚙️ Setup Instructions

```bash
# 1️⃣ Clone repo
git clone https://github.com/yourusername/mia_cente.git
cd mia_cente

# 2️⃣ Setup virtualenv
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\Activate.ps1

# 3️⃣ Install dependencies
pip install -r requirements.txt

# 4️⃣ Configure environment variables
cp .env.example .env
# Edit .env to add Twilio, Gmail SMTP, M-Pesa credentials

# 5️⃣ Initialize database & seed admin user
python seed_admin.py

# 6️⃣ Run Flask web app
flask run --host=0.0.0.0 --port=5000
# Visit http://127.0.0.1:5000 or http://<LAN-IP>:5000 on phone

# 7️⃣ Run Admin Desktop GUI
python admin_gui.py
