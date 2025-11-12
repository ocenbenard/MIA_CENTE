# seed_admin.py
import sqlite3, os
from werkzeug.security import generate_password_hash
from dotenv import load_dotenv
load_dotenv()

DB = os.getenv("DATABASE", "mia_cente.db")
conn = sqlite3.connect(DB)
c = conn.cursor()
# ensure schema exists
# Seed admin user id=1
c.execute("INSERT OR IGNORE INTO users (id,name,email,phone,password,national_id,home_address,is_admin) VALUES (?,?,?,?,?,?,?,?)",
          (1, "Admin", "admin@mia_cente.local", "+10000000000", generate_password_hash("admin1234"), "ADMIN001", "Farm", 1))
conn.commit()
print("Admin seeded: email=admin@mia_cente.local password=admin1234 (change it)")
conn.close()