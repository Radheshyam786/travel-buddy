# ===============================
# PART 1 — IMPORTS, CONSTANTS, BACKEND
# (Base logic: user storage, wallet, hotels, transports, bookings)
# ===============================

import wx
import csv  # Changed from json to csv
import os
import random
import uuid
import re
import difflib
from datetime import datetime
from collections import defaultdict, deque

# ------------------------------
# Files / Constants
# ------------------------------
USER_DATA_FILE = "users.csv"           
REMEMBER_ME_FILE = "remember_me.csv"     
HUB_CITIES = ["Delhi", "Mumbai", "Bengaluru", "Kolkata"]
OTHER_CITIES = ["Jaipur", "Agra", "Goa", "Pune", "Mysore", "Shimla", "Munnar", "Ooty", "Udaipur", "Varanasi"]
ALL_CITIES = sorted(HUB_CITIES + OTHER_CITIES)
TRANSPORT_MODES = ["Flight", "Train", "Bus"]

# ------------------------------
# Helper: load / save CSV
# ------------------------------
def load_users_csv(path):
    """Reads users from CSV and returns dictionary format expected by UserManager."""
    users = {}
    if not os.path.exists(path):
        return users
    try:
        with open(path, mode='r', newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            # Try to skip header, handle empty file case
            try:
                header = next(reader)
            except StopIteration:
                return users
            
            for row in reader:
                if len(row) >= 4:
                    # Schema: username, password, email, phone
                    users[row[0]] = {
                        "password": row[1],
                        "email": row[2],
                        "phone": row[3]
                    }
        return users
    except Exception:
        return {}

def save_users_csv(path, data):
    """Writes user dictionary to CSV."""
    with open(path, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["username", "password", "email", "phone"]) # Header
        for username, info in data.items():
            writer.writerow([
                username, 
                info.get("password", ""), 
                info.get("email", ""), 
                info.get("phone", "")
            ])

# ------------------------------
# User management
# ------------------------------
class UserManager:
    """
    User manager that stores credentials in a CSV file.
    """
    def __init__(self, filepath=USER_DATA_FILE):
        self.filepath = filepath
        self.users = load_users_csv(self.filepath)

    def save(self):
        save_users_csv(self.filepath, self.users)

    def register(self, username, password, email, phone):
        if not username or not password:
            return False, "Username and password required."
        if username in self.users:
            return False, "Username already exists."
        if "@" not in email or "." not in email:
            return False, "Invalid email address."
        if not phone.isdigit() or len(phone) < 7:
            return False, "Invalid phone number."

        self.users[username] = {
            "password": password,
            "email": email,
            "phone": phone
        }
        self.save()
        return True, "Registration successful."

    def login(self, username, password):
        if username not in self.users: return False, "User not found."
        if self.users[username].get("password") != password: return False, "Incorrect password."
        return True, "Login successful."

    def get_user(self, username):
        return self.users.get(username)

    def recover_password(self, username):
        user = self.get_user(username)
        if not user: return None
        return user.get("password")

# ------------------------------
# Wallet, Hotel, Transport, Booking classes
# ------------------------------
class Wallet:
    """Simple wallet implementation kept in-memory for the session."""
    def __init__(self):
        self.balance = 0.0
        self.history = []  # list of strings

    def add_money(self, amount, desc="Deposit"):
        try:
            amount = float(amount)
        except Exception:
            return False, "Invalid amount."
        if amount <= 0:
            return False, "Amount must be positive."
        self.balance += amount
        entry = f"+{amount:.2f} ({desc})"
        self.history.append(entry)
        return True, f"Added Rs {amount:.2f}"

    def charge(self, amount, desc="Charge"):
        try:
            amount = float(amount)
        except Exception:
            return False, "Invalid amount."
        if amount <= 0:
            return False, "Amount must be positive."
        if self.balance < amount:
            return False, "Insufficient balance."
        self.balance -= amount
        entry = f"-{amount:.2f} ({desc})"
        self.history.append(entry)
        return True, f"Charged Rs {amount:.2f}"

class Hotel:
    def __init__(self, name, city, price, rating):
        self.id = str(uuid.uuid4())[:8]
        self.name = name
        self.city = city
        self.price = price
        self.rating = rating

class Transport:
    def __init__(self, mode, company, src, dst, depart_time, price):
        self.id = str(uuid.uuid4())[:8]
        self.mode = mode
        self.company = company
        self.source = src
        self.destination = dst
        self.departure = depart_time
        self.price = price

class Booking:
    def __init__(self, booking_type, details, cost):
        self.id = str(uuid.uuid4())[:8]
        self.type = booking_type
        self.details = details
        self.cost = cost
        self.time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ------------------------------
# Core travel backend (in-memory demo)
# ------------------------------
class TravelBackend:
    """
    In-memory backend for hotels, transports, wallet and bookings.
    Designed for demo/testing and to integrate with GUI.
    """
    def __init__(self):
        self.wallet = Wallet()
        self.hotels = []        # list of Hotel
        self.transports = []    # list of Transport
        self.bookings = []      # list of Booking
        self._generate_sample_data()

    def _generate_sample_data(self):
        """Generate sample hotels and transports for demo purposes."""
        hotel_prefix = ["Grand", "Royal", "Azure", "Golden", "Silver", "Crystal", "Emerald"]
        hotel_suffix = ["Residency", "Plaza", "Inn", "Suites", "Palace", "Heights", "Retreat"]

        airlines = ["IndiGo", "Air India", "Vistara", "SpiceJet", "Akasa"]
        trains = ["Rajdhani", "Shatabdi", "Duronto", "Vande Bharat"]
        buses = ["VRL", "SRS", "Orange Tours", "ZingBus"]

        for city in ALL_CITIES:
            hub = city in HUB_CITIES
            count = 10 if hub else 5
            names = set()
            while len(names) < count:
                names.add(f"{random.choice(hotel_prefix)} {random.choice(hotel_suffix)} {city}")
            for n in names:
                price = random.randint(2500, 12000) if hub else random.randint(1000, 6000)
                rating = round(random.uniform(3.5, 5.0), 1)
                self.hotels.append(Hotel(n, city, price, rating))

        times = ["06:00", "09:30", "12:15", "15:00", "18:30", "21:00"]
        for src in ALL_CITIES:
            for dst in ALL_CITIES:
                if src == dst: continue
                for mode in TRANSPORT_MODES:
                    # generate few options
                    for _ in range(3):
                        if mode == "Flight":
                            company = f"{random.choice(airlines)} {random.randint(100,999)}"
                            price = random.randint(3000, 12000)
                        elif mode == "Train":
                            company = f"{random.choice(trains)} {random.randint(100,999)}"
                            price = random.randint(300, 2000)
                        else:
                            company = f"{random.choice(buses)} Bus"
                            price = random.randint(200, 1500)
                        depart = random.choice(times)
                        self.transports.append(Transport(mode, company, src, dst, depart, price))

    def list_hotels(self, city):
        return [h for h in self.hotels if h.city == city]

    def list_transports(self, src, dst, mode="All"):
        res = [t for t in self.transports if t.source == src and t.destination == dst]
        if mode != "All":
            res = [t for t in res if t.mode == mode]
        return sorted(res, key=lambda x: x.price)

    def add_booking(self, booking: Booking):
        self.bookings.append(booking)

    def get_bookings(self):
        return self.bookings

    # --- Cancel & Refund Logic ---
    def cancel_booking(self, booking_id):
        """Finds a booking by ID, refunds the cost to wallet, and removes it."""
        for index, b in enumerate(self.bookings):
            if b.id == booking_id:
                # 1. Refund logic
                self.wallet.add_money(b.cost, desc=f"Refund: {b.type} Cancellation")
                
                # 2. Remove booking
                removed_booking = self.bookings.pop(index)
                
                return True, f"Booking Cancelled.\n₹{removed_booking.cost} has been refunded to your wallet."
        
        return False, "Booking ID not found."

# ------------------------------
# Utility: ID generator (readable)
# ------------------------------
def gen_id(prefix="ID"):
    return f"{prefix}-{random.randint(10000,99999)}"

# ------------------------------
# Instantiate singletons used by GUI
# ------------------------------
USER_MANAGER = UserManager()
BACKEND = TravelBackend()

# End of Part 1
# ===============================
# PART 2 — AUTH SCREENS & APP FRAME SWITCHER
# (Welcome, Login, Register panels + top-level Frame that switches panels)
# ===============================

import wx

# --- Panel: Welcome ---
class WelcomePanel(wx.Panel):
    """
    Simple welcome screen shown at application start.
    Pressing Continue calls the provided callback to move to login/register.
    """
    def __init__(self, parent, on_continue):
        super().__init__(parent)
        self.on_continue = on_continue

        s = wx.BoxSizer(wx.VERTICAL)
        title = wx.StaticText(self, label="🌍 Welcome to Travel Buddy")
        font = title.GetFont()
        font.PointSize += 10
        font.MakeBold()
        title.SetFont(font)

        subtitle = wx.StaticText(self, label="Your friendly travel planner — India focused ✨")
        btn = wx.Button(self, label="Get Started →", size=(200, 40))
        btn.Bind(wx.EVT_BUTTON, lambda e: self.on_continue())

        s.AddStretchSpacer(1)
        s.Add(title, 0, wx.ALIGN_CENTER | wx.BOTTOM, 8)
        s.Add(subtitle, 0, wx.ALIGN_CENTER | wx.BOTTOM, 20)
        s.Add(btn, 0, wx.ALIGN_CENTER)
        s.AddStretchSpacer(2)
        self.SetSizer(s)

# --- Panel: Login ---
class LoginPanel(wx.Panel):
    """
    Login form panel.
    Interacts with USER_MANAGER (Part1) to validate credentials.
    Supports 'Remember Me' via REMEMBER_ME_FILE (CSV) and 'Forgot Password'.
    on_login_success(username) is called when login succeeds.
    """
    def __init__(self, parent, user_manager, on_login_success, on_switch_register):
        super().__init__(parent)
        self.user_manager = user_manager
        self.on_login_success = on_login_success
        self.on_switch_register = on_switch_register

        main = wx.BoxSizer(wx.VERTICAL)
        title = wx.StaticText(self, label="Login")
        f = title.GetFont(); f.PointSize += 6; f.MakeBold(); title.SetFont(f)
        main.Add(title, 0, wx.ALL | wx.CENTER, 10)

        grid = wx.FlexGridSizer(rows=2, cols=2, vgap=8, hgap=8)
        grid.Add(wx.StaticText(self, label="Username:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.user_txt = wx.TextCtrl(self)
        grid.Add(self.user_txt, 0, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Password:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.pass_txt = wx.TextCtrl(self, style=wx.TE_PASSWORD)
        grid.Add(self.pass_txt, 0, wx.EXPAND)

        main.Add(grid, 0, wx.ALL | wx.CENTER, 10)

        # remember me + buttons
        hbox = wx.BoxSizer(wx.HORIZONTAL)
        self.rem_chk = wx.CheckBox(self, label="Remember Me")
        self._prefill_remembered()
        hbox.Add(self.rem_chk, 0, wx.RIGHT, 15)

        login_btn = wx.Button(self, label="Login")
        login_btn.Bind(wx.EVT_BUTTON, self._on_login)
        hbox.Add(login_btn, 0, wx.RIGHT, 6)

        reg_btn = wx.Button(self, label="Register")
        reg_btn.Bind(wx.EVT_BUTTON, lambda e: self.on_switch_register())
        hbox.Add(reg_btn, 0, wx.RIGHT, 6)

        forgot_btn = wx.Button(self, label="Forgot Password?")
        forgot_btn.Bind(wx.EVT_BUTTON, self._on_forgot)
        hbox.Add(forgot_btn, 0)

        main.Add(hbox, 0, wx.ALL | wx.CENTER, 10)
        self.SetSizer(main)

    def _prefill_remembered(self):
        """Reads remember_me.csv"""
        if not os.path.exists(REMEMBER_ME_FILE):
            return
        try:
            with open(REMEMBER_ME_FILE, "r", newline='', encoding="utf-8") as f:
                reader = csv.reader(f)
                try:
                    next(reader) # skip header
                    row = next(reader) # read first data row
                    if row and len(row) >= 2:
                        self.user_txt.SetValue(row[0])
                        self.pass_txt.SetValue(row[1])
                        self.rem_chk.SetValue(True)
                except StopIteration:
                    pass
        except Exception:
            pass

    def _save_remembered(self):
        """Saves to remember_me.csv"""
        try:
            with open(REMEMBER_ME_FILE, "w", newline='', encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["username", "password"])
                writer.writerow([self.user_txt.GetValue(), self.pass_txt.GetValue()])
        except Exception:
            pass

    def _clear_remembered(self):
        try:
            if os.path.exists(REMEMBER_ME_FILE):
                os.remove(REMEMBER_ME_FILE)
        except Exception:
            pass

    def _on_login(self, event):
        u = self.user_txt.GetValue().strip()
        p = self.pass_txt.GetValue().strip()
        ok, msg = self.user_manager.login(u, p) if hasattr(self.user_manager, "login") else (False, "Auth system missing")
        if ok:
            if self.rem_chk.GetValue():
                self._save_remembered()
            else:
                self._clear_remembered()
            self.on_login_success(u)
        else:
            wx.MessageBox(msg or "Login failed", "Error", wx.OK | wx.ICON_ERROR)

    def _on_forgot(self, event):
        uname = self.user_txt.GetValue().strip()
        if not uname:
            dlg = wx.TextEntryDialog(self, "Enter your username to recover password:", "Recover Password")
            if dlg.ShowModal() == wx.ID_OK:
                uname = dlg.GetValue().strip()
            dlg.Destroy()
        user = self.user_manager.get_user(uname)
        if not user:
            wx.MessageBox("Username not found.", "Error", wx.OK | wx.ICON_ERROR)
            return
        pwd = user.get("password", "")
        if pwd:
            if len(pwd) <= 2:
                masked = "*" * len(pwd)
            else:
                masked = pwd[0] + "*"*(len(pwd)-2) + pwd[-1]
            wx.MessageBox(f"Password hint for {uname}:\n\n{masked}", "Password Recovery")
        else:
            wx.MessageBox("No password stored for this account.", "Error")

# --- Panel: Register ---
class RegisterPanel(wx.Panel):
    """
    Registration form panel. On successful registration it calls on_switch_login().
    """
    def __init__(self, parent, user_manager, on_switch_login):
        super().__init__(parent)
        self.user_manager = user_manager
        self.on_switch_login = on_switch_login

        s = wx.BoxSizer(wx.VERTICAL)
        title = wx.StaticText(self, label="Create Account")
        f = title.GetFont(); f.PointSize += 6; f.MakeBold(); title.SetFont(f)
        s.Add(title, 0, wx.ALL | wx.CENTER, 10)

        grid = wx.FlexGridSizer(rows=4, cols=2, vgap=8, hgap=8)
        grid.Add(wx.StaticText(self, label="Username:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.user_txt = wx.TextCtrl(self)
        grid.Add(self.user_txt, 0, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Password:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.pass_txt = wx.TextCtrl(self, style=wx.TE_PASSWORD)
        grid.Add(self.pass_txt, 0, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Email:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.email_txt = wx.TextCtrl(self)
        grid.Add(self.email_txt, 0, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Phone:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.phone_txt = wx.TextCtrl(self)
        grid.Add(self.phone_txt, 0, wx.EXPAND)

        s.Add(grid, 0, wx.ALL | wx.CENTER, 10)

        btn_s = wx.BoxSizer(wx.HORIZONTAL)
        submit = wx.Button(self, label="Register")
        submit.Bind(wx.EVT_BUTTON, self._on_register)
        btn_s.Add(submit, 0, wx.ALL, 5)

        back = wx.Button(self, label="Back to Login")
        back.Bind(wx.EVT_BUTTON, lambda e: self.on_switch_login())
        btn_s.Add(back, 0, wx.ALL, 5)

        s.Add(btn_s, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)
        self.SetSizer(s)

    def _on_register(self, event):
        u = self.user_txt.GetValue().strip()
        p = self.pass_txt.GetValue().strip()
        e = self.email_txt.GetValue().strip()
        ph = self.phone_txt.GetValue().strip()
        ok, msg = self.user_manager.register(u, p, e, ph)
        if ok:
            wx.MessageBox(msg, "Success", wx.OK | wx.ICON_INFORMATION)
            self.on_switch_login()
        else:
            wx.MessageBox(msg, "Error", wx.OK | wx.ICON_ERROR)

# --- Top-level Frame that manages panel switches ---
class TravelAppFrame(wx.Frame):
    """
    Top-level frame. Shows Welcome -> Login/Register -> (Main App Panel from later part).
    The actual main app panel (dashboard/tabs) will be provided in Part 3/4 and the frame expects a callable `on_login_success(username)` to show it.
    """
    def __init__(self):
        super().__init__(None, title="Travel Buddy", size=(1000, 700))
        self.Center()
        self.user_manager = USER_MANAGER  # from Part 1
        self.current = None
        self.sizer = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(self.sizer)
        self.show_welcome()

    def _switch(self, panel):
        if self.current:
            self.current.Destroy()
        self.current = panel
        self.sizer.Add(self.current, 1, wx.EXPAND)
        self.Layout()

    def show_welcome(self):
        self._switch(WelcomePanel(self, self.show_login))

    def show_login(self):
        self._switch(LoginPanel(self, self.user_manager, self.on_login_success, self.show_register))

    def show_register(self):
        self._switch(RegisterPanel(self, self.user_manager, self.show_login))

    def on_login_success(self, username):
        """
        This method should be replaced/extended in Part 3 so that once
        a user logs in the actual main application panel (dashboard with tabs) is shown.
        For now, it simply opens a placeholder message and keeps the session.
        """
        # Placeholder behavior — replaced by the real dashboard in later parts
        dlg = wx.MessageDialog(self, f"Login successful: {username}\n(Next: Dashboard appears in final integration.)", "Logged In", wx.OK)
        dlg.ShowModal()
        dlg.Destroy()
        # In final assembly, MainAppPanel(username) will be created and shown here.

# End of Part 2
# ===============================
# PART 3 — MAIN DASHBOARD (Tabs)
# Contains UI for: Hotels, Transport, Wallet, Bookings, Chatbot placeholder
# ===============================

class HotelsTab(wx.Panel):
    """Hotel listing + booking integration with backend hotels."""
    def __init__(self, parent, backend, username):
        super().__init__(parent)
        self.backend = backend
        self.username = username

        v = wx.BoxSizer(wx.VERTICAL)

        # Title
        title = wx.StaticText(self, label="🏨 Hotel Finder")
        f = title.GetFont(); f.PointSize += 4; f.MakeBold(); title.SetFont(f)
        v.Add(title, 0, wx.ALL, 10)

        # City selection
        h = wx.BoxSizer(wx.HORIZONTAL)
        h.Add(wx.StaticText(self, label="Select City: "), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.city_choice = wx.ComboBox(self, choices=ALL_CITIES, style=wx.CB_READONLY)
        self.city_choice.Bind(wx.EVT_COMBOBOX, self.refresh_list)
        h.Add(self.city_choice, 0)
        v.Add(h, 0, wx.ALL, 10)

        # Hotel list
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT)
        self.list.InsertColumn(0, "Name", width=260)
        self.list.InsertColumn(1, "City", width=140)
        self.list.InsertColumn(2, "Price", width=100)
        self.list.InsertColumn(3, "Rating", width=80)
        v.Add(self.list, 1, wx.EXPAND | wx.ALL, 10)

        # Book button
        btn = wx.Button(self, label="Book Selected Hotel")
        btn.Bind(wx.EVT_BUTTON, self.book_selected)
        v.Add(btn, 0, wx.ALL | wx.CENTER, 10)

        self.SetSizer(v)

    def refresh_list(self, event=None):
        self.list.DeleteAllItems()
        city = self.city_choice.GetValue()
        hotels = self.backend.list_hotels(city)
        for h in hotels:
            index = self.list.InsertItem(self.list.GetItemCount(), h.name)
            self.list.SetItem(index, 1, h.city)
            self.list.SetItem(index, 2, f"₹{h.price}")
            self.list.SetItem(index, 3, str(h.rating))
            self.list.SetItemData(index, int(h.price))

    def book_selected(self, event):
        index = self.list.GetFirstSelected()
        if index < 0:
            wx.MessageBox("Select a hotel first!", "Error")
            return
        name = self.list.GetItemText(index)
        price = int(self.list.GetItem(index, 2).GetText().replace("₹", ""))
        details = f"Hotel: {name}"
        success, msg = self.backend.wallet.charge(price, desc=f"Hotel Booking: {name}")
        if success:
            b = Booking("Hotel", details, price)
            self.backend.add_booking(b)
            wx.MessageBox(f"Booked Successfully!\n\n{name}\n₹{price}", "Success")
        else:
            wx.MessageBox("Not enough balance.", "Error")

# --- NEW CLASS: Seat Selection Dialog ---
class SeatSelectionDialog(wx.Dialog):
    """
    A pop-up dialog that displays a grid of seats.
    Returns the label of the selected seat.
    """
    def __init__(self, parent, mode):
        title = f"Select Seat for {mode}"
        super().__init__(parent, title=title, size=(400, 350))
        self.selected_seat = None
        
        # Main Layout
        v = wx.BoxSizer(wx.VERTICAL)
        v.Add(wx.StaticText(self, label="Please select a seat:"), 0, wx.ALL|wx.CENTER, 10)
        
        # Instruction text
        instr = wx.StaticText(self, label="(Green = Selected)")
        instr.SetForegroundColour(wx.Colour(0, 100, 0))
        v.Add(instr, 0, wx.ALL|wx.CENTER, 5)
        
        # Grid Sizer for seats
        # Create a generic 4x4 grid for demo purposes
        grid = wx.GridSizer(rows=4, cols=4, vgap=10, hgap=10)
        self.buttons = []
        
        # Generate labels based on mode
        labels = []
        if mode == "Bus":
            labels = [str(i) for i in range(1, 17)] # Seats 1-16
        else:
            # Train/Flight: 1A, 1B, 2A, 2B...
            rows = ["1", "2", "3", "4"]
            cols = ["A", "B", "C", "D"]
            labels = [r+c for r in rows for c in cols]
            
        for lbl in labels:
            btn = wx.Button(self, label=lbl, size=(50, 40))
            btn.Bind(wx.EVT_BUTTON, self.on_seat_click)
            grid.Add(btn, 0, wx.EXPAND)
            self.buttons.append(btn)
            
        v.Add(grid, 1, wx.ALL|wx.CENTER, 20)
        
        # Status Label
        self.status_lbl = wx.StaticText(self, label="No seat selected")
        v.Add(self.status_lbl, 0, wx.ALL|wx.CENTER, 5)

        # OK Button (Confirm)
        ok_btn = wx.Button(self, label="Confirm Selection", id=wx.ID_OK)
        ok_btn.Disable() # disable until seat picked
        self.ok_btn = ok_btn
        v.Add(ok_btn, 0, wx.ALL|wx.CENTER, 10)
        
        self.SetSizer(v)
        
    def on_seat_click(self, event):
        btn = event.GetEventObject()
        
        # Reset visual state of all buttons
        for b in self.buttons:
            b.SetBackgroundColour(wx.NullColour)
        
        # Highlight the selected one (Green)
        # Note: Background colors on buttons may not show on all OS (e.g. some Mac versions)
        btn.SetBackgroundColour(wx.Colour(144, 238, 144)) 
        self.selected_seat = btn.GetLabel()
        
        self.status_lbl.SetLabel(f"Selected: {self.selected_seat}")
        self.ok_btn.Enable()
        self.Refresh()

class TransportTab(wx.Panel):
    """Transport search UI for flights, trains, buses."""
    def __init__(self, parent, backend, username):
        super().__init__(parent)
        self.backend = backend
        self.username = username

        v = wx.BoxSizer(wx.VERTICAL)

        title = wx.StaticText(self, label="🚌 Transport Search")
        f = title.GetFont(); f.PointSize += 4; f.MakeBold(); title.SetFont(f)
        v.Add(title, 0, wx.ALL, 10)

        form = wx.BoxSizer(wx.HORIZONTAL)

        form.Add(wx.StaticText(self, label="From: "), 0, wx.ALIGN_CENTER_VERTICAL)
        self.src_choice = wx.ComboBox(self, choices=ALL_CITIES, style=wx.CB_READONLY)
        form.Add(self.src_choice, 0, wx.RIGHT, 15)

        form.Add(wx.StaticText(self, label="To: "), 0, wx.ALIGN_CENTER_VERTICAL)
        self.dst_choice = wx.ComboBox(self, choices=ALL_CITIES, style=wx.CB_READONLY)
        form.Add(self.dst_choice, 0, wx.RIGHT, 15)

        form.Add(wx.StaticText(self, label="Mode: "), 0, wx.ALIGN_CENTER_VERTICAL)
        self.mode_choice = wx.ComboBox(self, choices=["All"] + TRANSPORT_MODES, style=wx.CB_READONLY)
        self.mode_choice.SetSelection(0)
        form.Add(self.mode_choice, 0)

        v.Add(form, 0, wx.ALL, 10)

        btn = wx.Button(self, label="Search Transport")
        btn.Bind(wx.EVT_BUTTON, self.refresh)
        v.Add(btn, 0, wx.ALL | wx.CENTER, 5)

        # table
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT)
        self.list.InsertColumn(0, "Mode", width=100)
        self.list.InsertColumn(1, "Company", width=180)
        self.list.InsertColumn(2, "Departure", width=80)
        self.list.InsertColumn(3, "Price", width=100)
        v.Add(self.list, 1, wx.EXPAND | wx.ALL, 10)

        # book
        b2 = wx.Button(self, label="Book Selected Transport")
        b2.Bind(wx.EVT_BUTTON, self.book_selected)
        v.Add(b2, 0, wx.ALL | wx.CENTER, 10)

        self.SetSizer(v)

    def refresh(self, event):
        self.list.DeleteAllItems()
        s = self.src_choice.GetValue()
        d = self.dst_choice.GetValue()

        if not s or not d:
            wx.MessageBox("Please select both cities.")
            return

        m = self.mode_choice.GetValue()
        rows = self.backend.list_transports(s, d, mode=m)

        for t in rows:
            index = self.list.InsertItem(self.list.GetItemCount(), t.mode)
            self.list.SetItem(index, 1, t.company)
            self.list.SetItem(index, 2, t.departure)
            self.list.SetItem(index, 3, f"₹{t.price}")
            self.list.SetItemData(index, t.price)

    def book_selected(self, event):
        index = self.list.GetFirstSelected()
        if index < 0:
            wx.MessageBox("Select a transport option first.", "Error")
            return

        mode = self.list.GetItemText(index)
        company = self.list.GetItemText(index, 1) # Get company name
        price = int(self.list.GetItem(index, 3).GetText().replace("₹", ""))
        
        # --- NEW: Seat Selection ---
        dlg = SeatSelectionDialog(self, mode)
        if dlg.ShowModal() == wx.ID_OK:
            seat_num = dlg.selected_seat
            details = f"{mode}: {company} (Seat {seat_num})"
            
            # Proceed to charge
            success, msg = self.backend.wallet.charge(price, desc=f"Transport: {mode} Seat {seat_num}")
            if success:
                b = Booking("Transport", details, price)
                self.backend.add_booking(b)
                wx.MessageBox(f"Transport booked successfully!\nSeat: {seat_num}", "Success")
            else:
                wx.MessageBox("Not enough money in wallet.", "Error")
        
        dlg.Destroy()

class WalletTab(wx.Panel):
    """Wallet UI: add money, view balance, view history."""
    def __init__(self, parent, backend, username):
        super().__init__(parent)
        self.backend = backend
        self.username = username

        v = wx.BoxSizer(wx.VERTICAL)

        title = wx.StaticText(self, label="💰 Wallet")
        f = title.GetFont(); f.PointSize += 4; f.MakeBold(); title.SetFont(f)
        v.Add(title, 0, wx.ALL, 10)

        self.balance_lbl = wx.StaticText(self, label=f"Balance: ₹{self.backend.wallet.balance}")
        f_bal = self.balance_lbl.GetFont(); f_bal.PointSize += 2; f_bal.MakeBold()
        self.balance_lbl.SetFont(f_bal)
        v.Add(self.balance_lbl, 0, wx.ALL, 10)

        # Control Row
        h = wx.BoxSizer(wx.HORIZONTAL)
        self.amount_txt = wx.TextCtrl(self)
        h.Add(self.amount_txt, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        
        add_btn = wx.Button(self, label="Add Money")
        add_btn.Bind(wx.EVT_BUTTON, self.add_money)
        h.Add(add_btn, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        
        # --- NEW: Refresh Button ---
        refresh_btn = wx.Button(self, label="🔄 Refresh Balance")
        refresh_btn.Bind(wx.EVT_BUTTON, lambda e: self.refresh())
        h.Add(refresh_btn, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        
        v.Add(h, 0, wx.ALL, 5)

        self.history = wx.ListCtrl(self, style=wx.LC_REPORT)
        self.history.InsertColumn(0, "History", width=350)
        v.Add(self.history, 1, wx.EXPAND | wx.ALL, 10)

        self.SetSizer(v)
        self.refresh()

    def refresh(self):
        # Update text label with current backend balance
        self.balance_lbl.SetLabel(f"Balance: ₹{self.backend.wallet.balance:.2f}")
        
        # Reload history list
        self.history.DeleteAllItems()
        # Show newest items first
        for item in reversed(self.backend.wallet.history):
            idx = self.history.InsertItem(self.history.GetItemCount(), item)

    def add_money(self, event):
        amt = self.amount_txt.GetValue()
        ok, msg = self.backend.wallet.add_money(amt)
        if ok:
            self.refresh()
            wx.MessageBox("Money Added Successfully!", "Success")
            self.amount_txt.Clear()
        else:
            wx.MessageBox(msg, "Error")

class BookingsTab(wx.Panel):
    """
    Shows all previous hotel/transport bookings and allows cancellation.
    UPDATED: Includes Cancel/Refund feature.
    """
    def __init__(self, parent, backend, username):
        super().__init__(parent)
        self.backend = backend
        self.username = username

        v = wx.BoxSizer(wx.VERTICAL)
        title = wx.StaticText(self, label="📜 Booking History")
        f = title.GetFont(); f.PointSize += 4; f.MakeBold(); title.SetFont(f)
        v.Add(title, 0, wx.ALL, 10)

        self.list = wx.ListCtrl(self, style=wx.LC_REPORT)
        self.list.InsertColumn(0, "ID", width=140)
        self.list.InsertColumn(1, "Type", width=120)
        self.list.InsertColumn(2, "Details", width=250)
        self.list.InsertColumn(3, "Cost", width=120)
        self.list.InsertColumn(4, "Time", width=200)
        v.Add(self.list, 1, wx.EXPAND | wx.ALL, 10)

        # --- Cancel Button ---
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        cancel_btn = wx.Button(self, label="❌ Cancel Selected Booking")
        cancel_btn.SetForegroundColour(wx.Colour(200, 0, 0)) # Red text for emphasis
        cancel_btn.Bind(wx.EVT_BUTTON, self.on_cancel)
        btn_sizer.Add(cancel_btn, 0, wx.ALL, 5)
        
        refresh_btn = wx.Button(self, label="Refresh List")
        refresh_btn.Bind(wx.EVT_BUTTON, lambda e: self.refresh())
        btn_sizer.Add(refresh_btn, 0, wx.ALL, 5)

        v.Add(btn_sizer, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)

        self.SetSizer(v)
        self.refresh()

    def refresh(self):
        self.list.DeleteAllItems()
        for b in self.backend.get_bookings():
            idx = self.list.InsertItem(self.list.GetItemCount(), b.id)
            self.list.SetItem(idx, 1, b.type)
            self.list.SetItem(idx, 2, b.details)
            self.list.SetItem(idx, 3, f"₹{b.cost}")
            self.list.SetItem(idx, 4, b.time)

    def on_cancel(self, event):
        selected_idx = self.list.GetFirstSelected()
        if selected_idx < 0:
            wx.MessageBox("Please select a booking to cancel.", "No Selection")
            return

        # Get Booking ID from the first column (index 0)
        booking_id = self.list.GetItemText(selected_idx, 0)
        booking_cost = self.list.GetItemText(selected_idx, 3)

        # Confirm dialog
        dlg = wx.MessageDialog(
            self, 
            f"Are you sure you want to cancel booking {booking_id}?\n{booking_cost} will be refunded.",
            "Confirm Cancellation", 
            wx.YES_NO | wx.ICON_QUESTION
        )
        
        if dlg.ShowModal() == wx.ID_YES:
            success, msg = self.backend.cancel_booking(booking_id)
            if success:
                wx.MessageBox(msg, "Refund Successful", wx.OK | wx.ICON_INFORMATION)
                self.refresh() # Remove item from list
            else:
                wx.MessageBox(msg, "Error", wx.OK | wx.ICON_ERROR)
        
        dlg.Destroy()

class ChatbotTab(wx.Panel):
    """Chatbot UI — empty placeholder, full version in Part 4."""
    def __init__(self, parent, username):
        super().__init__(parent)
        self.username = username

        v = wx.BoxSizer(wx.VERTICAL)

        title = wx.StaticText(self, label="🤖 Travel Chatbot")
        f = title.GetFont(); f.PointSize += 4; f.MakeBold(); title.SetFont(f)
        v.Add(title, 0, wx.ALL, 10)

        self.chat = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        v.Add(self.chat, 1, wx.EXPAND | wx.ALL, 10)

        h = wx.BoxSizer(wx.HORIZONTAL)
        self.msg = wx.TextCtrl(self)
        h.Add(self.msg, 1, wx.EXPAND | wx.ALL, 5)

        send = wx.Button(self, label="Send")
        # Actual chatbot logic comes in Part 4
        send.Bind(wx.EVT_BUTTON, self._placeholder)
        h.Add(send, 0, wx.ALL, 5)

        v.Add(h, 0, wx.EXPAND | wx.ALL, 5)
        self.SetSizer(v)

    def _placeholder(self, e):
        self.chat.AppendText("Chatbot: (Advanced Chatbot Coming in Part 4!)\n")
class MainAppPanel(wx.Panel):
    """Full dashboard shown after login — combines all tabs into Notebook."""
    def __init__(self, parent, username):
        super().__init__(parent)
        self.username = username

        nb = wx.Notebook(self)

        nb.AddPage(HotelsTab(nb, BACKEND, username), "Hotels")
        nb.AddPage(TransportTab(nb, BACKEND, username), "Transport")
        nb.AddPage(WalletTab(nb, BACKEND, username), "Wallet")
        nb.AddPage(BookingsTab(nb, BACKEND, username), "Bookings")
        nb.AddPage(ChatbotTab(nb, username), "Chatbot")

        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(nb, 1, wx.EXPAND)
        self.SetSizer(s)
# Replace login success handler with actual Dashboard
def patched_login_success(self, username):
    panel = MainAppPanel(self, username)
    self._switch(panel)

TravelAppFrame.on_login_success = patched_login_success

import difflib
import re
from collections import deque

# -----------------------------
# Chatbot: knowledge + logic
# -----------------------------
class TravelChatbot:
    """
    Advanced India-focused travel assistant.
    - Case-insensitive input handling
    - Fuzzy matching for cities, attractions, states
    - Handles 'X or Y' comparisons
    - Suggests hotels using BACKEND.list_hotels(city)
    - Keeps in-memory short conversation history (memory_size)
    """
    def __init__(self, memory_size=10):
        # State -> highlights
        self.state_places = {
            "karnataka": ["Bengaluru", "Mysore", "Coorg", "Hampi", "Gokarna"],
            "kerala": ["Munnar", "Alleppey", "Kochi", "Varkala", "Kovalam"],
            "rajasthan": ["Jaipur", "Udaipur", "Jodhpur", "Jaisalmer"],
            "maharashtra": ["Mumbai", "Pune", "Lonavala"],
            "tamil nadu": ["Chennai", "Ooty", "Kodaikanal"],
            "uttar pradesh": ["Agra", "Varanasi", "Lucknow"],
            "goa": ["Baga Beach", "Calangute", "Palolem"],
            "west bengal": ["Kolkata", "Darjeeling"],
            "punjab": ["Amritsar"],
            "himachal pradesh": ["Shimla", "Manali"],
            "jammu & kashmir": ["Srinagar", "Leh"]
        }

        # City -> attractions (title-case used in city keys to match backend)
        self.city_attractions = {
            "Bengaluru": ["Lalbagh", "Cubbon Park", "Bangalore Palace"],
            "Mysore": ["Mysore Palace", "Brindavan Gardens", "Chamundi Hills"],
            "Coorg": ["Abbey Falls", "Raja's Seat", "Coffee Estates"],
            "Hampi": ["Virupaksha Temple", "Vijaya Vittala Temple"],
            "Munnar": ["Tea Gardens", "Eravikulam National Park"],
            "Kochi": ["Fort Kochi", "Chinese Fishing Nets"],
            "Goa": ["Baga Beach", "Calangute", "Palolem"],
            "Jaipur": ["Amber Fort", "Hawa Mahal"],
            "Udaipur": ["Lake Pichola", "City Palace"],
            "Agra": ["Taj Mahal", "Agra Fort"],
            "Delhi": ["Red Fort", "Qutub Minar", "India Gate"],
            "Mumbai": ["Gateway of India", "Marine Drive"]
        }

        # Attraction -> details (lowercased keys)
        self.attractions = {
            "taj mahal": {
                "city": "Agra",
                "desc": "A UNESCO World Heritage site and symbol of love. Best early morning or sunset for photos.",
                "nearby": ["Agra Fort", "Mehtab Bagh"]
            },
            "mysore palace": {
                "city": "Mysore",
                "desc": "Royal palace of the Wodeyars — beautiful at night when illuminated.",
                "nearby": ["Brindavan Gardens", "Chamundi Hills"]
            },
            "baga beach": {
                "city": "Goa",
                "desc": "Popular beach with water sports and lively nightlife.",
                "nearby": ["Calangute", "Anjuna"]
            }
        }

        # Pools for fuzzy matching (lowercased)
        self.city_keys = set([c.lower() for c in self.city_attractions.keys()] + [c.lower() for c in ALL_CITIES])
        self.attraction_keys = set([k.lower() for k in self.attractions.keys()]) | set(
            a.lower() for vals in self.city_attractions.values() for a in vals
        )
        self.state_keys = set(k.lower() for k in self.state_places.keys())

        # Foreign detection tokens (simple)
        self.foreign_tokens = {"paris", "london", "new york", "usa", "canada", "australia", "dubai", "china", "japan"}

        # Memory for short-term conversation
        self.memory = deque(maxlen=memory_size)

    # ---------------- helpers ----------------
    def _clean(self, text):
        t = text.lower()
        t = re.sub(r"[^\w\s]", " ", t)
        t = re.sub(r"\s+", " ", t).strip()
        return t

    def _best_match(self, token, candidates, cutoff=0.7):
        if not token or not candidates:
            return None
        # exact substring quick check
        token = token.lower()
        for c in candidates:
            if token == c:
                return c
        # fuzzy
        res = difflib.get_close_matches(token, list(candidates), n=1, cutoff=cutoff)
        return res[0] if res else None

    def _detect_foreign(self, clean_text):
        for f in self.foreign_tokens:
            if f in clean_text:
                return True
        return False

    def _suggest_hotels(self, city):
        # Use backend sample hotels if available (BEST) otherwise fallback to generic sample list
        try:
            hotels = BACKEND.list_hotels(city)  # returns Hotel objects
            if hotels:
                # return up to 5 formatted strings
                return [f"{h.name} — ₹{h.price}" for h in hotels[:5]]
        except Exception:
            pass
        # fallback: create a few mock suggestions
        return [f"Sample Hotel A in {city} — ₹2500", f"Sample Hotel B in {city} — ₹3500", f"Sample Hotel C in {city} — ₹1500"]

    def _remember(self, who, text):
        self.memory.append((who, text))

    # ---------------- main response ----------------
    def respond(self, user_text):
        self._remember("user", user_text)
        if not user_text or not user_text.strip():
            reply = "🙂 Please type a question — I can help with Indian cities, attractions, hotels, or how to use the app."
            self._remember("bot", reply)
            return reply

        clean = self._clean(user_text)

        # Foreign place detection
        if self._detect_foreign(clean):
            reply = "🌏 Sorry — this app supports travel within **India** only. I can suggest Indian alternatives or show how to use the app 🇮🇳"
            self._remember("bot", reply)
            return reply

        # Greetings
        if any(g in clean.split() for g in ("hi", "hello", "hey", "namaste")):
            reply = "Hi! 👋 I'm your Travel Buddy. Ask me about cities, attractions, hotels, or say 'How to use the app'."
            self._remember("bot", reply)
            return reply

        # App help intents
        if any(k in clean for k in ("how to", "how do i", "use the app", "how to book", "what is wallet", "refund")):
            if "wallet" in clean or "add money" in clean:
                reply = "💳 Wallet: open the Wallet tab, enter an amount and click 'Add Money'. Use that balance while booking."
            elif "book" in clean or "how to book" in clean:
                reply = "🧾 Booking: search Hotels or Transport, select an option, confirm and pay using Wallet balance."
            elif "refund" in clean:
                reply = "💸 Refunds: refunds are processed back to your wallet in this demo. Contact support if needed."
            else:
                reply = "📱 App guide: Tabs are Hotels, Transport, Wallet and Bookings. Ask me step-by-step and I'll guide you."
            self._remember("bot", reply)
            return reply

        # Comparison: "X or Y"
        if " or " in clean or " vs " in clean or " vs. " in clean:
            parts = re.split(r"\s+or\s+|\s+vs\s+|\s+vs\.\s+", clean)
            candidates = []
            for p in parts:
                p = p.strip()
                # try attraction -> city -> state
                att = self._best_match(p, self.attraction_keys, cutoff=0.75)
                city = self._best_match(p, self.city_keys, cutoff=0.65)
                st = self._best_match(p, self.state_keys, cutoff=0.65)
                if st:
                    candidates.append(("state", st))
                elif city:
                    candidates.append(("city", city))
                elif att:
                    candidates.append(("attraction", att))
            if len(candidates) >= 2:
                lines = ["🤔 Here's a quick comparison:"]
                for typ, name in candidates:
                    if typ == "state":
                        places = self.state_places.get(name, [])[:6]
                        lines.append(f"🌄 {name.title()} — highlights: {', '.join(places)}")
                    elif typ == "city":
                        atts = self.city_attractions.get(name.title(), [])[:6]
                        hotels = self._suggest_hotels(name.title())
                        lines.append(f"🏙️ {name.title()} — top spots: {', '.join(atts)}\n   Hotels: {', '.join(hotels[:2])}")
                    else:
                        info = self.attractions.get(name, {})
                        lines.append(f"🏛️ {name.title()} — {info.get('desc','A lovely spot')} Nearby: {', '.join(info.get('nearby',[]))}")
                reply = "\n".join(lines) + "\n\nWhich one sounds more like your kind of trip? 😊"
                self._remember("bot", reply)
                return reply

        # Attraction explicit mention
        att_match = self._best_match(clean, self.attraction_keys, cutoff=0.75)
        if att_match:
            info = self.attractions.get(att_match, {})
            city = info.get("city", "")
            hotels = self._suggest_hotels(city)
            reply = (f"🏛️ {att_match.title()} — {info.get('desc','A notable place to visit.')}\n\n"
                     f"Nearby: {', '.join(info.get('nearby',[]))}\n\n"
                     f"Sample hotels in {city}: {', '.join(hotels[:3])}\n\n"
                     "Would you like transport or booking help for this place? ✈️")
            self._remember("bot", reply)
            return reply

        # "Hotels in <city>" pattern
        m_hotels = re.search(r"hotels? (in|at) ([\w\s]+)", clean)
        if m_hotels:
            city_q = m_hotels.group(2).strip()
            best = self._best_match(city_q, self.city_keys, cutoff=0.65) or city_q
            hotels = self._suggest_hotels(best.title())
            reply = f"🏨 Hotels in {best.title()} (sample): {', '.join(hotels[:5])}\nWould you like budget or premium options?"
            self._remember("bot", reply)
            return reply

        # "Places in <state>" pattern
        m_state = re.search(r"(places|things to do|visit|spots) (in )?([a-z\s&]+)", clean)
        if m_state:
            q = m_state.group(3).strip()
            st = self._best_match(q, self.state_keys, cutoff=0.6)
            if st:
                places = self.state_places.get(st, [])[:8]
                reply = f"🌍 {st.title()} — popular destinations: {', '.join(places)}. Ask about a city for more details!"
                self._remember("bot", reply)
                return reply

        # City-level token / fuzzy detection
        tokens = clean.split()
        for tok in tokens:
            # direct match
            if tok in self.city_keys:
                city_name = tok
                atts = self.city_attractions.get(city_name.title(), [])[:6]
                hotels = self._suggest_hotels(city_name.title())
                reply = (f"🏙️ {city_name.title()} — top places: {', '.join(atts)}.\n"
                         f"Sample hotels: {', '.join(hotels[:3])}.\nWant booking help? 😊")
                self._remember("bot", reply)
                return reply

        for tok in tokens:
            match = self._best_match(tok, self.city_keys, cutoff=0.75)
            if match:
                atts = self.city_attractions.get(match.title(), [])[:6]
                hotels = self._suggest_hotels(match.title())
                reply = (f"🏙️ {match.title()} — top spots: {', '.join(atts)}.\n"
                         f"Sample hotels: {', '.join(hotels[:3])}.\nWant booking help? 😊")
                self._remember("bot", reply)
                return reply

        # small intents
        if "recommend" in clean or "best places" in clean or "top places" in clean:
            reply = "✨ Try: 'Places in Kerala', 'Best places in Rajasthan', or 'Hotels in Goa'. Tell me a state or city for curated suggestions!"
            self._remember("bot", reply)
            return reply

        if any(w in clean for w in ("thank", "thanks", "bye")):
            reply = "🙏 You're welcome! Ask anytime for travel help. Safe travels ✈️"
            self._remember("bot", reply)
            return reply

        # fallback friendly suggestions
        reply = ("🤗 I didn't catch that. Try one of these:\n"
                 "• 'Places to visit in Kerala'\n"
                 "• 'What to see in Mysore?'\n"
                 "• 'Hotels in Goa'\n"
                 "• 'Kerala or Delhi?'\n\nI can also guide you on using the app (booking, wallet, refunds).")
        self._remember("bot", reply)
        return reply

# -----------------------------
# GUI Chatbot Tab (replaces placeholder)
# -----------------------------
class ChatbotTab(wx.Panel):
    """
    Full-featured chat UI integrated with TravelChatbot.
    - displays conversation
    - quick prompts
    - sends queries to TravelChatbot.respond()
    """
    def __init__(self, parent, username):
        super().__init__(parent)
        self.username = username
        self.bot = TravelChatbot(memory_size=10)

        main = wx.BoxSizer(wx.VERTICAL)

        title = wx.StaticText(self, label="🤖 Travel Buddy — Support")
        f = title.GetFont(); f.PointSize += 4; f.MakeBold(); title.SetFont(f)
        main.Add(title, 0, wx.ALL | wx.CENTER, 8)

        # Chat display
        self.display = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.display.SetMinSize((-1, 320))
        main.Add(self.display, 1, wx.EXPAND | wx.ALL, 8)

        # Quick prompts
        quick = wx.BoxSizer(wx.HORIZONTAL)
        q1 = wx.Button(self, label="Places in Kerala")
        q1.Bind(wx.EVT_BUTTON, lambda e: self._send_quick("Places in Kerala"))
        quick.Add(q1, 0, wx.RIGHT, 6)
        q2 = wx.Button(self, label="What to see in Mysore")
        q2.Bind(wx.EVT_BUTTON, lambda e: self._send_quick("What to see in Mysore"))
        quick.Add(q2, 0, wx.RIGHT, 6)
        q3 = wx.Button(self, label="Hotels in Goa")
        q3.Bind(wx.EVT_BUTTON, lambda e: self._send_quick("Hotels in Goa"))
        quick.Add(q3, 0)
        main.Add(quick, 0, wx.ALL | wx.ALIGN_CENTER, 6)

        # input + send
        h = wx.BoxSizer(wx.HORIZONTAL)
        self.input = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.input.Bind(wx.EVT_TEXT_ENTER, self.on_send)
        h.Add(self.input, 1, wx.RIGHT, 6)
        send_btn = wx.Button(self, label="Send")
        send_btn.Bind(wx.EVT_BUTTON, self.on_send)
        h.Add(send_btn, 0)
        main.Add(h, 0, wx.EXPAND | wx.ALL, 8)

        self.SetSizer(main)

        # greeting
        self._append_bot("Hi! I'm Travel Buddy 🤖 — ask me about Indian places, hotels, or how to use the app. Try 'Places in Kerala' or 'Hotels in Mysore'.")

    def _append_bot(self, text):
        self.display.AppendText("Bot: " + text + "\n\n")

    def _append_user(self, text):
        self.display.AppendText("You: " + text + "\n")

    def _send_quick(self, text):
        self.input.SetValue(text)
        self.on_send(None)

    def on_send(self, event):
        text = self.input.GetValue().strip()
        if not text:
            return
        self._append_user(text)
        reply = self.bot.respond(text)
        self._append_bot(reply)
        self.input.Clear()
# End of Part 4
# ===============================
# PART 5 — FINAL HOOKS & STARTER
# (Wire chatbot into dashboard, ensure login shows dashboard, app starter)
# ===============================

# 1) Ensure the MainAppPanel uses the full ChatbotTab (from Part 4).
#    If Part 3 added a placeholder ChatbotTab, the definition in Part 4 overrides it,
#    so the notebook page will show the advanced ChatbotTab automatically when assembled.

# 2) Patch TravelAppFrame.on_login_success to show the real dashboard panel.
def _show_dashboard(self, username):
    """Replace the current panel with the full dashboard (MainAppPanel)."""
    panel = MainAppPanel(self, username)
    # Remove old and add new
    if self.current:
        self.current.Destroy()
    self.current = panel
    # make sure sizer contains the panel as the only child
    # clear sizer then add to avoid duplicate stacking
    try:
        for item in list(self.sizer.GetChildren()):
            self.sizer.Hide(item.GetWindow())
            item.GetWindow().Destroy()
    except Exception:
        pass
    self.sizer.Add(self.current, 1, wx.EXPAND)
    self.Layout()

# Attach the patched handler
TravelAppFrame.on_login_success = _show_dashboard

# 3) Ensure the final application starter exists and runs the frame.
if __name__ == "__main__":
    # Create the wx App
    app = wx.App(False)
    frame = TravelAppFrame()
    frame.Show()
    app.MainLoop()