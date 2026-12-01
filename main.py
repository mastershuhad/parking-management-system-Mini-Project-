import os
import math
import sqlite3
from datetime import datetime
import csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

TOTAL_SPACES = 10  # Total parking capacity

# Hourly rates dictionary by vehicle type (in Rs.)
HOURLY_RATES = {
    "Car": 100.0,
    "Bike": 50.0,
    "Van": 120.0,
    "Three-Wheeler": 60.0,
    "SUV": 120.0
}
DEFAULT_HOURLY_RATE = 100.0

# Database path beside the python script
FOLDER = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(FOLDER, "parking.db")

# DATABASE OPERATIONS
def get_db_connection():
    #Create and return a database connection.
    conn = sqlite3.connect(DATABASE)
    return conn


def init_database():
    #Initialize the parking table if it does not already exist.
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS parking (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_number TEXT,
            vehicle_type TEXT,
            parking_space INTEGER,
            entry_time TEXT,
            exit_time TEXT,
            fee REAL,
            status TEXT
        )
        """)
        conn.commit()
        conn.close()
        print("Database initialized successfully.")
    except sqlite3.Error as error:
        print(f"Database error during initialization: {error}")


def get_occupied_spaces():
    """Return a dictionary mapping space_number -> vehicle_number for all parked vehicles."""
    occupied = {}
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT parking_space, vehicle_number 
            FROM parking 
            WHERE status = 'Parked'
        """)
        rows = cursor.fetchall()
        for space, veh_num in rows:
            occupied[space] = veh_num
        conn.close()
    except sqlite3.Error as error:
        print(f"Error fetching occupied spaces: {error}")
    return occupied


def find_first_available_space():
    """Find and return the lowest available space number (1 to TOTAL_SPACES), or None if full."""
    occupied = get_occupied_spaces()
    for space in range(1, TOTAL_SPACES + 1):
        if space not in occupied:
            return space
    return None


def is_vehicle_already_parked(vehicle_number):
    """Check if a vehicle is already parked inside the parking lot."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id FROM parking 
            WHERE UPPER(vehicle_number) = UPPER(?) AND status = 'Parked'
        """, (vehicle_number.strip(),))
        record = cursor.fetchone()
        conn.close()
        return record is not None
    except sqlite3.Error as error:
        print(f"Error checking active vehicle: {error}")
        return False

# BUSINESS LOGIC / FEE CALCULATION
def calculate_duration_and_fee(entry_time_str, exit_time_str, vehicle_type):
    """
    Calculate duration (hours, minutes, seconds), billable hours, and fee.
    Rule: Minimum 1 hour fee; ceiling rule for subsequent hours.
    """
    time_format = "%Y-%m-%d %H:%M:%S"
    entry_dt = datetime.strptime(entry_time_str, time_format)
    exit_dt = datetime.strptime(exit_time_str, time_format)

    # Ensure duration is not negative
    total_seconds = max(0, int((exit_dt - entry_dt).total_seconds()))
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60

    duration_str = f"{hours}h {minutes}m {seconds}s"

    # Billable hours calculation: minimum 1 hour, then rounded up to next full hour
    hours_float = total_seconds / 3600.0
    billable_hours = math.ceil(hours_float)
    if billable_hours < 1:
        billable_hours = 1

    rate = HOURLY_RATES.get(vehicle_type, DEFAULT_HOURLY_RATE)
    fee = round(billable_hours * rate, 2)

    return {
        "duration_str": duration_str,
        "total_seconds": total_seconds,
        "billable_hours": billable_hours,
        "hourly_rate": rate,
        "fee": fee
    }


# GUI APPLICATION (TKINTER)
class ParkingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vehicle Parking Management System - Group 06")
        self.root.geometry("1020x680")
        self.root.minsize(980, 640)

        # Apply a clean, modern ttk theme
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        # Configure custom styles
        self.configure_styles()

        # Initialize slot grid badges mapping
        self.slot_badge_widgets = {}

        # Build Main UI Layout
        self.build_header()
        self.build_notebook()

        # Populate tables and update slots
        self.refresh_all_views()
        self.update_live_clock()

    def configure_styles(self):
        """Configure ttk styles for a modern desktop look."""
        self.style.configure(".", font=("Segoe UI", 10))
        self.style.configure("Header.TFrame", background="#1e293b")
        self.style.configure("HeaderTitle.TLabel", background="#1e293b", foreground="#ffffff", font=("Segoe UI", 16, "bold"))
        self.style.configure("HeaderSubtitle.TLabel", background="#1e293b", foreground="#94a3b8", font=("Segoe UI", 9))
        self.style.configure("HeaderClock.TLabel", background="#1e293b", foreground="#38bdf8", font=("Segoe UI", 11, "bold"))

        self.style.configure("Card.TLabelframe", padding=10)
        self.style.configure("Card.TLabelframe.Label", font=("Segoe UI", 10, "bold"), foreground="#0f172a")

        self.style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), background="#0284c7", foreground="#ffffff")
        self.style.map("Primary.TButton", background=[("active", "#0369a1")])

        self.style.configure("Success.TButton", font=("Segoe UI", 10, "bold"), background="#16a34a", foreground="#ffffff")
        self.style.map("Success.TButton", background=[("active", "#15803d")])

        self.style.configure("Warning.TButton", font=("Segoe UI", 10, "bold"), background="#ea580c", foreground="#ffffff")
        self.style.map("Warning.TButton", background=[("active", "#c2410c")])

        self.style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        self.style.configure("Treeview", rowheight=26, font=("Segoe UI", 9))

    def build_header(self):
        """Build top banner with title, course details, and real-time clock."""
        header_frame = ttk.Frame(self.root, style="Header.TFrame", padding=(15, 12))
        header_frame.pack(fill=tk.X, side=tk.TOP)

        title_box = ttk.Frame(header_frame, style="Header.TFrame")
        title_box.pack(side=tk.LEFT, fill=tk.Y)

        title_lbl = ttk.Label(
            title_box,
            text="Vehicle Parking Management System",
            style="HeaderTitle.TLabel"
        )
        title_lbl.pack(anchor="w")

        subtitle_lbl = ttk.Label(
            title_box,
            text="COMP 21034 | Python Programming Certificate Course | Group 06",
            style="HeaderSubtitle.TLabel"
        )
        subtitle_lbl.pack(anchor="w")

        # Live Clock
        self.clock_lbl = ttk.Label(header_frame, text="", style="HeaderClock.TLabel")
        self.clock_lbl.pack(side=tk.RIGHT, anchor="e")

    def update_live_clock(self):
        """Update live clock in the header every second."""
        now_str = datetime.now().strftime("%Y-%m-%d  %I:%M:%S %p")
        self.clock_lbl.config(text=f"Live Time: {now_str}")
        self.root.after(1000, self.update_live_clock)

    def build_notebook(self):
        """Create tabbed interface: Operations, History & Daily Summary."""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        # Tab 1: Operations Dashboard
        self.tab_operations = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_operations, text="  Parking Operations (Entry / Exit)  ")
        self.build_tab_operations()

        # Tab 2: All Records & Search
        self.tab_history = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_history, text="  Parking Records & History  ")
        self.build_tab_history()

        # Tab 3: Daily Summary & Financials
        self.tab_summary = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_summary, text="  Daily Summary & Reports  ")
        self.build_tab_summary()

    # TAB 1: OPERATIONS (ENTRY, EXIT, SLOTS, ACTIVE TABLE)
    def build_tab_operations(self):
        """Layout for parking entry, exit, live slot map, and active table."""
        # Main split container: Left panel (Forms), Right panel (Status & Table)
        paned = ttk.PanedWindow(self.tab_operations, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        left_frame = ttk.Frame(paned, width=340)
        right_frame = ttk.Frame(paned)
        paned.add(left_frame, weight=1)
        paned.add(right_frame, weight=3)

        # --- LEFT PANEL: ENTRY & EXIT FORMS ---
        # Card 1: Vehicle Entry
        entry_card = ttk.LabelFrame(left_frame, text="Vehicle Entry (Park)", style="Card.TLabelframe")
        entry_card.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(entry_card, text="Vehicle Reg. Number:").pack(anchor="w", pady=(2, 2))
        self.entry_veh_num = ttk.Entry(entry_card, font=("Segoe UI", 11))
        self.entry_veh_num.pack(fill=tk.X, pady=(0, 8))
        self.entry_veh_num.bind("<Return>", lambda event: self.handle_park_vehicle())

        ttk.Label(entry_card, text="Vehicle Type:").pack(anchor="w", pady=(2, 2))
        self.cb_veh_type = ttk.Combobox(
            entry_card,
            values=list(HOURLY_RATES.keys()),
            state="readonly",
            font=("Segoe UI", 10)
        )
        self.cb_veh_type.set("Car")
        self.cb_veh_type.pack(fill=tk.X, pady=(0, 8))

        entry_btn_frame = ttk.Frame(entry_card)
        entry_btn_frame.pack(fill=tk.X, pady=4)

        btn_park = ttk.Button(
            entry_btn_frame,
            text="Park Vehicle",
            style="Primary.TButton",
            command=self.handle_park_vehicle
        )
        btn_park.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        btn_clear_entry = ttk.Button(
            entry_btn_frame,
            text="Clear",
            command=self.clear_entry_inputs
        )
        btn_clear_entry.pack(side=tk.RIGHT, padx=(4, 0))

        # Card 2: Vehicle Exit
        exit_card = ttk.LabelFrame(left_frame, text="Vehicle Exit & Billing", style="Card.TLabelframe")
        exit_card.pack(fill=tk.X, padx=5, pady=8)

        ttk.Label(exit_card, text="Select from table or enter Reg. No:").pack(anchor="w", pady=(2, 2))
        self.entry_exit_query = ttk.Entry(exit_card, font=("Segoe UI", 11))
        self.entry_exit_query.pack(fill=tk.X, pady=(0, 8))
        self.entry_exit_query.bind("<Return>", lambda event: self.handle_exit_vehicle())

        btn_exit = ttk.Button(
            exit_card,
            text="Process Exit & Generate Bill",
            style="Warning.TButton",
            command=self.handle_exit_vehicle
        )
        btn_exit.pack(fill=tk.X, pady=4)

        # Card 3: Search Active Vehicles
        search_card = ttk.LabelFrame(left_frame, text="Quick Search Active Vehicles", style="Card.TLabelframe")
        search_card.pack(fill=tk.X, padx=5, pady=5)

        self.entry_search_active = ttk.Entry(search_card, font=("Segoe UI", 10))
        self.entry_search_active.pack(fill=tk.X, pady=(2, 6))
        self.entry_search_active.bind("<KeyRelease>", lambda event: self.filter_active_table())

        search_btn_box = ttk.Frame(search_card)
        search_btn_box.pack(fill=tk.X)

        btn_search = ttk.Button(search_btn_box, text="Search", command=self.filter_active_table)
        btn_search.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 3))

        btn_reset_search = ttk.Button(search_btn_box, text="Show All", command=self.reset_active_search)
        btn_reset_search.pack(side=tk.RIGHT, padx=(3, 0))

        # --- RIGHT PANEL: STATUS, SLOTS MAP & ACTIVE TABLE ---
        # Parking Space Availability Indicator Bar
        status_bar_frame = ttk.Frame(right_frame)
        status_bar_frame.pack(fill=tk.X, padx=5, pady=(2, 6))

        self.lbl_stat_total = tk.Label(
            status_bar_frame,
            text=f"Total Capacity: {TOTAL_SPACES}",
            font=("Segoe UI", 10, "bold"),
            bg="#f1f5f9", fg="#334155",
            padx=10, pady=5, relief=tk.GROOVE
        )
        self.lbl_stat_total.pack(side=tk.LEFT, padx=(0, 6))

        self.lbl_stat_occupied = tk.Label(
            status_bar_frame,
            text="Occupied: 0",
            font=("Segoe UI", 10, "bold"),
            bg="#fee2e2", fg="#991b1b",
            padx=10, pady=5, relief=tk.GROOVE
        )
        self.lbl_stat_occupied.pack(side=tk.LEFT, padx=6)

        self.lbl_stat_free = tk.Label(
            status_bar_frame,
            text=f"Available: {TOTAL_SPACES}",
            font=("Segoe UI", 10, "bold"),
            bg="#dcfce7", fg="#166534",
            padx=10, pady=5, relief=tk.GROOVE
        )
        self.lbl_stat_free.pack(side=tk.LEFT, padx=6)

        # Parking Slot Visual Grid
        slot_frame = ttk.LabelFrame(right_frame, text="Parking Slots Visual Layout", style="Card.TLabelframe")
        slot_frame.pack(fill=tk.X, padx=5, pady=4)

        # Create 10 slot badges (2 rows of 5)
        for space_idx in range(1, TOTAL_SPACES + 1):
            row = (space_idx - 1) // 5
            col = (space_idx - 1) % 5
            badge = tk.Label(
                slot_frame,
                text=f"Slot {space_idx}\n[Free]",
                font=("Segoe UI", 9, "bold"),
                bg="#e2e8f0",
                fg="#334155",
                width=13,
                height=2,
                relief=tk.RIDGE,
                cursor="hand2"
            )
            badge.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")
            badge.bind("<Button-1>", lambda event, s=space_idx: self.handle_slot_click(s))
            self.slot_badge_widgets[space_idx] = badge
            slot_frame.grid_columnconfigure(col, weight=1)

        # Active Parked Vehicles Table
        table_frame = ttk.LabelFrame(right_frame, text="Currently Parked Vehicles", style="Card.TLabelframe")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=(6, 2))

        columns = ("id", "space", "vehicle", "type", "entry_time", "status")
        self.tree_active = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")

        self.tree_active.heading("id", text="ID")
        self.tree_active.heading("space", text="Slot #")
        self.tree_active.heading("vehicle", text="Vehicle Number")
        self.tree_active.heading("type", text="Type")
        self.tree_active.heading("entry_time", text="Entry Time")
        self.tree_active.heading("status", text="Status")

        self.tree_active.column("id", width=45, anchor="center")
        self.tree_active.column("space", width=65, anchor="center")
        self.tree_active.column("vehicle", width=140, anchor="center")
        self.tree_active.column("type", width=95, anchor="center")
        self.tree_active.column("entry_time", width=160, anchor="center")
        self.tree_active.column("status", width=85, anchor="center")

        scrollbar_active = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree_active.yview)
        self.tree_active.configure(yscrollcommand=scrollbar_active.set)

        self.tree_active.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_active.pack(side=tk.RIGHT, fill=tk.Y)

        # Single click selects row and auto-fills exit input
        self.tree_active.bind("<<TreeviewSelect>>", self.on_active_row_select)

    def handle_slot_click(self, space_num):
        """When user clicks a slot badge, if occupied, select it for exit."""
        occupied = get_occupied_spaces()
        if space_num in occupied:
            veh_num = occupied[space_num]
            self.entry_exit_query.delete(0, tk.END)
            self.entry_exit_query.insert(0, veh_num)
            messagebox.showinfo("Slot Selected", f"Slot {space_num} selected with vehicle {veh_num}.\nReady for exit processing.")
        else:
            messagebox.showinfo("Slot Status", f"Slot {space_num} is currently FREE and available.")

    def on_active_row_select(self, event):
        """Auto-populate the exit query entry when an active record is selected."""
        selected_item = self.tree_active.selection()
        if selected_item:
            values = self.tree_active.item(selected_item[0], "values")
            if values:
                veh_num = values[2]
                self.entry_exit_query.delete(0, tk.END)
                self.entry_exit_query.insert(0, veh_num)

    def clear_entry_inputs(self):
        """Clear entry inputs."""
        self.entry_veh_num.delete(0, tk.END)
        self.cb_veh_type.set("Car")

    # CORE OPERATIONS (PARK & EXIT LOGIC)
    def handle_park_vehicle(self):
        """Process vehicle entry into parking lot."""
        vehicle_number = self.entry_veh_num.get().strip().upper()
        vehicle_type = self.cb_veh_type.get().strip()

        # Step 1: Validate input fields
        if not vehicle_number:
            messagebox.showwarning("Validation Error", "Please enter a valid vehicle registration number.")
            self.entry_veh_num.focus_set()
            return

        if not vehicle_type:
            messagebox.showwarning("Validation Error", "Please select a vehicle type.")
            return

        # Step 2: Check if vehicle is already parked inside
        if is_vehicle_already_parked(vehicle_number):
            messagebox.showerror(
                "Duplicate Entry Rejected",
                f"Vehicle '{vehicle_number}' is ALREADY currently parked in the parking lot!\n"
                "A vehicle cannot enter twice without exiting first."
            )
            return

        # Step 3: Check if parking lot is full
        allocated_space = find_first_available_space()
        if allocated_space is None:
            messagebox.showerror(
                "Parking Full",
                f"Cannot park vehicle. The parking area is FULL ({TOTAL_SPACES}/{TOTAL_SPACES} spaces occupied).\n"
                "Please wait until a vehicle exits."
            )
            return

        # Step 4: Record entry in database
        entry_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO parking (vehicle_number, vehicle_type, parking_space, entry_time, exit_time, fee, status)
                VALUES (?, ?, ?, ?, NULL, 0.0, 'Parked')
            """, (vehicle_number, vehicle_type, allocated_space, entry_time))
            conn.commit()
            conn.close()

            messagebox.showinfo(
                "Vehicle Parked Successfully",
                f"Vehicle: {vehicle_number}\n"
                f"Type: {vehicle_type}\n"
                f"Assigned Space: Slot {allocated_space}\n"
                f"Entry Time: {entry_time}"
            )

            # Clear entry form and refresh views
            self.clear_entry_inputs()
            self.refresh_all_views()

        except sqlite3.Error as error:
            messagebox.showerror("Database Error", f"Failed to record vehicle entry: {error}")

    def handle_exit_vehicle(self):
        """Process vehicle exit, compute duration/fee, show bill receipt, and free space."""
        query = self.entry_exit_query.get().strip().upper()

        if not query:
            messagebox.showwarning("Input Required", "Please select or enter the vehicle registration number to exit.")
            self.entry_exit_query.focus_set()
            return

        # Search for active parked record matching the query (by vehicle number or slot)
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Check if query is an integer slot number or a registration number
            if query.isdigit():
                cursor.execute("""
                    SELECT id, vehicle_number, vehicle_type, parking_space, entry_time 
                    FROM parking 
                    WHERE parking_space = ? AND status = 'Parked'
                """, (int(query),))
            else:
                cursor.execute("""
                    SELECT id, vehicle_number, vehicle_type, parking_space, entry_time 
                    FROM parking 
                    WHERE UPPER(vehicle_number) = ? AND status = 'Parked'
                """, (query,))

            record = cursor.fetchone()
            conn.close()

            if not record:
                messagebox.showerror(
                    "Vehicle Not Found",
                    f"No active parked vehicle found matching '{query}'.\n"
                    "Make sure the vehicle has been recorded as 'Parked'."
                )
                return

            record_id, veh_num, veh_type, space_num, entry_time = record

            # Calculate exit time, duration and fee
            exit_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            billing_data = calculate_duration_and_fee(entry_time, exit_time, veh_type)

            # Display confirmation dialog before exiting
            confirm = messagebox.askyesno(
                "Confirm Vehicle Exit",
                f"Confirm Exit for Vehicle: {veh_num}\n"
                f"Slot: {space_num}\n"
                f"Parked Duration: {billing_data['duration_str']}\n"
                f"Billable Hours: {billing_data['billable_hours']} hr(s)\n"
                f"Hourly Rate: Rs. {billing_data['hourly_rate']:.2f}\n"
                f"Total Fee: Rs. {billing_data['fee']:.2f}\n\n"
                "Proceed to process exit and print bill?"
            )

            if not confirm:
                return

            # Update database record
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE parking 
                SET exit_time = ?, fee = ?, status = 'Exited'
                WHERE id = ?
            """, (exit_time, billing_data["fee"], record_id))
            conn.commit()
            conn.close()

            # Package full receipt data
            receipt_info = {
                "receipt_id": record_id,
                "vehicle_number": veh_num,
                "vehicle_type": veh_type,
                "space_number": space_num,
                "entry_time": entry_time,
                "exit_time": exit_time,
                "duration_str": billing_data["duration_str"],
                "billable_hours": billing_data["billable_hours"],
                "hourly_rate": billing_data["hourly_rate"],
                "fee": billing_data["fee"]
            }

            # Clear query input and refresh views
            self.entry_exit_query.delete(0, tk.END)
            self.refresh_all_views()

            # Open Bill Receipt Window
            self.show_bill_receipt_window(receipt_info)

        except sqlite3.Error as error:
            messagebox.showerror("Database Error", f"Failed to process exit: {error}")

    def show_bill_receipt_window(self, receipt):
        """Display a formatted parking bill receipt modal window with save/print feature."""
        bill_win = tk.Toplevel(self.root)
        bill_win.title("Parking Fee Receipt - Group 06")
        bill_win.geometry("450x540")
        bill_win.resizable(False, False)
        bill_win.grab_set()  # Make window modal

        # Container
        content = ttk.Frame(bill_win, padding=15)
        content.pack(fill=tk.BOTH, expand=True)

        header_lbl = tk.Label(
            content,
            text="PARKING RECEIPT / BILL",
            font=("Segoe UI", 14, "bold"),
            fg="#0f172a"
        )
        header_lbl.pack(pady=(0, 2))

        sub_lbl = tk.Label(
            content,
            text="Vehicle Parking Management System (COMP 21034)",
            font=("Segoe UI", 9),
            fg="#64748b"
        )
        sub_lbl.pack(pady=(0, 10))

        # Divider line
        ttk.Separator(content, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)

        # Receipt details in monospaced or structured format
        receipt_text = (
            f" Receipt No      : #{receipt['receipt_id']:05d}\n"
            f" Date & Time     : {receipt['exit_time']}\n"
            f" ----------------------------------------\n"
            f" Vehicle Reg No  : {receipt['vehicle_number']}\n"
            f" Vehicle Type    : {receipt['vehicle_type']}\n"
            f" Allocated Space : Slot {receipt['space_number']}\n"
            f" ----------------------------------------\n"
            f" Entry Timestamp : {receipt['entry_time']}\n"
            f" Exit Timestamp  : {receipt['exit_time']}\n"
            f" Parked Duration : {receipt['duration_str']}\n"
            f" Billable Hours  : {receipt['billable_hours']} Hour(s)\n"
            f" Rate Per Hour   : Rs. {receipt['hourly_rate']:.2f}\n"
            f" ----------------------------------------\n"
            f" TOTAL AMOUNT    : Rs. {receipt['fee']:.2f}\n"
            f" Payment Status  : PAID / COMPLETED\n"
            f" ----------------------------------------\n"
            f" Thank you for using our parking facility!\n"
        )

        txt_box = tk.Text(content, font=("Consolas", 10), height=17, width=46, relief=tk.SOLID, borderwidth=1)
        txt_box.pack(pady=8, fill=tk.BOTH, expand=True)
        txt_box.insert(tk.END, receipt_text)
        txt_box.config(state=tk.DISABLED)

        # Action buttons
        btn_box = ttk.Frame(content)
        btn_box.pack(fill=tk.X, pady=(10, 0))

        def save_receipt_to_file():
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text File", "*.txt")],
                initialfile=f"Receipt_{receipt['vehicle_number']}_{receipt['receipt_id']}.txt",
                title="Save Receipt As"
            )
            if filename:
                try:
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(receipt_text)
                    messagebox.showinfo("Saved", f"Receipt saved successfully to:\n{filename}")
                except Exception as ex:
                    messagebox.showerror("Error", f"Failed to save receipt: {ex}")

        btn_save = ttk.Button(btn_box, text="Save Receipt as Text", style="Primary.TButton", command=save_receipt_to_file)
        btn_save.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        btn_close = ttk.Button(btn_box, text="Close", command=bill_win.destroy)
        btn_close.pack(side=tk.RIGHT, padx=(5, 0))

    # TAB 2: RECORDS & SEARCH HISTORY
    def build_tab_history(self):
        """Layout for full records history, filtering, search and CSV export."""
        top_filter_bar = ttk.Frame(self.tab_history)
        top_filter_bar.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(top_filter_bar, text="Filter Status:").pack(side=tk.LEFT, padx=(0, 4))
        self.cb_filter_status = ttk.Combobox(
            top_filter_bar,
            values=["All", "Parked", "Exited"],
            state="readonly",
            width=10
        )
        self.cb_filter_status.set("All")
        self.cb_filter_status.pack(side=tk.LEFT, padx=(0, 12))
        self.cb_filter_status.bind("<<ComboboxSelected>>", lambda event: self.filter_history_table())

        ttk.Label(top_filter_bar, text="Search Vehicle:").pack(side=tk.LEFT, padx=(0, 4))
        self.entry_search_hist = ttk.Entry(top_filter_bar, width=16)
        self.entry_search_hist.pack(side=tk.LEFT, padx=(0, 8))
        self.entry_search_hist.bind("<KeyRelease>", lambda event: self.filter_history_table())

        btn_search_hist = ttk.Button(top_filter_bar, text="Search", command=self.filter_history_table)
        btn_search_hist.pack(side=tk.LEFT, padx=(0, 4))

        btn_reset_hist = ttk.Button(top_filter_bar, text="Reset", command=self.reset_history_filters)
        btn_reset_hist.pack(side=tk.LEFT, padx=(0, 12))

        btn_export_csv = ttk.Button(
            top_filter_bar,
            text="Export to CSV",
            style="Success.TButton",
            command=self.export_records_to_csv
        )
        btn_export_csv.pack(side=tk.RIGHT, padx=4)

        # Full Records Treeview
        tree_container = ttk.Frame(self.tab_history)
        tree_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        columns = ("id", "space", "vehicle", "type", "entry_time", "exit_time", "fee", "status")
        self.tree_history = ttk.Treeview(tree_container, columns=columns, show="headings")

        self.tree_history.heading("id", text="ID")
        self.tree_history.heading("space", text="Slot")
        self.tree_history.heading("vehicle", text="Vehicle Number")
        self.tree_history.heading("type", text="Type")
        self.tree_history.heading("entry_time", text="Entry Time")
        self.tree_history.heading("exit_time", text="Exit Time")
        self.tree_history.heading("fee", text="Fee (Rs.)")
        self.tree_history.heading("status", text="Status")

        self.tree_history.column("id", width=45, anchor="center")
        self.tree_history.column("space", width=50, anchor="center")
        self.tree_history.column("vehicle", width=130, anchor="center")
        self.tree_history.column("type", width=95, anchor="center")
        self.tree_history.column("entry_time", width=150, anchor="center")
        self.tree_history.column("exit_time", width=150, anchor="center")
        self.tree_history.column("fee", width=85, anchor="e")
        self.tree_history.column("status", width=80, anchor="center")

        scroll_y = ttk.Scrollbar(tree_container, orient=tk.VERTICAL, command=self.tree_history.yview)
        scroll_x = ttk.Scrollbar(tree_container, orient=tk.HORIZONTAL, command=self.tree_history.xview)
        self.tree_history.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree_history.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

    def reset_history_filters(self):
        """Reset filters in records history tab."""
        self.cb_filter_status.set("All")
        self.entry_search_hist.delete(0, tk.END)
        self.filter_history_table()

    def filter_history_table(self):
        """Filter the history table based on status and search query."""
        status_filter = self.cb_filter_status.get()
        search_query = self.entry_search_hist.get().strip().upper()

        query = "SELECT id, parking_space, vehicle_number, vehicle_type, entry_time, exit_time, fee, status FROM parking WHERE 1=1"
        params = []

        if status_filter != "All":
            query += " AND status = ?"
            params.append(status_filter)

        if search_query:
            query += " AND UPPER(vehicle_number) LIKE ?"
            params.append(f"%{search_query}%")

        query += " ORDER BY id DESC"

        self.tree_history.delete(*self.tree_history.get_children())
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()

            for row in rows:
                rec_id, space, veh, v_type, ent, ext, fee, st = row
                ext_display = ext if ext else "-"
                fee_display = f"{fee:.2f}" if fee is not None else "0.00"
                self.tree_history.insert("", tk.END, values=(rec_id, space, veh, v_type, ent, ext_display, fee_display, st))

        except sqlite3.Error as error:
            print(f"Error filtering history table: {error}")

    def export_records_to_csv(self):
        """Export all or filtered records to a CSV file."""
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            initialfile=f"Parking_Records_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            title="Export Parking Records"
        )
        if not filename:
            return

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, parking_space, vehicle_number, vehicle_type, entry_time, exit_time, fee, status FROM parking ORDER BY id ASC")
            rows = cursor.fetchall()
            conn.close()

            with open(filename, "w", newline="", encoding="utf-8") as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(["Record ID", "Parking Space", "Vehicle Number", "Vehicle Type", "Entry Time", "Exit Time", "Fee (Rs.)", "Status"])
                for row in rows:
                    writer.writerow(row)

            messagebox.showinfo("Export Successful", f"Successfully exported {len(rows)} records to:\n{filename}")
        except Exception as ex:
            messagebox.showerror("Export Failed", f"Failed to export records: {ex}")

    # TAB 3: DAILY SUMMARY & FINANCIAL REPORTS
    def build_tab_summary(self):
        """Layout for daily revenue totals, session count, and category breakdown."""
        top_bar = ttk.Frame(self.tab_summary)
        top_bar.pack(fill=tk.X, padx=5, pady=6)

        ttk.Label(top_bar, text="Select Summary Date (YYYY-MM-DD):", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=(0, 6))
        
        self.entry_summary_date = ttk.Entry(top_bar, width=14, font=("Segoe UI", 10))
        self.entry_summary_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.entry_summary_date.pack(side=tk.LEFT, padx=(0, 8))

        btn_calc_summary = ttk.Button(
            top_bar,
            text="Generate Daily Summary",
            style="Primary.TButton",
            command=self.generate_daily_summary
        )
        btn_calc_summary.pack(side=tk.LEFT, padx=(0, 6))

        btn_today = ttk.Button(
            top_bar,
            text="Set to Today",
            command=lambda: [self.entry_summary_date.delete(0, tk.END), self.entry_summary_date.insert(0, datetime.now().strftime("%Y-%m-%d")), self.generate_daily_summary()]
        )
        btn_today.pack(side=tk.LEFT)

        # Summary Metric Cards Frame
        cards_frame = ttk.Frame(self.tab_summary)
        cards_frame.pack(fill=tk.X, padx=5, pady=8)

        # Metric 1: Total Completed Sessions
        self.card_completed = tk.Label(
            cards_frame,
            text="Completed Sessions\n0",
            font=("Segoe UI", 11, "bold"),
            bg="#e0f2fe", fg="#0369a1",
            relief=tk.GROOVE, padx=15, pady=10
        )
        self.card_completed.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        # Metric 2: Total Revenue
        self.card_revenue = tk.Label(
            cards_frame,
            text="Total Revenue\nRs. 0.00",
            font=("Segoe UI", 11, "bold"),
            bg="#dcfce7", fg="#15803d",
            relief=tk.GROOVE, padx=15, pady=10
        )
        self.card_revenue.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        # Metric 3: Active Vehicles
        self.card_active = tk.Label(
            cards_frame,
            text="Active Parked\n0",
            font=("Segoe UI", 11, "bold"),
            bg="#fef3c7", fg="#b45309",
            relief=tk.GROOVE, padx=15, pady=10
        )
        self.card_active.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        # Category Breakdown & Completed Exits Split View
        bot_paned = ttk.PanedWindow(self.tab_summary, orient=tk.HORIZONTAL)
        bot_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left: Vehicle Type Breakdown
        breakdown_frame = ttk.LabelFrame(bot_paned, text="Breakdown by Vehicle Type", style="Card.TLabelframe", width=320)
        bot_paned.add(breakdown_frame, weight=1)

        self.txt_breakdown = tk.Text(breakdown_frame, font=("Segoe UI", 10), relief=tk.FLAT, bg="#f8fafc", padx=8, pady=8)
        self.txt_breakdown.pack(fill=tk.BOTH, expand=True)

        # Right: Completed Sessions Table for Date
        daily_table_frame = ttk.LabelFrame(bot_paned, text="Completed Sessions for Selected Date", style="Card.TLabelframe")
        bot_paned.add(daily_table_frame, weight=2)

        cols = ("id", "veh", "type", "space", "entry", "exit", "fee")
        self.tree_daily = ttk.Treeview(daily_table_frame, columns=cols, show="headings")

        self.tree_daily.heading("id", text="ID")
        self.tree_daily.heading("veh", text="Vehicle No")
        self.tree_daily.heading("type", text="Type")
        self.tree_daily.heading("space", text="Slot")
        self.tree_daily.heading("entry", text="Entry Time")
        self.tree_daily.heading("exit", text="Exit Time")
        self.tree_daily.heading("fee", text="Fee (Rs.)")

        self.tree_daily.column("id", width=40, anchor="center")
        self.tree_daily.column("veh", width=120, anchor="center")
        self.tree_daily.column("type", width=90, anchor="center")
        self.tree_daily.column("space", width=45, anchor="center")
        self.tree_daily.column("entry", width=140, anchor="center")
        self.tree_daily.column("exit", width=140, anchor="center")
        self.tree_daily.column("fee", width=80, anchor="e")

        scroll_daily = ttk.Scrollbar(daily_table_frame, orient=tk.VERTICAL, command=self.tree_daily.yview)
        self.tree_daily.configure(yscrollcommand=scroll_daily.set)

        self.tree_daily.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_daily.pack(side=tk.RIGHT, fill=tk.Y)

    def generate_daily_summary(self):
        """Fetch and calculate totals for completed sessions on the chosen date."""
        target_date = self.entry_summary_date.get().strip()

        # Validate date format YYYY-MM-DD
        try:
            datetime.strptime(target_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Please enter a valid date in the format YYYY-MM-DD.")
            return

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            # Query completed sessions on that date (matching exit date)
            cursor.execute("""
                SELECT id, vehicle_number, vehicle_type, parking_space, entry_time, exit_time, fee
                FROM parking
                WHERE status = 'Exited' AND substr(exit_time, 1, 10) = ?
                ORDER BY exit_time ASC
            """, (target_date,))
            completed_rows = cursor.fetchall()

            # Query currently active count
            cursor.execute("SELECT COUNT(*) FROM parking WHERE status = 'Parked'")
            active_count = cursor.fetchone()[0]

            conn.close()

            # Clear daily table
            self.tree_daily.delete(*self.tree_daily.get_children())

            total_fee = 0.0
            type_counts = {}
            type_fees = {}

            for row in completed_rows:
                rec_id, veh, v_type, space, ent, ext, fee = row
                fee_val = float(fee) if fee else 0.0
                total_fee += fee_val

                # Category aggregations
                type_counts[v_type] = type_counts.get(v_type, 0) + 1
                type_fees[v_type] = type_fees.get(v_type, 0.0) + fee_val

                self.tree_daily.insert("", tk.END, values=(rec_id, veh, v_type, space, ent, ext, f"{fee_val:.2f}"))

            # Update metric cards
            self.card_completed.config(text=f"Completed Sessions\n{len(completed_rows)}")
            self.card_revenue.config(text=f"Total Revenue\nRs. {total_fee:.2f}")
            self.card_active.config(text=f"Active Parked\n{active_count}")

            # Populate breakdown text
            self.txt_breakdown.config(state=tk.NORMAL)
            self.txt_breakdown.delete("1.0", tk.END)

            report_str = f"DAILY SUMMARY REPORT: {target_date}\n"
            report_str += "=" * 36 + "\n\n"
            report_str += f"Total Completed Visits : {len(completed_rows)}\n"
            report_str += f"Total Revenue Collected: Rs. {total_fee:.2f}\n"
            report_str += f"Active Vehicles in Lot : {active_count}\n\n"
            report_str += "VEHICLE CATEGORY BREAKDOWN:\n"
            report_str += "-" * 36 + "\n"

            if not completed_rows:
                report_str += "No completed parking sessions on this date.\n"
            else:
                for v_type in sorted(HOURLY_RATES.keys()):
                    count = type_counts.get(v_type, 0)
                    collected = type_fees.get(v_type, 0.0)
                    report_str += f" • {v_type:<14}: {count:>2} exits  |  Rs. {collected:>7.2f}\n"

            self.txt_breakdown.insert(tk.END, report_str)
            self.txt_breakdown.config(state=tk.DISABLED)

        except sqlite3.Error as error:
            messagebox.showerror("Database Error", f"Failed to generate summary: {error}")

    # VIEW REFRESH & SEARCH
    def filter_active_table(self):
        """Filter the active parked table based on vehicle number search query."""
        search_query = self.entry_search_active.get().strip().upper()
        self.populate_active_table(search_query)

    def reset_active_search(self):
        """Reset search and show all active parked vehicles."""
        self.entry_search_active.delete(0, tk.END)
        self.populate_active_table()

    def populate_active_table(self, search_query=None):
        """Fetch and populate currently parked vehicles into the active table."""
        self.tree_active.delete(*self.tree_active.get_children())
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            if search_query:
                cursor.execute("""
                    SELECT id, parking_space, vehicle_number, vehicle_type, entry_time, status
                    FROM parking
                    WHERE status = 'Parked' AND UPPER(vehicle_number) LIKE ?
                    ORDER BY parking_space ASC
                """, (f"%{search_query}%",))
            else:
                cursor.execute("""
                    SELECT id, parking_space, vehicle_number, vehicle_type, entry_time, status
                    FROM parking
                    WHERE status = 'Parked'
                    ORDER BY parking_space ASC
                """)

            rows = cursor.fetchall()
            conn.close()

            for row in rows:
                self.tree_active.insert("", tk.END, values=row)

        except sqlite3.Error as error:
            print(f"Error fetching active vehicles: {error}")

    def refresh_slot_badges_and_counters(self):
        """Update the visual parking slot grid and availability counts."""
        occupied_spaces = get_occupied_spaces()
        num_occupied = len(occupied_spaces)
        num_free = TOTAL_SPACES - num_occupied

        # Update counter labels
        self.lbl_stat_total.config(text=f"Total Capacity: {TOTAL_SPACES}")
        self.lbl_stat_occupied.config(text=f"Occupied: {num_occupied}")
        self.lbl_stat_free.config(text=f"Available: {num_free}")

        # Update each slot badge appearance
        for space_idx in range(1, TOTAL_SPACES + 1):
            badge = self.slot_badge_widgets.get(space_idx)
            if not badge:
                continue

            if space_idx in occupied_spaces:
                veh_num = occupied_spaces[space_idx]
                badge.config(
                    text=f"Slot {space_idx}\n{veh_num}",
                    bg="#fee2e2",
                    fg="#991b1b"
                )
            else:
                badge.config(
                    text=f"Slot {space_idx}\n[Free]",
                    bg="#dcfce7",
                    fg="#166534"
                )

    def refresh_all_views(self):
        """Refresh active table, slots grid, full history table, and summary tab."""
        self.populate_active_table()
        self.refresh_slot_badges_and_counters()
        self.filter_history_table()
        self.generate_daily_summary()


# APPLICATION ENTRY POINT
def main():
    """Main program entry point."""
    # Step 1: Ensure database and schema are initialized
    init_database()

    # Step 2: Create root Tkinter window
    root = tk.Tk()

    # Step 3: Instantiate Parking Management System Application
    app = ParkingApp(root)

    # Step 4: Start Tkinter event loop
    root.mainloop()


if __name__ == "__main__":
    main()
