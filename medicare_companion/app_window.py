import customtkinter as ctk
import sys
import os
from tkinter import messagebox
from database import DatabaseManager
from backup_manager import BackupManager
from tray_icon import SystemTrayIcon
from scheduler import BackgroundScheduler
from views import (
    FamilyOverviewView,
    DashboardView,
    MedicationsView,
    SchedulesView,
    FamilyMgmtView,
    SettingsAboutView,
    get_accent_color,
    BG_MAIN,
    BG_CARD,
    TEXT_MAIN,
    TEXT_MUTED,
    BORDER_COLOR
)

class MediCareApp(ctk.CTk):
    def __init__(self, db_path="medicare.db"):
        super().__init__()

        # Window Configurations
        self.title("MediCare Companion")
        self.geometry("980x640")
        self.resizable(False, False)
        
        # Sleek UI theme settings
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Database and Backend Services
        self.db = DatabaseManager(db_path)
        self.backup = BackupManager(self.db)
        self.active_profile_id = None
        
        # Background Daemon Services
        self.tray = SystemTrayIcon(self)
        self.scheduler = BackgroundScheduler(self.db, self)
        
        # Views dictionary
        self.active_view = None
        self.views = {}
        self.sidebar_buttons = {}

        # Build GUI Layout
        self.init_layout()
        
        # Load initially active profile (if any exists)
        self.load_initial_profile()
        
        # Default view
        self.switch_view("overview")

        # Start tray and background monitors
        self.tray.start()
        self.scheduler.start()

        # Handle window closure -> minimize to system tray instead of exiting
        self.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)

    def init_layout(self):
        # 2-column grid layout
        self.grid_columnconfigure(0, weight=0) # Sidebar
        self.grid_columnconfigure(1, weight=1) # Main Area
        self.grid_rowconfigure(0, weight=1)

        # ----------------- SIDEBAR -----------------
        sidebar = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color="#0a0b0d", border_width=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_rowconfigure(8, weight=1)

        # App Logo/Header
        logo_lbl = ctk.CTkLabel(sidebar, text="🩺 MediCare", font=("Helvetica", 18, "bold"), text_color="#10b981")
        logo_lbl.pack(anchor="w", padx=20, pady=(25, 2))
        
        sub_lbl = ctk.CTkLabel(sidebar, text="Companion Dashboard", font=("Helvetica", 9, "bold"), text_color=TEXT_MUTED)
        sub_lbl.pack(anchor="w", padx=22, pady=(0, 20))

        # Navigation items
        nav_items = [
            ("overview", "👥 Family Overview"),
            ("dashboard", "📊 Daily Dashboard"),
            ("medications", "💊 Medications"),
            ("schedules", "📅 Schedules Planner"),
            ("family_mgmt", "⚙️ Manage Profiles"),
            ("settings", "🔧 Settings & About")
        ]

        for view_key, label in nav_items:
            btn = ctk.CTkButton(
                sidebar,
                text=label,
                font=("Helvetica", 12, "bold"),
                anchor="w",
                height=38,
                corner_radius=6,
                fg_color="transparent",
                text_color=TEXT_MUTED,
                hover_color="#171921",
                command=lambda vk=view_key: self.switch_view(vk)
            )
            btn.pack(fill="x", padx=10, pady=3)
            self.sidebar_buttons[view_key] = btn

        # Version stamp
        v_lbl = ctk.CTkLabel(sidebar, text="MediCare Companion v1.0", font=("Helvetica", 8), text_color="#5e657a")
        v_lbl.pack(side="bottom", pady=15)

        # ----------------- MAIN VIEW HOLDER & HEADER -----------------
        self.right_container = ctk.CTkFrame(self, fg_color=BG_MAIN, corner_radius=0)
        self.right_container.grid(row=0, column=1, sticky="nsew")
        self.right_container.grid_columnconfigure(0, weight=1)
        self.right_container.grid_rowconfigure(0, weight=0) # Top Nav Context
        self.right_container.grid_rowconfigure(1, weight=1) # Tab views container

        # Top Nav Panel (Context & Profile Selector)
        self.topnav_frame = ctk.CTkFrame(self.right_container, fg_color="#12141c", border_width=1, border_color=BORDER_COLOR, corner_radius=0)
        self.topnav_frame.grid(row=0, column=0, sticky="ew")

        # Left: Current active profile context label
        self.context_lbl = ctk.CTkLabel(self.topnav_frame, text="CURRENT PROFILE: NONE", font=("Helvetica", 12, "bold"), text_color=TEXT_MAIN)
        self.context_lbl.pack(side="left", padx=20, pady=12)

        # Right: Profile Selector dropdown
        self.profile_selector = ctk.CTkComboBox(
            self.topnav_frame, 
            values=["Add Profile"], 
            width=200, 
            height=28,
            command=self.on_profile_selector_change,
            font=("Helvetica", 11, "bold")
        )
        self.profile_selector.pack(side="right", padx=20, pady=12)

        # Main dynamic tabs screen container
        self.main_content = ctk.CTkFrame(self.right_container, fg_color="transparent")
        self.main_content.grid(row=1, column=0, sticky="nsew")
        self.main_content.grid_columnconfigure(0, weight=1)
        self.main_content.grid_rowconfigure(0, weight=1)

    def load_initial_profile(self):
        members = self.db.get_family_members()
        # Repopulate profile selector dropdown options
        self.repopulate_profile_selector(members)
        
        if members:
            # Set first profile active
            self.set_active_profile(members[0]['id'])
        else:
            self.set_active_profile(None)

    def set_active_profile(self, profile_id):
        self.active_profile_id = profile_id
        members = self.db.get_family_members()
        
        # Find matching profile detail
        profile = next((m for m in members if m['id'] == profile_id), None)

        if profile:
            self.context_lbl.configure(text=f"CURRENT PROFILE: 👤 {profile['name'].upper()}")
            # Custom accent matching active profile
            accent = get_accent_color(profile['accent_color'])
            self.context_lbl.configure(text_color=accent['primary'])
            self.profile_selector.set(profile['name'])
        else:
            self.context_lbl.configure(text="CURRENT PROFILE: 👤 NONE (Please create a profile)", text_color=TEXT_MUTED)
            self.profile_selector.set("Select Profile...")

        # Update dependent views
        if "dashboard" in self.views:
            self.views["dashboard"].load_profile(profile_id)
        if "medications" in self.views:
            self.views["medications"].load_profile(profile_id)
        if "schedules" in self.views:
            self.views["schedules"].load_profile(profile_id)

    def repopulate_profile_selector(self, members=None):
        if members is None:
            members = self.db.get_family_members()
            
        opts = [m['name'] for m in members]
        opts.extend(["────────────────", "＋ Add Family Member", "⚙ Manage Profiles"])
        self.profile_selector.configure(values=opts)

    def on_profile_selector_change(self, choice):
        members = self.db.get_family_members()
        
        # Check special actions first
        if choice == "＋ Add Family Member":
            self.switch_view("family_mgmt")
            if "family_mgmt" in self.views:
                self.views["family_mgmt"].show_add_form()
            # Reset dropdown label
            self.restore_selector_label()
        elif choice == "⚙ Manage Profiles" or choice == "────────────────":
            self.switch_view("family_mgmt")
            self.restore_selector_label()
        else:
            # Switch to chosen profile
            profile = next((m for m in members if m['name'] == choice), None)
            if profile:
                self.set_active_profile(profile['id'])
                # Reload active view details
                if self.active_view == self.views.get("dashboard"):
                    self.views["dashboard"].refresh_dashboard()

    def restore_selector_label(self):
        if self.active_profile_id:
            profile = self.db.get_family_member(self.active_profile_id)
            if profile:
                self.profile_selector.set(profile['name'])
        else:
            self.profile_selector.set("Select Profile...")

    def switch_view(self, view_key):
        # Deselect all sidebar buttons
        for key, btn in self.sidebar_buttons.items():
            btn.configure(fg_color="transparent", text_color=TEXT_MUTED)
            
        # Select active navigation button
        if view_key in self.sidebar_buttons:
            self.sidebar_buttons[view_key].configure(fg_color="#171921", text_color=TEXT_MAIN)

        # Hide current view
        if self.active_view:
            self.active_view.grid_forget()

        # Load or initialize view
        if view_key not in self.views:
            if view_key == "overview":
                self.views[view_key] = FamilyOverviewView(self.main_content, self.db, self.set_active_profile, self.switch_view)
            elif view_key == "dashboard":
                self.views[view_key] = DashboardView(self.main_content, self.db, self.switch_view, self.show_medication_taken_modal)
            elif view_key == "medications":
                self.views[view_key] = MedicationsView(self.main_content, self.db)
            elif view_key == "schedules":
                self.views[view_key] = SchedulesView(self.main_content, self.db)
            elif view_key == "family_mgmt":
                self.views[view_key] = FamilyMgmtView(self.main_content, self.db, self.on_profile_management_action)
            elif view_key == "settings":
                self.views[view_key] = SettingsAboutView(self.main_content, self.db, self.backup, self.on_backup_restored)

        # Connect profile context constraints
        if view_key in ["dashboard", "medications", "schedules"]:
            self.views[view_key].load_profile(self.active_profile_id)

        self.active_view = self.views[view_key]
        self.active_view.grid(row=0, column=0, sticky="nsew")

        # Refreshes
        if view_key == "overview":
            self.views[view_key].refresh_overview()
        elif view_key == "dashboard":
            self.views[view_key].refresh_dashboard()
        elif view_key == "medications":
            self.views[view_key].refresh_medications()
        elif view_key == "schedules":
            self.views[view_key].refresh_schedules()
        elif view_key == "family_mgmt":
            self.views[view_key].refresh_profiles()
        elif view_key == "settings":
            self.views[view_key].refresh_view()

    # --- Callbacks ---
    def on_profile_management_action(self, updated_profile_id=None):
        # Triggered when profiles are added, edited, or deleted
        members = self.db.get_family_members()
        self.repopulate_profile_selector(members)
        
        # If active profile was deleted or doesn't exist anymore, reset
        if updated_profile_id:
            self.set_active_profile(updated_profile_id)
        elif self.active_profile_id not in [m['id'] for m in members]:
            self.load_initial_profile()
        else:
            # Simple refresh of selector display
            self.restore_selector_label()

    def on_backup_restored(self):
        # Refresh everything
        self.load_initial_profile()
        self.switch_view("overview")

    # --- Double Checked Modals ---
    def show_medication_taken_modal(self, member, schedule, refresh_callback):
        # Sleek confirmation window
        confirm_win = ctk.CTkToplevel(self)
        confirm_win.title("Confirm Medication Intake")
        confirm_win.geometry("400x320")
        confirm_win.resizable(False, False)
        confirm_win.attributes("-topmost", True)
        
        inner = ctk.CTkFrame(confirm_win, fg_color=BG_CARD, corner_radius=0)
        inner.pack(fill="both", expand=True)

        ctk.CTkLabel(inner, text="Confirm Medication Intake", font=("Helvetica", 14, "bold"), text_color="#10b981").pack(pady=(20, 10))

        # Warning/Alert box preventing mix-ups
        box = ctk.CTkFrame(inner, fg_color=BG_MAIN, border_width=1, border_color=BORDER_COLOR, corner_radius=8)
        box.pack(fill="x", padx=25, pady=10)

        ctk.CTkLabel(box, text="Are you confirming this medication for:", font=("Helvetica", 11), text_color=TEXT_MUTED).pack(pady=(8, 2))
        
        # Prominent Family Member Name
        accent = get_accent_color(member['accent_color'])
        ctk.CTkLabel(box, text=f"👤 {member['name'].upper()}", font=("Helvetica", 16, "bold"), text_color=accent['primary']).pack(pady=(2, 6))

        # Med details
        med_desc = f"{schedule['medication_name']}\n{schedule['dosage']} {schedule['dosage_unit']} – {schedule['quantity']} {schedule['quantity_unit']} @ {schedule['time']}"
        ctk.CTkLabel(box, text=med_desc, font=("Helvetica", 12, "bold"), text_color=TEXT_MAIN, justify="center").pack(pady=(0, 10))

        # Optional notes input
        ctk.CTkLabel(inner, text="Optional Notes (e.g. Taken with juice)", font=("Helvetica", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=25, pady=(5, 1))
        notes_entry = ctk.CTkEntry(inner, placeholder_text="Add intake logs note...", height=28)
        notes_entry.pack(fill="x", padx=25, pady=(0, 15))

        btn_frame = ctk.CTkFrame(inner, fg_color="transparent")
        btn_frame.pack(fill="x", padx=25, pady=5)

        def confirm_taken():
            self.db.log_medication(
                member['id'], 
                schedule['medication_id'], 
                schedule['time'], 
                'Taken', 
                notes_entry.get().strip() or None
            )
            confirm_win.destroy()
            refresh_callback()

        btn_yes = ctk.CTkButton(btn_frame, text="✓ Confirm Taken", font=("Helvetica", 11, "bold"),
                                 fg_color="#10b981", hover_color="#059669", height=32, command=confirm_taken)
        btn_yes.pack(side="left", fill="x", expand=True, padx=(0, 5))

        btn_no = ctk.CTkButton(btn_frame, text="Cancel", font=("Helvetica", 11, "bold"),
                               fg_color="#2e3244", hover_color="#3a3f55", height=32, command=confirm_win.destroy)
        btn_no.pack(side="left", padx=(5, 0))

    # --- Background alerts triggers ---
    def show_medication_alert(self, member, schedule):
        # Bring app window forward (force window focus)
        self.deiconify()
        self.lift()
        self.focus_force()
        
        # Show double-confirm taken window directly!
        self.show_medication_taken_modal(
            member, 
            schedule, 
            lambda: self.views["dashboard"].refresh_dashboard() if self.active_view == self.views.get("dashboard") else None
        )

    def show_water_alert(self, member, amount_ml):
        self.deiconify()
        self.lift()
        self.focus_force()

        alert_win = ctk.CTkToplevel(self)
        alert_win.title("Water Reminder Alert")
        alert_win.geometry("380x240")
        alert_win.resizable(False, False)
        alert_win.attributes("-topmost", True)

        inner = ctk.CTkFrame(alert_win, fg_color=BG_CARD, corner_radius=0)
        inner.pack(fill="both", expand=True)

        ctk.CTkLabel(inner, text="💧 HYDRATION ALERT", font=("Helvetica", 14, "bold"), text_color="#3b82f6").pack(pady=(20, 10))

        box = ctk.CTkFrame(inner, fg_color=BG_MAIN, border_width=1, border_color=BORDER_COLOR, corner_radius=8)
        box.pack(fill="x", padx=25, pady=5)

        accent = get_accent_color(member['accent_color'])
        ctk.CTkLabel(box, text=f"👤 {member['name'].upper()} needs to drink water.", font=("Helvetica", 12, "bold"), text_color=TEXT_MAIN).pack(pady=(10, 2))
        ctk.CTkLabel(box, text=f"Target: {amount_ml} ml", font=("Helvetica", 15, "bold"), text_color=accent['primary']).pack(pady=(2, 10))

        btn_frame = ctk.CTkFrame(inner, fg_color="transparent")
        btn_frame.pack(fill="x", padx=25, pady=15)

        def log_drink():
            self.db.log_water(member['id'], amount_ml)
            alert_win.destroy()
            if self.active_view == self.views.get("dashboard") and self.active_profile_id == member['id']:
                self.views["dashboard"].refresh_dashboard()

        btn_log = ctk.CTkButton(btn_frame, text="✓ Log Drink", font=("Helvetica", 11, "bold"),
                                 fg_color="#3b82f6", hover_color="#2563eb", height=32, command=log_drink)
        btn_log.pack(side="left", fill="x", expand=True, padx=(0, 5))

        btn_close = ctk.CTkButton(btn_frame, text="Dismiss", font=("Helvetica", 11, "bold"),
                                  fg_color="#2e3244", hover_color="#3a3f55", height=32, command=alert_win.destroy)
        btn_close.pack(side="left", padx=(5, 0))

    # --- Minimize to System Tray Logic ---
    def minimize_to_tray(self):
        self.withdraw() # Hide window
        # Show native tray bubble
        if self.tray and self.tray.icon:
            self.tray.icon.notify("MediCare Companion is running in the background and monitoring schedules.", "MediCare Companion Minimized")

    def restore_from_tray(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def quit_app(self):
        # Stop background threads safely
        self.scheduler.stop()
        self.tray.stop()
        
        # Destroy window
        self.destroy()
        sys.exit(0)
