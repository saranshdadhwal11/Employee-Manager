"""
Simple SQL Employee Management Tool
Single file - Run and manage employees with SQL queries
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import os
import hashlib
import pandas as pd
from datetime import datetime


# ============= DATABASE SETUP =============
DB_FILE = "employee.db"


def connect_db():
    """Create/connect to SQLite database."""
    conn = sqlite3.connect(DB_FILE, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    _create_employee_table(conn)
    _create_user_table(conn)
    return conn


def _create_employee_table(conn):
    """Create employee table if it doesn't exist."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS Employee (
            EmpID INTEGER PRIMARY KEY,
            Name TEXT NOT NULL,
            Department TEXT,
            Salary REAL,
            City TEXT,
            DateAdded TEXT
        )
    """)
    conn.commit()


def _create_user_table(conn):
    """Create user table if it doesn't exist."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS Users (
            UserID INTEGER PRIMARY KEY AUTOINCREMENT,
            FullName TEXT NOT NULL,
            Email TEXT UNIQUE NOT NULL,
            PasswordHash TEXT NOT NULL,
            CreatedAt TEXT NOT NULL
        )
    """)
    conn.commit()


def hash_password(password):
    """Return a SHA-256 hash for the password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def register_user(email, password, full_name):
    """Register a new user with email and password."""
    email = (email or "").strip().lower()
    password = (password or "").strip()
    full_name = (full_name or "").strip()

    if not email or not password or not full_name:
        raise ValueError("Full name, email, and password are required")
    if len(password) < 4:
        raise ValueError("Password must be at least 4 characters")

    with connect_db() as conn:
        existing = conn.execute("SELECT 1 FROM Users WHERE Email=?", (email,)).fetchone()
        if existing:
            raise ValueError("An account with this email already exists")

        conn.execute(
            "INSERT INTO Users (FullName, Email, PasswordHash, CreatedAt) VALUES (?, ?, ?, ?)",
            (full_name, email, hash_password(password), datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()

        user = conn.execute(
            "SELECT UserID, FullName, Email FROM Users WHERE Email=?",
            (email,),
        ).fetchone()
        return {"user_id": user["UserID"], "full_name": user["FullName"], "email": user["Email"]}


def authenticate_user(email, password):
    """Authenticate an existing user using email and password."""
    email = (email or "").strip().lower()
    password = (password or "").strip()

    if not email or not password:
        return None

    with connect_db() as conn:
        user = conn.execute(
            "SELECT UserID, FullName, Email FROM Users WHERE Email=? AND PasswordHash=?",
            (email, hash_password(password)),
        ).fetchone()

    if not user:
        return None

    return {"user_id": user["UserID"], "full_name": user["FullName"], "email": user["Email"]}


# ============= QUERY EXECUTION =============
def run_query(query):
    """Execute SQL query on employee database."""
    query = query.strip()
    if not query:
        return pd.DataFrame()

    try:
        normalized = query.lstrip().lower()
        with connect_db() as conn:
            if normalized.startswith("select"):
                return pd.read_sql_query(query, conn)
            conn.executescript(query)
            return pd.read_sql_query("SELECT * FROM Employee", conn)
    except Exception as e:
        raise Exception(f"Query Error: {str(e)}")


# ============= EMPLOYEE MANAGEMENT =============
def add_employee(empid, name, department, salary, city, date_added):
    """Insert a new employee record."""
    with connect_db() as conn:
        conn.execute(
            "INSERT INTO Employee (EmpID, Name, Department, Salary, City, DateAdded) VALUES (?, ?, ?, ?, ?, ?)",
            (empid, name, department, salary, city, date_added),
        )
        conn.commit()

def update_employee(empid, name, department, salary, city, date_added):
    """Update an employee record."""
    with connect_db() as conn:
        conn.execute(
            "UPDATE Employee SET Name=?, Department=?, Salary=?, City=?, DateAdded=? WHERE EmpID=?",
            (name, department, salary, city, date_added, empid),
        )
        conn.commit()

def delete_employee(empid):
    """Delete an employee by EmpID."""
    with connect_db() as conn:
        conn.execute("DELETE FROM Employee WHERE EmpID=?", (empid,))
        conn.commit()

def search_employee(identifier):
    """Search employees by EmpID or text."""
    identifier = str(identifier).strip()
    if not identifier:
        return []

    query_value = f"%{identifier}%"
    with connect_db() as conn:
        if identifier.isdigit():
            cursor = conn.execute(
                "SELECT * FROM Employee WHERE EmpID=? OR Name LIKE ? COLLATE NOCASE OR Department LIKE ? COLLATE NOCASE OR City LIKE ? COLLATE NOCASE",
                (int(identifier), query_value, query_value, query_value),
            )
        else:
            cursor = conn.execute(
                "SELECT * FROM Employee WHERE Name LIKE ? COLLATE NOCASE OR Department LIKE ? COLLATE NOCASE OR City LIKE ? COLLATE NOCASE",
                (query_value, query_value, query_value),
            )
        return cursor.fetchall()

def get_all_employees():
    """Fetch all employees."""
    return run_query("SELECT * FROM Employee")


# ============= SIMPLE GUI =============
class AuthApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sign In / Sign Up")
        self.root.geometry("420x360")
        self.mode = "signin"
        self.setup_ui()

    def setup_ui(self):
        frame = tk.Frame(self.root, padx=24, pady=24)
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="Employee Manager", font=("Arial", 18, "bold")).pack(pady=(0, 10))
        self.title_label = tk.Label(frame, text="Sign In", font=("Arial", 13, "bold"))
        self.title_label.pack(pady=(0, 12))

        self.name_frame = tk.Frame(frame)
        tk.Label(self.name_frame, text="Full Name").pack(anchor="w")
        self.full_name_entry = tk.Entry(self.name_frame, width=30)
        self.full_name_entry.pack(pady=(0, 8))

        tk.Label(frame, text="Email").pack(anchor="w")
        self.email_entry = tk.Entry(frame, width=30)
        self.email_entry.pack(pady=(0, 8))

        tk.Label(frame, text="Password").pack(anchor="w")
        self.password_entry = tk.Entry(frame, width=30, show="*")
        self.password_entry.pack(pady=(0, 12))

        self.submit_button = tk.Button(frame, text="Sign In", width=20, bg="#2196F3", fg="white", command=self.submit_form)
        self.submit_button.pack(pady=6)

        self.toggle_button = tk.Button(frame, text="Create account", width=20, command=self.toggle_mode)
        self.toggle_button.pack()

        self.set_mode("signin")

    def set_mode(self, mode):
        self.mode = mode
        if mode == "signin":
            self.name_frame.pack_forget()
            self.title_label.config(text="Sign In")
            self.submit_button.config(text="Sign In")
            self.toggle_button.config(text="Create account")
        else:
            self.name_frame.pack(fill="x")
            self.title_label.config(text="Create Account")
            self.submit_button.config(text="Sign Up")
            self.toggle_button.config(text="Already have account? Sign In")

    def toggle_mode(self):
        self.set_mode("signup" if self.mode == "signin" else "signin")

    def clear_form(self):
        self.full_name_entry.delete(0, tk.END)
        self.email_entry.delete(0, tk.END)
        self.password_entry.delete(0, tk.END)

    def submit_form(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get().strip()
        full_name = self.full_name_entry.get().strip()

        if self.mode == "signin":
            user = authenticate_user(email, password)
            if user:
                self.root.destroy()
                launch_employee_app(user)
            else:
                messagebox.showerror("Login Failed", "Invalid email or password")
        else:
            try:
                register_user(email, password, full_name)
                messagebox.showinfo("Success", "Account created successfully. Please sign in.")
                self.clear_form()
                self.set_mode("signin")
            except Exception as e:
                messagebox.showerror("Sign Up Error", str(e))


def launch_employee_app(user):
    root = tk.Tk()
    EmployeeApp(root, user)
    root.mainloop()


class EmployeeApp:
    def __init__(self, root, user):
        self.root = root
        self.user = user
        self.root.title(f"Employee Management System - {self.user['full_name']}")
        self.root.geometry("900x600")
        self.current_df = None
        self.setup_ui()

    def setup_ui(self):
        """Build simple UI."""
        # Header
        header = tk.Label(self.root, text=f"Employee Management System - {self.user['full_name']}", font=("Arial", 18, "bold"), bg="#2196F3", fg="white", pady=10)
        header.pack(fill="x")

        # Fixed content layout with left and right panels
        content_frame = tk.Frame(self.root)
        content_frame.pack(fill="both", expand=True)

        # Left Panel - Employee Form
        left_frame = tk.Frame(content_frame, padx=10, pady=10)
        left_frame.pack(side="left", fill="y", padx=10, pady=10)

        tk.Label(left_frame, text="EMPLOYEE FORM", font=("Arial", 12, "bold")).pack()

        tk.Label(left_frame, text="EmpID").pack(anchor="w", pady=(10, 2))
        self.empid_entry = tk.Entry(left_frame, width=20)
        self.empid_entry.pack(anchor="w", pady=(0, 8))

        tk.Label(left_frame, text="Name").pack(anchor="w", pady=(0, 2))
        self.name_entry = tk.Entry(left_frame, width=20)
        self.name_entry.pack(anchor="w", pady=(0, 8))

        tk.Label(left_frame, text="Department").pack(anchor="w", pady=(0, 2))
        self.dept_entry = tk.Entry(left_frame, width=20)
        self.dept_entry.pack(anchor="w", pady=(0, 8))

        tk.Label(left_frame, text="Salary").pack(anchor="w", pady=(0, 2))
        self.salary_entry = tk.Entry(left_frame, width=20)
        self.salary_entry.pack(anchor="w", pady=(0, 8))

        tk.Label(left_frame, text="City").pack(anchor="w", pady=(0, 2))
        self.city_entry = tk.Entry(left_frame, width=20)
        self.city_entry.pack(anchor="w", pady=(0, 8))

        tk.Label(left_frame, text="Date (YYYY-MM-DD)").pack(anchor="w", pady=(0, 2))
        self.date_entry = tk.Entry(left_frame, width=20)
        self.date_entry.pack(anchor="w", pady=(0, 10))
        # Auto-fill with today's date
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        button_width = 16

        tk.Label(left_frame, text="Search Name").pack(anchor="w", pady=(10,2))
        self.search_name_entry = tk.Entry(left_frame, width=20)
        self.search_name_entry.pack(anchor="w", pady=(0,8))
        tk.Button(left_frame, text="SEARCH BY NAME", bg="#FFA000", fg="white", width=button_width, command=self.search_employee_by_name).pack(pady=3)
        # Buttons
        tk.Button(left_frame, text="ADD", bg="green", fg="white", width=button_width, command=self.add_employee_record).pack(pady=3)
        tk.Button(left_frame, text="UPDATE", bg="blue", fg="white", width=button_width, command=self.update_employee_record).pack(pady=3)
        tk.Button(left_frame, text="DELETE", bg="red", fg="white", width=button_width, command=self.delete_employee_record).pack(pady=3)
        tk.Button(left_frame, text="SEARCH", bg="orange", fg="white", width=button_width, command=self.search_employee_record).pack(pady=3)
        tk.Button(left_frame, text="REFRESH", bg="purple", fg="white", width=button_width, command=self.refresh_table).pack(pady=3)
        tk.Button(left_frame, text="EXPORT CSV", bg="#1976D2", fg="white", width=button_width, command=self.export_csv).pack(pady=3)
        tk.Button(left_frame, text="CLEAR", bg="gray", fg="white", width=button_width, command=self.clear_fields).pack(pady=3)
        tk.Label(left_frame, text="CSV columns: EmpID, Name, Department, Salary, City, DateAdded", font=("Arial", 9), fg="#555555", wraplength=180, justify="left").pack(pady=(10,0), anchor="w")

        # Right Panel - SQL Query & Table
        right_frame = tk.Frame(content_frame)
        right_frame.pack(side="right", fill="both", padx=10, pady=10, expand=True)

        tk.Label(right_frame, text="SQL QUERY", font=("Arial", 12, "bold")).pack(anchor="w")
        self.query_text = tk.Text(right_frame, height=5, width=50)
        self.query_text.pack(fill="x", pady=(0, 5))
        self.query_text.insert("1.0", "SELECT * FROM Employee;")

        tk.Button(right_frame, text="RUN QUERY", bg="#FF9800", fg="white", command=self.execute_query).pack(pady=5)

        # Table
        tk.Label(right_frame, text="EMPLOYEE TABLE", font=("Arial", 12, "bold")).pack(anchor="w", pady=(10, 5))
        table_frame = tk.Frame(right_frame)
        table_frame.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(table_frame)
        scrollbar.pack(side="right", fill="y")

        self.table = ttk.Treeview(table_frame, yscrollcommand=scrollbar.set, height=15)
        scrollbar.config(command=self.table.yview)
        self.table.pack(fill="both", expand=True)

        # Load table on startup
        self.refresh_table()

    # ===== EVENT HANDLERS =====
    def add_employee_record(self):
        try:
            empid = int(self.empid_entry.get().strip())
            name = self.name_entry.get().strip()
            dept = self.dept_entry.get().strip()
            salary = float(self.salary_entry.get().strip())
            city = self.city_entry.get().strip()
            date_added = self.date_entry.get().strip()
            
            if not name:
                raise ValueError("Name is required")
            
            add_employee(empid, name, dept, salary, city, date_added)
            messagebox.showinfo("Success", "Employee added successfully")
            self.refresh_table()
            self.clear_fields()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def update_employee_record(self):
        try:
            empid = int(self.empid_entry.get().strip())
            name = self.name_entry.get().strip()
            dept = self.dept_entry.get().strip()
            salary = float(self.salary_entry.get().strip())
            city = self.city_entry.get().strip()
            date_added = self.date_entry.get().strip()
            
            update_employee(empid, name, dept, salary, city, date_added)
            messagebox.showinfo("Success", "Employee updated successfully")
            self.refresh_table()
            self.clear_fields()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_employee_record(self):
        try:
            empid = int(self.empid_entry.get().strip())
            delete_employee(empid)
            messagebox.showinfo("Success", "Employee deleted successfully")
            self.refresh_table()
            self.clear_fields()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def search_employee_record(self):
        search_term = self.empid_entry.get().strip()
        if not search_term:
            messagebox.showwarning("Error", "Enter EmpID or Name to search")
            return

        rows = search_employee(search_term)
        self.display_table_from_rows(rows)

    def search_employee_by_name(self):
        name = self.search_name_entry.get().strip()
        if not name:
            messagebox.showwarning("Error", "Enter Name to search")
            return

        rows = search_employee(name)
        self.display_table_from_rows(rows)

    def refresh_table(self):
        df = get_all_employees()
        self.display_table(df)

    def export_csv(self):
        try:
            df = get_all_employees()
            if df.empty:
                messagebox.showinfo("Export CSV", "No data available to export.")
                return

            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                title="Save Employee Data as CSV",
            )
            if not file_path:
                return

            df = df.copy()
            if "DateAdded" in df.columns:
                df["DateAdded"] = df["DateAdded"].astype(str)

            df.to_csv(file_path, index=False, encoding="utf-8-sig")
            messagebox.showinfo("Export CSV", f"Data saved to {file_path}")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))

    def clear_fields(self):
        self.empid_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)
        self.dept_entry.delete(0, tk.END)
        self.salary_entry.delete(0, tk.END)
        self.city_entry.delete(0, tk.END)
        self.date_entry.delete(0, tk.END)
        try:
            self.search_name_entry.delete(0, tk.END)
        except AttributeError:
            pass
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

    def execute_query(self):
        query = self.query_text.get("1.0", tk.END).strip()
        if not query:
            messagebox.showwarning("Error", "Enter a SQL query")
            return

        try:
            df = run_query(query)
            self.display_table(df)
            messagebox.showinfo("Success", "Query executed")
        except Exception as e:
            messagebox.showerror("SQL Error", str(e))

    def display_table(self, df):
        self.table.delete(*self.table.get_children())
        if df is None or df.empty:
            return

        columns = list(df.columns)
        self.table["columns"] = columns
        self.table["show"] = "headings"

        for col in columns:
            self.table.heading(col, text=col)
            self.table.column(col, width=100, anchor="center")

        for row in df.values.tolist():
            self.table.insert("", tk.END, values=row)

    def display_table_from_rows(self, rows):
        self.table.delete(*self.table.get_children())
        if not rows:
            messagebox.showinfo("Search", "No employees found")
            return

        self.table["columns"] = ["EmpID", "Name", "Department", "Salary", "City", "DateAdded"]
        self.table["show"] = "headings"

        for col in self.table["columns"]:
            self.table.heading(col, text=col)
            self.table.column(col, width=100, anchor="center")

        for row in rows:
            self.table.insert("", tk.END, values=tuple(row))


# ============= MAIN ENTRY POINT =============
if __name__ == "__main__":
    root = tk.Tk()
    app = AuthApp(root)
    root.mainloop()
