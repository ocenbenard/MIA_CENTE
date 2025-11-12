# admin_gui.py
import tkinter as tk
from tkinter import ttk, messagebox
import requests
import os
from dotenv import load_dotenv
load_dotenv()

API_BASE = os.getenv("API_BASE", "http://127.0.0.1:5000")
ADMIN_ID = 1  # seeded admin

class AdminApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MIA_CENTE Admin Dashboard")
        self.geometry("900x600")
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        # Tabs
        self.loan_tab = ttk.Frame(self.notebook)
        self.logs_tab = ttk.Frame(self.notebook)
        self.users_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.loan_tab, text="Loans")
        self.notebook.add(self.logs_tab, text="Audit Logs")
        self.notebook.add(self.users_tab, text="Users")

        self.build_loans_tab()
        self.build_logs_tab()
        self.build_users_tab()

    # --- Loans Tab ---
    def build_loans_tab(self):
        frame = self.loan_tab
        self.loan_tree = ttk.Treeview(frame, columns=("id","name","amount","phone","email","status"), show='headings')
        for col in ("id","name","amount","phone","email","status"):
            self.loan_tree.heading(col, text=col.title())
            self.loan_tree.column(col, width=120)
        self.loan_tree.pack(expand=True, fill='both')
        btns = ttk.Frame(frame)
        btns.pack(fill='x')
        ttk.Button(btns, text="Refresh", command=self.refresh_loans).pack(side='left')
        ttk.Button(btns, text="Approve", command=lambda: self.loan_action('approve')).pack(side='left')
        ttk.Button(btns, text="Reject", command=lambda: self.loan_action('reject')).pack(side='left')
        self.refresh_loans()

    def refresh_loans(self):
        try:
            r = requests.get(f"{API_BASE}/admin/pending_loans", timeout=5)
            loans = r.json()
            for i in self.loan_tree.get_children():
                self.loan_tree.delete(i)
            for loan in loans:
                self.loan_tree.insert('', 'end', values=(loan['id'], loan['name'], loan['amount'], loan['phone'], loan['email'], loan['status']))
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch loans: {e}")

    def loan_action(self, action):
        sel = self.loan_tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Select a loan row first")
            return
        loan_id = self.loan_tree.item(sel[0])['values'][0]
        try:
            payload = {"loan_id": loan_id, "action": action, "admin_user_id": ADMIN_ID}
            r = requests.post(f"{API_BASE}/admin/loan_action", json=payload, timeout=5)
            if r.status_code == 200:
                messagebox.showinfo("Success", f"Loan {action}d successfully.")
                self.refresh_loans()
            else:
                messagebox.showerror("Error", r.text)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # --- Audit Logs Tab ---
    def build_logs_tab(self):
        frame = self.logs_tab
        self.log_tree = ttk.Treeview(frame, columns=("id","email","action","details","created_at"), show='headings')
        for col in ("id","email","action","details","created_at"):
            self.log_tree.heading(col, text=col.title())
            self.log_tree.column(col, width=150)
        self.log_tree.pack(expand=True, fill='both')
        ttk.Button(frame, text="Refresh Logs", command=self.refresh_logs).pack(pady=5)
        self.refresh_logs()

    def refresh_logs(self):
        try:
            r = requests.get(f"{API_BASE}/admin/audit_logs", timeout=5)
            logs = r.json()
            for i in self.log_tree.get_children():
                self.log_tree.delete(i)
            for log in logs:
                self.log_tree.insert('', 'end', values=(log['id'], log['email'], log['action'], log['details'], log['created_at']))
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch logs: {e}")

    # --- Users Tab ---
    def build_users_tab(self):
        frame = self.users_tab
        self.user_tree = ttk.Treeview(frame, columns=("id","name","email","phone","created_at"), show='headings')
        for col in ("id","name","email","phone","created_at"):
            self.user_tree.heading(col, text=col.title())
            self.user_tree.column(col, width=150)
        self.user_tree.pack(expand=True, fill='both')
        btns = ttk.Frame(frame)
        btns.pack(fill='x')
        ttk.Button(btns, text="Refresh Users", command=self.refresh_users).pack(side='left')
        ttk.Button(btns, text="Delete User", command=self.delete_user).pack(side='left')
        self.refresh_users()

    def refresh_users(self):
        try:
            r = requests.get(f"{API_BASE}/admin/users", timeout=5)
            users = r.json()
            for i in self.user_tree.get_children():
                self.user_tree.delete(i)
            for u in users:
                self.user_tree.insert('', 'end', values=(u['id'], u['name'], u['email'], u['phone'], u['created_at']))
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch users: {e}")

    def delete_user(self):
        sel = self.user_tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Select a user first.")
            return
        user_id = self.user_tree.item(sel[0])['values'][0]
        if not messagebox.askyesno("Confirm", f"Delete user #{user_id}? This cannot be undone."):
            return
        try:
            payload = {"user_id": user_id, "admin_user_id": ADMIN_ID}
            r = requests.post(f"{API_BASE}/admin/delete_user", json=payload, timeout=5)
            if r.status_code == 200:
                messagebox.showinfo("Deleted", "User deleted.")
                self.refresh_users()
            else:
                messagebox.showerror("Error", r.text)
        except Exception as e:
            messagebox.showerror("Error", str(e))

if __name__ == '__main__':
    app = AdminApp()
    app.mainloop()