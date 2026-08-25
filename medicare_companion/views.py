import customtkinter as ctk
import os
import json
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox
from PIL import Image

# Accent colors mapping
ACCENT_COLORS = {
    'Blue': {'primary': '#3b82f6', 'hover': '#2563eb', 'bg': '#1e3a8a'},
    'Green': {'primary': '#10b981', 'hover': '#059669', 'bg': '#064e3b'},
    'Purple': {'primary': '#8b5cf6', 'hover': '#7c3aed', 'bg': '#4c1d95'},
    'Red': {'primary': '#ef4444', 'hover': '#dc2626', 'bg': '#7f1d1d'},
    'Orange': {'primary': '#f97316', 'hover': '#ea580c', 'bg': '#7c2d12'},
}

def get_accent_color(color_name):
    return ACCENT_COLORS.get(color_name, ACCENT_COLORS['Blue'])

# Common styling constants
BG_MAIN = "#0e0f12"
BG_CARD = "#171921"
BG_CARD_LIGHT = "#212431"
TEXT_MAIN = "#f1f5f9"
TEXT_MUTED = "#94a3b8"
BORDER_COLOR = "#2e3244"

# --- Subclass custom frames for different views ---

class FamilyOverviewView(ctk.CTkScrollableFrame):
    def __init__(self, parent, db, switch_profile_callback, switch_view_callback):
        super().__init__(parent, fg_color="transparent")
        self.db = db
        self.switch_profile = switch_profile_callback
        self.switch_view = switch_view_callback
        self.grid_columnconfigure(0, weight=1)
        self.refresh_overview()

    def refresh_overview(self):
        # Clear children
        for widget in self.winfo_children():
            widget.destroy()

        # Header Title
        title_frame = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        title_frame.grid(row=0, column=0, padx=15, pady=(15, 10), sticky="ew")
        title_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(title_frame, text="👥 FAMILY STATUS OVERVIEW", font=("Helvetica", 16, "bold"), text_color="#10b981").grid(row=0, column=0, sticky="w", padx=20, pady=15)

        # Overview Grid
        grid_frame = ctk.CTkFrame(self, fg_color="transparent")
        grid_frame.grid(row=1, column=0, padx=15, pady=5, sticky="ew")
        grid_frame.grid_columnconfigure((0, 1), weight=1)

        overview_data = self.db.get_family_overview_data()

        if not overview_data:
            empty_lbl = ctk.CTkLabel(grid_frame, text="No active family profiles. Go to Family Management to add one.", font=("Helvetica", 13), text_color=TEXT_MUTED)
            empty_lbl.grid(row=0, column=0, columnspan=2, pady=40)
            return

        row_idx = 0
        col_idx = 0
        for data in overview_data:
            m = data['member']
            total = data['total_today']
            completed = data['completed_today']
            next_s = data['next_schedule']
            accent = get_accent_color(m['accent_color'])

            # Member Card
            card = ctk.CTkFrame(grid_frame, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
            card.grid(row=row_idx, column=col_idx, padx=8, pady=8, sticky="nsew")
            card.grid_columnconfigure(0, weight=1)

            # Avatar and Name Header
            header_frame = ctk.CTkFrame(card, fg_color="transparent")
            header_frame.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 5))
            
            # Avatar circle simulator
            avatar_lbl = ctk.CTkLabel(header_frame, text="👤", font=("Helvetica", 24), text_color=accent['primary'])
            avatar_lbl.pack(side="left", padx=(0, 10))

            name_lbl = ctk.CTkLabel(header_frame, text=m['name'].upper(), font=("Helvetica", 14, "bold"), text_color=TEXT_MAIN)
            name_lbl.pack(side="left")

            # Status pill
            status_color = "#10b981" if total == completed and total > 0 else "#3b82f6"
            status_text = "✓ Completed" if total == completed and total > 0 else "Pending"
            if total == 0:
                status_text = "No schedules"
                status_color = TEXT_MUTED
            
            status_badge = ctk.CTkLabel(card, text=f" {status_text} ", font=("Helvetica", 10, "bold"), fg_color=status_color, text_color="#ffffff", corner_radius=4)
            status_badge.grid(row=0, column=0, sticky="ne", padx=15, pady=15)

            # Progress details
            progress_val = (completed / total) if total > 0 else 0.0
            p_bar = ctk.CTkProgressBar(card, progress_color=accent['primary'], fg_color=BORDER_COLOR, height=6)
            p_bar.grid(row=1, column=0, sticky="ew", padx=15, pady=8)
            p_bar.set(progress_val)

            prog_lbl = ctk.CTkLabel(card, text=f"Today's Medicines: {completed} / {total} completed", font=("Helvetica", 11, "bold"), text_color=TEXT_MUTED, anchor="w")
            prog_lbl.grid(row=2, column=0, sticky="w", padx=15, pady=2)

            # Next scheduled info
            if next_s:
                next_text = f"Next: {next_s['time']} — {next_s['medication_name']}"
            else:
                next_text = "✓ All medicines done" if total > 0 else "No medication scheduled"
                
            next_lbl = ctk.CTkLabel(card, text=next_text, font=("Helvetica", 11), text_color=TEXT_MAIN, anchor="w")
            next_lbl.grid(row=3, column=0, sticky="w", padx=15, pady=(5, 15))

            # Hover actions & click behavior
            # Bind card click to open this member's profile
            def select_and_go(mid=m['id']):
                self.switch_profile(mid)
                self.switch_view("dashboard")

            # CTkButton to switch
            btn_open = ctk.CTkButton(card, text="Open Profile Dashboard", font=("Helvetica", 11, "bold"),
                                      fg_color="#2e3244", hover_color=accent['primary'], height=30, command=select_and_go)
            btn_open.grid(row=4, column=0, sticky="ew", padx=15, pady=(0, 15))

            col_idx += 1
            if col_idx > 1:
                col_idx = 0
                row_idx += 1


class DashboardView(ctk.CTkScrollableFrame):
    def __init__(self, parent, db, switch_view_callback, show_taken_confirmation_callback):
        super().__init__(parent, fg_color="transparent")
        self.db = db
        self.switch_view = switch_view_callback
        self.show_taken_confirmation = show_taken_confirmation_callback
        self.grid_columnconfigure(0, weight=1)
        self.profile = None

    def load_profile(self, profile_id):
        self.profile = self.db.get_family_member(profile_id)
        self.refresh_dashboard()

    def refresh_dashboard(self):
        # Clear children
        for widget in self.winfo_children():
            widget.destroy()

        if not self.profile:
            no_prof_lbl = ctk.CTkLabel(self, text="Please select a family member profile from the top dropdown or create one.", font=("Helvetica", 13), text_color=TEXT_MUTED)
            no_prof_lbl.pack(pady=50)
            return

        accent = get_accent_color(self.profile['accent_color'])

        # 1. Header context banner
        header_card = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        header_card.grid(row=0, column=0, padx=15, pady=(15, 10), sticky="ew")
        header_card.grid_columnconfigure(0, weight=1)

        time_of_day = "GOOD MORNING"
        hour = datetime.now().hour
        if 12 <= hour < 17:
            time_of_day = "GOOD AFTERNOON"
        elif hour >= 17:
            time_of_day = "GOOD EVENING"

        ctk.CTkLabel(header_card, text=f"👋 {time_of_day}, CAREGIVER", font=("Helvetica", 11, "bold"), text_color=TEXT_MUTED).grid(row=0, column=0, sticky="w", padx=20, pady=(15, 2))
        
        title_sub_frame = ctk.CTkFrame(header_card, fg_color="transparent")
        title_sub_frame.grid(row=1, column=0, sticky="w", padx=20, pady=(0, 15))
        
        ctk.CTkLabel(title_sub_frame, text="Medication schedule for: ", font=("Helvetica", 14), text_color=TEXT_MAIN).pack(side="left")
        ctk.CTkLabel(title_sub_frame, text=self.profile['name'].upper(), font=("Helvetica", 14, "bold"), text_color=accent['primary']).pack(side="left")

        # 2. MEDICINE DUE NOW (Alert card)
        due_card = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=accent['primary'], corner_radius=12)
        due_card.grid(row=2, column=0, padx=15, pady=8, sticky="ew")
        due_card.grid_columnconfigure(0, weight=1)

        # Get schedules and logs to find what's due now
        schedules = self.db.get_schedules(self.profile['id'], enabled_only=True)
        logs = self.db.get_medication_logs_today(self.profile['id'])
        taken_med_times = set(f"{l['medication_id']}@{l['scheduled_time']}" for l in logs)

        due_meds = []
        now_dt = datetime.now()
        
        for s in schedules:
            sched_key = f"{s['medication_id']}@{s['time']}"
            if sched_key not in taken_med_times:
                # Calculate if schedule time is close (within last 3 hours or coming up in next 30 min)
                try:
                    sched_time_dt = datetime.strptime(s['time'], "%I:%M %p")
                    sched_time_dt = sched_time_dt.replace(year=now_dt.year, month=now_dt.month, day=now_dt.day)
                    
                    diff_hours = (now_dt - sched_time_dt).total_seconds() / 3600.0
                    
                    # If scheduled time was in the last 4 hours or is in the next 1 hour, show as due now
                    if -1.0 <= diff_hours <= 4.0:
                        due_meds.append(s)
                except Exception as e:
                    print("Error calculating due:", e)

        if due_meds:
            # Sort due meds by schedule time
            due_meds.sort(key=lambda x: x['time'])
            first_due = due_meds[0]
            
            lbl_title = ctk.CTkLabel(due_card, text="🚨 MEDICINE DUE NOW / RECENTLY", font=("Helvetica", 12, "bold"), text_color=accent['primary'])
            lbl_title.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 5))
            
            med_info_frame = ctk.CTkFrame(due_card, fg_color=BG_CARD_LIGHT, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
            med_info_frame.grid(row=1, column=0, sticky="ew", padx=15, pady=5)
            med_info_frame.grid_columnconfigure(0, weight=1)

            lbl_med_name = ctk.CTkLabel(med_info_frame, text=first_due['medication_name'], font=("Helvetica", 16, "bold"), text_color=TEXT_MAIN)
            lbl_med_name.grid(row=0, column=0, sticky="w", padx=15, pady=(10, 2))
            
            details_str = f"{first_due['dosage']} {first_due['dosage_unit']} – {first_due['quantity']} {first_due['quantity_unit']} • {first_due['food_relation']}"
            lbl_med_details = ctk.CTkLabel(med_info_frame, text=details_str, font=("Helvetica", 12, "bold"), text_color=TEXT_MUTED)
            lbl_med_details.grid(row=1, column=0, sticky="w", padx=15, pady=(0, 2))

            if first_due['instructions']:
                lbl_inst = ctk.CTkLabel(med_info_frame, text=f"Instruction: {first_due['instructions']}", font=("Helvetica", 11, "italic"), text_color=TEXT_MUTED)
                lbl_inst.grid(row=2, column=0, sticky="w", padx=15, pady=(0, 10))
            else:
                lbl_inst = ctk.CTkLabel(med_info_frame, text="", height=0)
                lbl_inst.grid(row=2, column=0, sticky="w", padx=15, pady=(0, 5))

            # Right side confirmation buttons inside due_card
            control_frame = ctk.CTkFrame(due_card, fg_color="transparent")
            control_frame.grid(row=2, column=0, sticky="ew", padx=15, pady=(10, 15))

            time_lbl = ctk.CTkLabel(control_frame, text=f"Scheduled Time: {first_due['time']} • (Order {first_due['order_number']})", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN)
            time_lbl.pack(side="left", padx=5)

            def mark_taken():
                self.show_taken_confirmation(self.profile, first_due, self.refresh_dashboard)

            def mark_skip():
                self.db.log_medication(self.profile['id'], first_due['medication_id'], first_due['time'], 'Skipped')
                self.refresh_dashboard()

            btn_taken = ctk.CTkButton(control_frame, text="✓ Confirm Taken", font=("Helvetica", 11, "bold"),
                                      fg_color=accent['primary'], hover_color=accent['hover'], height=28, command=mark_taken)
            btn_taken.pack(side="right", padx=5)

            btn_skip = ctk.CTkButton(control_frame, text="Skip", font=("Helvetica", 11, "bold"),
                                     fg_color="#2e3244", hover_color="#3a3f55", height=28, width=60, command=mark_skip)
            btn_skip.pack(side="right", padx=5)

        else:
            lbl_title = ctk.CTkLabel(due_card, text="✓ ALL MEDS COMPLETED FOR THIS PERIOD", font=("Helvetica", 12, "bold"), text_color="#10b981")
            lbl_title.grid(row=0, column=0, sticky="w", padx=20, pady=15)
            
            lbl_desc = ctk.CTkLabel(due_card, text="No medications are currently pending in the active time window.", font=("Helvetica", 11), text_color=TEXT_MUTED)
            lbl_desc.grid(row=1, column=0, sticky="w", padx=20, pady=(0, 15))

        # 3. Water Tracker Card
        water_card = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        water_card.grid(row=3, column=0, padx=15, pady=8, sticky="ew")
        water_card.grid_columnconfigure(0, weight=1)

        water_settings = self.db.get_water_settings(self.profile['id'])
        target = water_settings['daily_target_ml']
        today_intake = self.db.get_water_intake_today(self.profile['id'])
        pct = (today_intake / target) if target > 0 else 0.0
        pct = min(1.0, pct)

        water_lbl = ctk.CTkLabel(water_card, text="💧 WATER TRACKER", font=("Helvetica", 12, "bold"), text_color="#3b82f6")
        water_lbl.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 5))

        w_status_lbl = ctk.CTkLabel(water_card, text=f"{today_intake} ml of {target} ml reached ({int(pct*100)}%)", font=("Helvetica", 13, "bold"), text_color=TEXT_MAIN)
        w_status_lbl.grid(row=0, column=0, sticky="e", padx=20, pady=(15, 5))

        w_bar = ctk.CTkProgressBar(water_card, progress_color="#3b82f6", fg_color=BORDER_COLOR, height=12)
        w_bar.grid(row=1, column=0, sticky="ew", padx=20, pady=10)
        w_bar.set(pct)

        # Log buttons
        log_frame = ctk.CTkFrame(water_card, fg_color="transparent")
        log_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(5, 15))

        lbl_log_title = ctk.CTkLabel(log_frame, text=f"Hydration Reminder: Every {water_settings['interval_minutes']} mins", font=("Helvetica", 11, "bold"), text_color=TEXT_MUTED)
        lbl_log_title.pack(side="left")

        def add_water(amount):
            self.db.log_water(self.profile['id'], amount)
            self.refresh_dashboard()

        # Input custom amount
        def add_custom_water():
            # Prompt dialog
            dialog = ctk.CTkInputDialog(text="Enter amount in ml:", title="Log Custom Water")
            val = dialog.get_input()
            if val:
                try:
                    amt = int(val)
                    if amt > 0:
                        add_water(amt)
                except:
                    messagebox.showerror("Error", "Please enter a valid positive integer.")

        btn_add_std = ctk.CTkButton(log_frame, text=f"+ Log {water_settings['amount_ml']} ml", font=("Helvetica", 11, "bold"),
                                     fg_color="#3b82f6", hover_color="#2563eb", height=28, command=lambda: add_water(water_settings['amount_ml']))
        btn_add_std.pack(side="right", padx=5)

        btn_add_custom = ctk.CTkButton(log_frame, text="+ Custom", font=("Helvetica", 11, "bold"),
                                       fg_color="#2e3244", hover_color="#3a3f55", height=28, command=add_custom_water)
        btn_add_custom.pack(side="right", padx=5)

        # 4. Today's Full Schedule Checklist
        checklist_card = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        checklist_card.grid(row=4, column=0, padx=15, pady=8, sticky="ew")
        checklist_card.grid_columnconfigure(0, weight=1)

        checklist_lbl = ctk.CTkLabel(checklist_card, text="📋 TODAY'S SCHEDULE CHECKLIST", font=("Helvetica", 12, "bold"), text_color=TEXT_MAIN)
        checklist_lbl.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 10))

        if not schedules:
            empty_sched_lbl = ctk.CTkLabel(checklist_card, text="No medications scheduled. Go to Schedules to add some.", font=("Helvetica", 11), text_color=TEXT_MUTED)
            empty_sched_lbl.grid(row=1, column=0, pady=20, padx=20, sticky="w")
        else:
            row_c = 1
            for s in schedules:
                sched_key = f"{s['medication_id']}@{s['time']}"
                
                # Check status today
                status_today = "Pending"
                notes_today = ""
                for l in logs:
                    if l['medication_id'] == s['medication_id'] and l['scheduled_time'] == s['time']:
                        status_today = l['status']
                        notes_today = l['notes']
                        break
                
                item_frame = ctk.CTkFrame(checklist_card, fg_color=BG_CARD_LIGHT if status_today == "Pending" else "#1c2c23" if status_today == "Taken" else "#2c1c1c",
                                          corner_radius=8, border_width=1, border_color=BORDER_COLOR)
                item_frame.grid(row=row_c, column=0, sticky="ew", padx=15, pady=4)
                item_frame.grid_columnconfigure(0, weight=1)
                
                # Info text
                info_text = f"{s['time']} — {s['medication_name']} ({s['dosage']} {s['dosage_unit']} – {s['quantity']} {s['quantity_unit']})"
                if status_today != "Pending":
                    info_text += f" [{status_today.upper()}]"
                    
                lbl_info = ctk.CTkLabel(item_frame, text=info_text, font=("Helvetica", 11, "bold" if status_today == "Pending" else "normal"),
                                        text_color=TEXT_MAIN if status_today == "Pending" else "#10b981" if status_today == "Taken" else "#ef4444")
                lbl_info.pack(side="left", padx=15, pady=10)
                
                # Button control
                btn_frame = ctk.CTkFrame(item_frame, fg_color="transparent")
                btn_frame.pack(side="right", padx=15)
                
                if status_today == "Pending":
                    # Mark taken button
                    def make_taken_callback(schedule_item=s):
                        self.show_taken_confirmation(self.profile, schedule_item, self.refresh_dashboard)
                        
                    btn_chk = ctk.CTkButton(btn_frame, text="✓ Take", font=("Helvetica", 10, "bold"),
                                            fg_color=accent['primary'], hover_color=accent['hover'], height=24, width=50, command=make_taken_callback)
                    btn_chk.pack(side="left")
                else:
                    # Clear/Undo button
                    def make_clear_callback(schedule_item=s):
                        # Delete from logs for today
                        conn = self.db.get_connection()
                        cursor = conn.cursor()
                        today_start = datetime.now().strftime("%Y-%m-%d 00:00:00")
                        cursor.execute("""
                            DELETE FROM medication_logs
                            WHERE profile_id = ? AND medication_id = ? AND scheduled_time = ? AND actual_time >= ?
                        """, (self.profile['id'], schedule_item['medication_id'], schedule_item['time'], today_start))
                        conn.commit()
                        conn.close()
                        self.refresh_dashboard()

                    btn_undo = ctk.CTkButton(btn_frame, text="Undo", font=("Helvetica", 10, "bold"),
                                             fg_color="#2e3244", hover_color="#3a3f55", height=24, width=50, command=make_clear_callback)
                    btn_undo.pack(side="left")
                    
                row_c += 1
            
            # Pad bottom
            ctk.CTkLabel(checklist_card, text="", height=1).grid(row=row_c, column=0, pady=5)


class MedicationsView(ctk.CTkFrame):
    def __init__(self, parent, db):
        super().__init__(parent, fg_color="transparent")
        self.db = db
        self.profile_id = None
        self.editing_med_id = None # Tracks if editing or adding
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.init_layout()

    def init_layout(self):
        # 1. Header controls (Search & Filter)
        ctrl_frame = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        ctrl_frame.grid(row=0, column=0, padx=15, pady=(15, 6), sticky="ew")
        
        ctk.CTkLabel(ctrl_frame, text="🔍", font=("Helvetica", 14)).pack(side="left", padx=(15, 5), pady=12)
        
        self.search_entry = ctk.CTkEntry(ctrl_frame, placeholder_text="Search medicines...", width=180, height=28)
        self.search_entry.pack(side="left", padx=5)
        self.search_entry.bind("<KeyRelease>", lambda e: self.refresh_medications())

        # Filters
        self.filter_btn = ctk.CTkSegmentedButton(
            ctrl_frame, 
            values=["All", "Active", "Inactive", "Morning", "Afternoon", "Evening", "Night"],
            font=("Helvetica", 10, "bold"),
            command=lambda v: self.refresh_medications()
        )
        self.filter_btn.pack(side="left", padx=15)
        self.filter_btn.set("All")

        self.btn_new = ctk.CTkButton(ctrl_frame, text="＋ Add Medication", font=("Helvetica", 11, "bold"),
                                     fg_color="#10b981", hover_color="#059669", height=28, command=self.show_add_form)
        self.btn_new.pack(side="right", padx=15)

        # 2. Main content area (Split layout: List on left, form hidden or on right)
        self.content_splitter = ctk.CTkFrame(self, fg_color="transparent")
        self.content_splitter.grid(row=2, column=0, padx=15, pady=6, sticky="nsew")
        self.content_splitter.grid_columnconfigure(0, weight=2) # List
        self.content_splitter.grid_columnconfigure(1, weight=1) # Form
        self.content_splitter.grid_rowconfigure(0, weight=1)

        # Scrollable medications list
        self.list_frame = ctk.CTkScrollableFrame(self.content_splitter, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        self.list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.list_frame.grid_columnconfigure(0, weight=1)

        # Side form (Add/Edit)
        self.form_frame = ctk.CTkFrame(self.content_splitter, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        self.form_frame.grid_columnconfigure(0, weight=1)
        # Hidden by default

    def load_profile(self, profile_id):
        self.profile_id = profile_id
        self.hide_form()
        self.refresh_medications()

    def refresh_medications(self):
        # Clear list
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        if not self.profile_id:
            return

        query = self.search_entry.get()
        filt = self.filter_btn.get()
        meds = self.db.get_medications(self.profile_id, search_query=query, filter_type=filt)

        if not meds:
            lbl_empty = ctk.CTkLabel(self.list_frame, text="No medications found.", font=("Helvetica", 12), text_color=TEXT_MUTED)
            lbl_empty.pack(pady=40)
            return

        for m in meds:
            card = ctk.CTkFrame(self.list_frame, fg_color=BG_CARD_LIGHT if m['active'] else "#17181f",
                                  border_width=1, border_color=BORDER_COLOR, corner_radius=8)
            card.pack(fill="x", padx=10, pady=5)
            card.grid_columnconfigure(0, weight=1)
            
            # Med primary details
            info_frame = ctk.CTkFrame(card, fg_color="transparent")
            info_frame.grid(row=0, column=0, sticky="w", padx=15, pady=10)
            
            name_text = m['name']
            if m['generic_name']:
                name_text += f" ({m['generic_name']})"
            if not m['active']:
                name_text += " [INACTIVE]"

            lbl_name = ctk.CTkLabel(info_frame, text=name_text, font=("Helvetica", 13, "bold"), text_color=TEXT_MAIN if m['active'] else TEXT_MUTED)
            lbl_name.grid(row=0, column=0, sticky="w")

            desc_text = f"Dosage: {m['dosage']} {m['dosage_unit']}  •  Quantity: {m['quantity']} {m['quantity_unit']}  •  {m['food_relation']}"
            if m['instructions']:
                desc_text += f"  •  Note: {m['instructions']}"
            lbl_desc = ctk.CTkLabel(info_frame, text=desc_text, font=("Helvetica", 11), text_color=TEXT_MUTED)
            lbl_desc.grid(row=1, column=0, sticky="w", pady=(2, 0))

            # Controls (Edit / Delete)
            btn_frame = ctk.CTkFrame(card, fg_color="transparent")
            btn_frame.grid(row=0, column=1, sticky="e", padx=15)

            # Bind edit callback
            def edit_med_cb(med=m):
                self.show_edit_form(med)

            # Bind delete callback
            def delete_med_cb(med=m):
                # Double confirm
                if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to delete {med['name']}? This will remove all its schedules and history logs."):
                    self.db.delete_medication(med['id'])
                    self.refresh_medications()
                    self.hide_form()

            btn_edit = ctk.CTkButton(btn_frame, text="✏️ Edit", font=("Helvetica", 10, "bold"),
                                     fg_color="#2e3244", hover_color="#3b82f6", height=24, width=55, command=edit_med_cb)
            btn_edit.pack(side="left", padx=3)

            btn_del = ctk.CTkButton(btn_frame, text="🗑️ Delete", font=("Helvetica", 10, "bold"),
                                    fg_color="#7f1d1d", hover_color="#dc2626", height=24, width=55, command=delete_med_cb)
            btn_del.pack(side="left", padx=3)

    def show_add_form(self):
        self.editing_med_id = None
        self.render_form("ADD NEW MEDICATION")

    def show_edit_form(self, med):
        self.editing_med_id = med['id']
        self.render_form("EDIT MEDICATION", med)

    def hide_form(self):
        self.form_frame.grid_forget()

    def render_form(self, title, med=None):
        # Unpack form first
        self.form_frame.grid_forget()
        
        # Destroy previous components in form
        for w in self.form_frame.winfo_children():
            w.destroy()
            
        # Repack form on right pane
        self.form_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        
        # Scrollable panel in form just in case
        scroll_form = ctk.CTkScrollableFrame(self.form_frame, fg_color="transparent")
        scroll_form.pack(fill="both", expand=True, padx=5, pady=5)
        scroll_form.grid_columnconfigure(0, weight=1)

        # Title
        ctk.CTkLabel(scroll_form, text=title, font=("Helvetica", 13, "bold"), text_color="#10b981").grid(row=0, column=0, sticky="w", padx=15, pady=10)

        # Inputs
        # 1. Medicine Name
        ctk.CTkLabel(scroll_form, text="Medicine Name *", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=1, column=0, sticky="w", padx=15, pady=(5, 1))
        name_entry = ctk.CTkEntry(scroll_form, height=28)
        name_entry.grid(row=2, column=0, sticky="ew", padx=15)
        if med: name_entry.insert(0, med['name'])

        # 2. Generic Name
        ctk.CTkLabel(scroll_form, text="Generic Name (Optional)", font=("Helvetica", 11), text_color=TEXT_MUTED).grid(row=3, column=0, sticky="w", padx=15, pady=(5, 1))
        generic_entry = ctk.CTkEntry(scroll_form, height=28)
        generic_entry.grid(row=4, column=0, sticky="ew", padx=15)
        if med and med['generic_name']: generic_entry.insert(0, med['generic_name'])

        # 3. Dosage Value & Dosage Unit
        dosage_frame = ctk.CTkFrame(scroll_form, fg_color="transparent")
        dosage_frame.grid(row=5, column=0, sticky="ew", padx=15, pady=(5, 1))
        dosage_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(dosage_frame, text="Dosage Value *", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(dosage_frame, text="Unit *", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=0, column=1, sticky="w", padx=(10, 0))
        
        dosage_val_entry = ctk.CTkEntry(dosage_frame, height=28, width=100)
        dosage_val_entry.grid(row=1, column=0, sticky="ew")
        if med: dosage_val_entry.insert(0, str(med['dosage']))

        unit_opts = ["mg", "g", "mcg", "ml", "tablet", "tablets", "capsule", "capsules", "drop", "drops", "puff", "puffs", "sachet", "custom"]
        unit_cb = ctk.CTkComboBox(dosage_frame, values=unit_opts, height=28, width=100)
        unit_cb.grid(row=1, column=1, padx=(10, 0))
        if med: 
            if med['dosage_unit'] in unit_opts:
                unit_cb.set(med['dosage_unit'])
            else:
                unit_cb.set("custom")
                # We can handle custom entry logic
        else:
            unit_cb.set("mg")

        # 4. Quantity & Quantity Unit
        qty_frame = ctk.CTkFrame(scroll_form, fg_color="transparent")
        qty_frame.grid(row=6, column=0, sticky="ew", padx=15, pady=(5, 1))
        qty_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(qty_frame, text="Quantity *", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(qty_frame, text="Unit *", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=0, column=1, sticky="w", padx=(10, 0))

        qty_val_entry = ctk.CTkEntry(qty_frame, height=28, width=100)
        qty_val_entry.grid(row=1, column=0, sticky="ew")
        if med: qty_val_entry.insert(0, str(med['quantity']))
        else: qty_val_entry.insert(0, "1")

        qty_unit_opts = ["tablet", "tablets", "capsule", "capsules", "ml", "drops", "puffs", "sachets", "custom"]
        qty_unit_cb = ctk.CTkComboBox(qty_frame, values=qty_unit_opts, height=28, width=100)
        qty_unit_cb.grid(row=1, column=1, padx=(10, 0))
        if med:
            qty_unit_cb.set(med['quantity_unit'])
        else:
            qty_unit_cb.set("tablet")

        # 5. Food Relation instructions dropdown
        ctk.CTkLabel(scroll_form, text="Administration Food Relation", font=("Helvetica", 11), text_color=TEXT_MUTED).grid(row=7, column=0, sticky="w", padx=15, pady=(5, 1))
        food_opts = ["After food", "Before food", "With food", "After dinner", "Before sleeping", "On an empty stomach", "Take with water", "As instructed by doctor", "Custom"]
        food_cb = ctk.CTkComboBox(scroll_form, values=food_opts, height=28)
        food_cb.grid(row=8, column=0, sticky="ew", padx=15)
        
        # Toggle field for Custom Administration Instruction
        custom_inst_lbl = ctk.CTkLabel(scroll_form, text="Custom Instruction details", font=("Helvetica", 11), text_color=TEXT_MUTED)
        custom_inst_entry = ctk.CTkEntry(scroll_form, height=28)
        
        def on_food_change(choice):
            if choice == "Custom":
                custom_inst_lbl.grid(row=9, column=0, sticky="w", padx=15, pady=(5, 1))
                custom_inst_entry.grid(row=10, column=0, sticky="ew", padx=15)
            else:
                custom_inst_lbl.grid_forget()
                custom_inst_entry.grid_forget()

        food_cb.configure(command=on_food_change)
        
        if med:
            if med['food_relation'] in food_opts[:-1]:
                food_cb.set(med['food_relation'])
            else:
                food_cb.set("Custom")
                custom_inst_lbl.grid(row=9, column=0, sticky="w", padx=15, pady=(5, 1))
                custom_inst_entry.grid(row=10, column=0, sticky="ew", padx=15)
                custom_inst_entry.insert(0, med['food_relation'])
        else:
            food_cb.set("After food")

        # 6. Extra Instructions Notes
        ctk.CTkLabel(scroll_form, text="Doctor's Instructions / Notes", font=("Helvetica", 11), text_color=TEXT_MUTED).grid(row=11, column=0, sticky="w", padx=15, pady=(5, 1))
        inst_notes_entry = ctk.CTkEntry(scroll_form, height=28)
        inst_notes_entry.grid(row=12, column=0, sticky="ew", padx=15)
        if med and med['instructions']: inst_notes_entry.insert(0, med['instructions'])

        # 7. Active checkbox
        active_var = ctk.StringVar(value="1" if (not med or med['active'] == 1) else "0")
        active_chk = ctk.CTkCheckBox(scroll_form, text="Active (Enabled in schedule)", font=("Helvetica", 11), variable=active_var, onvalue="1", offvalue="0")
        active_chk.grid(row=13, column=0, sticky="w", padx=15, pady=12)

        # Action Buttons
        btn_action_frame = ctk.CTkFrame(scroll_form, fg_color="transparent")
        btn_action_frame.grid(row=14, column=0, sticky="ew", padx=15, pady=(5, 15))

        def save_med():
            # Validation
            name = name_entry.get().strip()
            if not name:
                messagebox.showerror("Error", "Medicine Name is required.")
                return
                
            try:
                dosage = float(dosage_val_entry.get().strip())
                quantity = float(qty_val_entry.get().strip())
            except ValueError:
                messagebox.showerror("Error", "Dosage Value and Quantity must be numeric values.")
                return

            dosage_unit = unit_cb.get().strip()
            qty_unit = qty_unit_cb.get().strip()
            
            food_relation = food_cb.get()
            if food_relation == "Custom":
                food_relation = custom_inst_entry.get().strip()
                if not food_relation:
                    food_relation = "Custom instruction"
            
            instructions = inst_notes_entry.get().strip()
            if not instructions: instructions = None
            
            active = int(active_var.get())

            if self.editing_med_id is None:
                # Add
                self.db.add_medication(
                    self.profile_id, name, generic_entry.get().strip() or None,
                    dosage, dosage_unit, quantity, qty_unit,
                    instructions, food_relation, active
                )
            else:
                # Update
                self.db.update_medication(
                    self.editing_med_id, name, generic_entry.get().strip() or None,
                    dosage, dosage_unit, quantity, qty_unit,
                    instructions, food_relation, active
                )

            self.refresh_medications()
            self.hide_form()

        btn_save = ctk.CTkButton(btn_action_frame, text="Save Changes" if med else "Create Medicine", font=("Helvetica", 11, "bold"),
                                  fg_color="#10b981", hover_color="#059669", height=32, command=save_med)
        btn_save.pack(side="left", fill="x", expand=True, padx=(0, 5))

        btn_cancel = ctk.CTkButton(btn_action_frame, text="Cancel", font=("Helvetica", 11, "bold"),
                                    fg_color="#2e3244", hover_color="#3a3f55", height=32, command=self.hide_form)
        btn_cancel.pack(side="left", padx=(5, 0))


class SchedulesView(ctk.CTkFrame):
    def __init__(self, parent, db):
        super().__init__(parent, fg_color="transparent")
        self.db = db
        self.profile_id = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.init_layout()

    def init_layout(self):
        # 1. Header Frame with "Add Schedule Link"
        ctrl_frame = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        ctrl_frame.grid(row=0, column=0, padx=15, pady=(15, 6), sticky="ew")
        
        ctk.CTkLabel(ctrl_frame, text="📅 MEDICATION ROUTINES & TIMES", font=("Helvetica", 14, "bold"), text_color="#3b82f6").pack(side="left", padx=20, pady=12)

        self.btn_new = ctk.CTkButton(ctrl_frame, text="＋ Add New Schedule", font=("Helvetica", 11, "bold"),
                                     fg_color="#3b82f6", hover_color="#2563eb", height=28, command=self.show_add_form)
        self.btn_new.pack(side="right", padx=15)

        # 2. Main split view
        self.content_splitter = ctk.CTkFrame(self, fg_color="transparent")
        self.content_splitter.grid(row=2, column=0, padx=15, pady=6, sticky="nsew")
        self.content_splitter.grid_columnconfigure(0, weight=2) # Routines
        self.content_splitter.grid_columnconfigure(1, weight=1) # Add Schedule Form
        self.content_splitter.grid_rowconfigure(0, weight=1)

        # List frame
        self.list_frame = ctk.CTkScrollableFrame(self.content_splitter, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        self.list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.list_frame.grid_columnconfigure(0, weight=1)

        # Form frame
        self.form_frame = ctk.CTkFrame(self.content_splitter, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        self.form_frame.grid_columnconfigure(0, weight=1)

    def load_profile(self, profile_id):
        self.profile_id = profile_id
        self.hide_form()
        self.refresh_schedules()

    def refresh_schedules(self):
        for w in self.list_frame.winfo_children():
            w.destroy()

        if not self.profile_id:
            return

        schedules = self.db.get_schedules(self.profile_id)

        if not schedules:
            lbl_empty = ctk.CTkLabel(self.list_frame, text="No medication routines scheduled.", font=("Helvetica", 12), text_color=TEXT_MUTED)
            lbl_empty.pack(pady=40)
            return

        # Group schedules by time
        grouped_routines = {}
        for s in schedules:
            t = s['time']
            if t not in grouped_routines:
                grouped_routines[t] = []
            grouped_routines[t].append(s)

        # Draw routines
        for time_str, routines in sorted(grouped_routines.items(), key=lambda x: datetime.strptime(x[0], "%I:%M %p").time()):
            routine_card = ctk.CTkFrame(self.list_frame, fg_color=BG_CARD_LIGHT, border_width=1, border_color=BORDER_COLOR, corner_radius=8)
            routine_card.pack(fill="x", padx=10, pady=8)
            routine_card.grid_columnconfigure(0, weight=1)

            # Header
            header = ctk.CTkFrame(routine_card, fg_color="transparent")
            header.grid(row=0, column=0, sticky="ew", padx=15, pady=(10, 5))
            ctk.CTkLabel(header, text=f"⏰ {time_str} ROUTINE", font=("Helvetica", 12, "bold"), text_color="#10b981").pack(side="left")

            # Items inside routine
            items_frame = ctk.CTkFrame(routine_card, fg_color="transparent")
            items_frame.grid(row=1, column=0, sticky="ew", padx=15, pady=5)
            items_frame.grid_columnconfigure(0, weight=1)

            for idx, r in enumerate(routines):
                item_row = ctk.CTkFrame(items_frame, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=6)
                item_row.pack(fill="x", pady=3)
                item_row.grid_columnconfigure(0, weight=1)

                details = f"Order {r['order_number']}: {r['medication_name']} ({r['dosage']} {r['dosage_unit']} – {r['quantity']} {r['quantity_unit']}) • Days: {r['days']}"
                if not r['enabled']:
                    details += " [DISABLED]"
                lbl_det = ctk.CTkLabel(item_row, text=details, font=("Helvetica", 11, "bold" if r['enabled'] else "normal"), text_color=TEXT_MAIN if r['enabled'] else TEXT_MUTED)
                lbl_det.pack(side="left", padx=10, pady=8)

                # Order adjustment controls and Delete
                btn_frame = ctk.CTkFrame(item_row, fg_color="transparent")
                btn_frame.pack(side="right", padx=10)

                # Up order control
                def make_order_cb(sched=r, direction=-1, cur_routines=routines, cur_idx=idx):
                    # Change order in database
                    if direction == -1 and cur_idx > 0:
                        # Swap order with previous
                        prev_sched = cur_routines[cur_idx - 1]
                        self.db.update_schedule_order(sched['id'], prev_sched['order_number'])
                        self.db.update_schedule_order(prev_sched['id'], sched['order_number'])
                    elif direction == 1 and cur_idx < len(cur_routines) - 1:
                        # Swap order with next
                        next_sched = cur_routines[cur_idx + 1]
                        self.db.update_schedule_order(sched['id'], next_sched['order_number'])
                        self.db.update_schedule_order(next_sched['id'], sched['order_number'])
                    self.refresh_schedules()

                # Toggle enable callback
                def make_toggle_cb(sched=r):
                    # Toggle enabled flag
                    new_val = 0 if sched['enabled'] == 1 else 1
                    self.db.update_schedule(sched['id'], sched['time'], sched['days'], sched['start_date'], sched['end_date'], sched['order_number'], new_val)
                    self.refresh_schedules()

                # Delete schedule callback
                def make_delete_cb(sched_id=r['id']):
                    if messagebox.askyesno("Confirm Deletion", "Are you sure you want to delete this medication schedule?"):
                        self.db.delete_schedule(sched_id)
                        self.refresh_schedules()

                btn_toggle = ctk.CTkButton(btn_frame, text="Disable" if r['enabled'] else "Enable", font=("Helvetica", 9, "bold"),
                                           fg_color="#2e3244", hover_color="#3b82f6", height=20, width=50, command=make_toggle_cb)
                btn_toggle.pack(side="left", padx=2)

                btn_up = ctk.CTkButton(btn_frame, text="▲", font=("Helvetica", 9), fg_color="#2e3244", hover_color="#10b981", height=20, width=25, command=lambda s=r, i=idx: make_order_cb(s, -1, routines, i))
                btn_up.pack(side="left", padx=2)
                if idx == 0: btn_up.configure(state="disabled")

                btn_dn = ctk.CTkButton(btn_frame, text="▼", font=("Helvetica", 9), fg_color="#2e3244", hover_color="#10b981", height=20, width=25, command=lambda s=r, i=idx: make_order_cb(s, 1, routines, i))
                btn_dn.pack(side="left", padx=2)
                if idx == len(routines) - 1: btn_dn.configure(state="disabled")

                btn_del = ctk.CTkButton(btn_frame, text="🗑️", font=("Helvetica", 9), fg_color="#7f1d1d", hover_color="#dc2626", height=20, width=25, command=make_delete_cb)
                btn_del.pack(side="left", padx=2)

    def show_add_form(self):
        self.form_frame.grid_forget()
        
        for w in self.form_frame.winfo_children():
            w.destroy()

        self.form_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        scroll_form = ctk.CTkScrollableFrame(self.form_frame, fg_color="transparent")
        scroll_form.pack(fill="both", expand=True, padx=5, pady=5)
        scroll_form.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(scroll_form, text="ADD SCHEDULED ROUTINE", font=("Helvetica", 13, "bold"), text_color="#3b82f6").grid(row=0, column=0, sticky="w", padx=15, pady=10)

        # Choose Medicine
        ctk.CTkLabel(scroll_form, text="Choose Medicine *", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=1, column=0, sticky="w", padx=15, pady=(5, 1))
        
        meds = self.db.get_medications(self.profile_id, filter_type='Active')
        if not meds:
            ctk.CTkLabel(scroll_form, text="No active medicines. Add one in Medications view first.", font=("Helvetica", 10.5), text_color="#ef4444", justify="left").grid(row=2, column=0, sticky="w", padx=15, pady=5)
            # Create a Cancel button
            btn_cancel = ctk.CTkButton(scroll_form, text="Cancel", font=("Helvetica", 11, "bold"), fg_color="#2e3244", hover_color="#3a3f55", height=32, command=self.hide_form)
            btn_cancel.grid(row=3, column=0, padx=15, pady=10)
            return

        med_dict = {f"{m['name']} ({m['dosage']} {m['dosage_unit']})": m['id'] for m in meds}
        med_options = list(med_dict.keys())
        
        med_combo = ctk.CTkComboBox(scroll_form, values=med_options, height=28)
        med_combo.grid(row=2, column=0, sticky="ew", padx=15)
        med_combo.set(med_options[0])

        # Scheduled Time hour + min + meridiem
        ctk.CTkLabel(scroll_form, text="Scheduled Time * (e.g. 08:00 AM)", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=3, column=0, sticky="w", padx=15, pady=(5, 1))
        time_frame = ctk.CTkFrame(scroll_form, fg_color="transparent")
        time_frame.grid(row=4, column=0, sticky="ew", padx=15)
        
        hr_cb = ctk.CTkComboBox(time_frame, values=[f"{h:02d}" for h in range(1, 13)], width=60, height=28)
        hr_cb.pack(side="left")
        hr_cb.set("08")
        
        ctk.CTkLabel(time_frame, text=" : ", font=("Helvetica", 12, "bold")).pack(side="left")
        
        min_cb = ctk.CTkComboBox(time_frame, values=[f"{m:02d}" for m in range(0, 60, 5)], width=60, height=28)
        min_cb.pack(side="left")
        min_cb.set("00")
        
        mer_cb = ctk.CTkComboBox(time_frame, values=["AM", "PM"], width=65, height=28)
        mer_cb.pack(side="left", padx=(10, 0))
        mer_cb.set("AM")

        # Warning label for conflict detection (hidden by default)
        warning_lbl = ctk.CTkLabel(scroll_form, text="⚠ This medicine already has a schedule at this time.", font=("Helvetica", 10, "bold"), text_color="#f97316", justify="left")
        
        def check_conflicts(*args):
            med_name_key = med_combo.get()
            med_id = med_dict[med_name_key]
            time_str = f"{hr_cb.get()}:{min_cb.get()} {mer_cb.get()}"
            
            if self.db.check_schedule_duplicate(self.profile_id, med_id, time_str):
                warning_lbl.grid(row=5, column=0, sticky="w", padx=15, pady=5)
            else:
                warning_lbl.grid_forget()

        # Bind events
        med_combo.configure(command=check_conflicts)
        hr_cb.configure(command=check_conflicts)
        min_cb.configure(command=check_conflicts)
        mer_cb.configure(command=check_conflicts)

        # Days Choice
        ctk.CTkLabel(scroll_form, text="Recurrence Days *", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=6, column=0, sticky="w", padx=15, pady=(5, 1))
        
        days_frame = ctk.CTkFrame(scroll_form, fg_color="transparent")
        days_frame.grid(row=7, column=0, sticky="ew", padx=15)
        
        days_opt = ctk.CTkSegmentedButton(days_frame, values=["Everyday", "Custom Days"], font=("Helvetica", 10))
        days_opt.pack(fill="x")
        days_opt.set("Everyday")

        # Custom days checklist (packed dynamically)
        chk_days_frame = ctk.CTkFrame(scroll_form, fg_color=BG_CARD_LIGHT, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        day_vars = {}
        for d in day_names:
            day_vars[d] = ctk.StringVar(value="0")
            chk = ctk.CTkCheckBox(chk_days_frame, text=d, font=("Helvetica", 10), variable=day_vars[d], onvalue="1", offvalue="0", width=50)
            chk.pack(side="left", padx=5, pady=5)

        def toggle_days_opts(choice):
            if choice == "Custom Days":
                chk_days_frame.grid(row=8, column=0, sticky="ew", padx=15, pady=5)
            else:
                chk_days_frame.grid_forget()

        days_opt.configure(command=toggle_days_opts)

        # Start Date & End Date (optional strings)
        ctk.CTkLabel(scroll_form, text="Start Date (Optional YYYY-MM-DD)", font=("Helvetica", 11), text_color=TEXT_MUTED).grid(row=9, column=0, sticky="w", padx=15, pady=(5, 1))
        start_entry = ctk.CTkEntry(scroll_form, height=28)
        start_entry.grid(row=10, column=0, sticky="ew", padx=15)
        start_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        ctk.CTkLabel(scroll_form, text="End Date (Optional YYYY-MM-DD)", font=("Helvetica", 11), text_color=TEXT_MUTED).grid(row=11, column=0, sticky="w", padx=15, pady=(5, 1))
        end_entry = ctk.CTkEntry(scroll_form, height=28)
        end_entry.grid(row=12, column=0, sticky="ew", padx=15)

        # Action Buttons
        btn_action_frame = ctk.CTkFrame(scroll_form, fg_color="transparent")
        btn_action_frame.grid(row=13, column=0, sticky="ew", padx=15, pady=(15, 15))

        def create_schedule():
            # Get data
            med_name_key = med_combo.get()
            med_id = med_dict[med_name_key]
            time_str = f"{hr_cb.get()}:{min_cb.get()} {mer_cb.get()}"
            
            recurrence = days_opt.get()
            if recurrence == "Everyday":
                days_val = "Everyday"
            else:
                sel_days = [d for d in day_names if day_vars[d].get() == "1"]
                if not sel_days:
                    messagebox.showerror("Error", "Please select at least one custom day.")
                    return
                days_val = ",".join(sel_days)

            start_d = start_entry.get().strip() or None
            end_d = end_entry.get().strip() or None

            # Calculate next order number for this routine
            existing = self.db.get_schedules(self.profile_id)
            order_num = 1
            for ex in existing:
                if ex['time'] == time_str:
                    order_num = max(order_num, ex['order_number'] + 1)

            # Save
            self.db.add_schedule(self.profile_id, med_id, time_str, days_val, start_d, end_d, order_num, 1)
            
            self.refresh_schedules()
            self.hide_form()

        btn_save = ctk.CTkButton(btn_action_frame, text="Save Routine", font=("Helvetica", 11, "bold"),
                                  fg_color="#3b82f6", hover_color="#2563eb", height=32, command=create_schedule)
        btn_save.pack(side="left", fill="x", expand=True, padx=(0, 5))

        btn_cancel = ctk.CTkButton(btn_action_frame, text="Cancel", font=("Helvetica", 11, "bold"),
                                    fg_color="#2e3244", hover_color="#3a3f55", height=32, command=self.hide_form)
        btn_cancel.pack(side="left", padx=(5, 0))

    def hide_form(self):
        self.form_frame.grid_forget()


class FamilyMgmtView(ctk.CTkFrame):
    def __init__(self, parent, db, on_profile_changed_callback):
        super().__init__(parent, fg_color="transparent")
        self.db = db
        self.on_profile_changed = on_profile_changed_callback
        self.editing_profile_id = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.init_layout()

    def init_layout(self):
        # 1. Header controls
        ctrl_frame = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        ctrl_frame.grid(row=0, column=0, padx=15, pady=(15, 6), sticky="ew")
        
        ctk.CTkLabel(ctrl_frame, text="⚙️ MANAGE FAMILY MEMBERS & PROFILES", font=("Helvetica", 14, "bold"), text_color="#8b5cf6").pack(side="left", padx=20, pady=12)

        self.btn_new = ctk.CTkButton(ctrl_frame, text="＋ Add Profile", font=("Helvetica", 11, "bold"),
                                     fg_color="#8b5cf6", hover_color="#7c3aed", height=28, command=self.show_add_form)
        self.btn_new.pack(side="right", padx=15)

        # 2. Split layout
        self.content_splitter = ctk.CTkFrame(self, fg_color="transparent")
        self.content_splitter.grid(row=2, column=0, padx=15, pady=6, sticky="nsew")
        self.content_splitter.grid_columnconfigure(0, weight=2)
        self.content_splitter.grid_columnconfigure(1, weight=1)
        self.content_splitter.grid_rowconfigure(0, weight=1)

        # Scrollable list
        self.list_frame = ctk.CTkScrollableFrame(self.content_splitter, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        self.list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.list_frame.grid_columnconfigure(0, weight=1)

        # Form frame
        self.form_frame = ctk.CTkFrame(self.content_splitter, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        self.form_frame.grid_columnconfigure(0, weight=1)

    def refresh_profiles(self):
        for w in self.list_frame.winfo_children():
            w.destroy()

        # Fetch active and archived
        members = self.db.get_family_members(include_archived=True)

        if not members:
            lbl_empty = ctk.CTkLabel(self.list_frame, text="No profiles defined.", font=("Helvetica", 12), text_color=TEXT_MUTED)
            lbl_empty.pack(pady=40)
            return

        for m in members:
            is_active = m['status'] == 'Active'
            accent = get_accent_color(m['accent_color'])

            card = ctk.CTkFrame(self.list_frame, fg_color=BG_CARD_LIGHT if is_active else "#15161d",
                                  border_width=1, border_color=BORDER_COLOR, corner_radius=8)
            card.pack(fill="x", padx=10, pady=5)
            card.grid_columnconfigure(0, weight=1)

            # Details
            info_frame = ctk.CTkFrame(card, fg_color="transparent")
            info_frame.grid(row=0, column=0, sticky="w", padx=15, pady=10)

            title_str = f"👤 {m['name']} ({m['accent_color']} Accent)"
            if not is_active:
                title_str += " [ARCHIVED/INACTIVE]"

            lbl_name = ctk.CTkLabel(info_frame, text=title_str.upper(), font=("Helvetica", 13, "bold"), text_color=accent['primary'] if is_active else TEXT_MUTED)
            lbl_name.grid(row=0, column=0, sticky="w")

            age_str = f"Age: {m['age'] or 'N/A'}  •  DOB: {m['dob'] or 'N/A'}"
            if m['notes']:
                age_str += f"  •  Notes: {m['notes']}"
            lbl_age = ctk.CTkLabel(info_frame, text=age_str, font=("Helvetica", 11), text_color=TEXT_MUTED)
            lbl_age.grid(row=1, column=0, sticky="w", pady=(2, 0))

            # Controls
            btn_frame = ctk.CTkFrame(card, fg_color="transparent")
            btn_frame.grid(row=0, column=1, sticky="e", padx=15)

            # Bind edit callback
            def edit_cb(member=m):
                self.show_edit_form(member)

            # Bind delete callback
            def delete_cb(member=m):
                # Request explicit confirmation
                confirm_msg = (
                    f"Delete {member['name']}'s profile?\n\n"
                    f"This will permanently remove their medication schedules, medication history, and water logs.\n\n"
                    f"This action CANNOT be undone."
                )
                if messagebox.askyesno("⚠ WARNING: Permanent Deletion", confirm_msg, icon='warning'):
                    self.db.delete_family_member(member['id'])
                    self.refresh_profiles()
                    self.hide_form()
                    self.on_profile_changed()

            btn_edit = ctk.CTkButton(btn_frame, text="Edit", font=("Helvetica", 10, "bold"),
                                     fg_color="#2e3244", hover_color=accent['primary'], height=24, width=50, command=edit_cb)
            btn_edit.pack(side="left", padx=3)

            btn_del = ctk.CTkButton(btn_frame, text="Delete Profile", font=("Helvetica", 10, "bold"),
                                    fg_color="#7f1d1d", hover_color="#dc2626", height=24, width=80, command=delete_cb)
            btn_del.pack(side="left", padx=3)

    def show_add_form(self):
        self.editing_profile_id = None
        self.render_form("CREATE FAMILY PROFILE")

    def show_edit_form(self, member):
        self.editing_profile_id = member['id']
        self.render_form("EDIT FAMILY PROFILE", member)

    def hide_form(self):
        self.form_frame.grid_forget()

    def render_form(self, title, member=None):
        self.form_frame.grid_forget()
        
        for w in self.form_frame.winfo_children():
            w.destroy()

        self.form_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        scroll_form = ctk.CTkScrollableFrame(self.form_frame, fg_color="transparent")
        scroll_form.pack(fill="both", expand=True, padx=5, pady=5)
        scroll_form.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(scroll_form, text=title, font=("Helvetica", 13, "bold"), text_color="#8b5cf6").grid(row=0, column=0, sticky="w", padx=15, pady=10)

        # Name
        ctk.CTkLabel(scroll_form, text="Full Name *", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=1, column=0, sticky="w", padx=15, pady=(5, 1))
        name_entry = ctk.CTkEntry(scroll_form, height=28)
        name_entry.grid(row=2, column=0, sticky="ew", padx=15)
        if member: name_entry.insert(0, member['name'])

        # Age
        ctk.CTkLabel(scroll_form, text="Age (Optional)", font=("Helvetica", 11), text_color=TEXT_MUTED).grid(row=3, column=0, sticky="w", padx=15, pady=(5, 1))
        age_entry = ctk.CTkEntry(scroll_form, height=28)
        age_entry.grid(row=4, column=0, sticky="ew", padx=15)
        if member and member['age'] is not None: age_entry.insert(0, str(member['age']))

        # DOB
        ctk.CTkLabel(scroll_form, text="Date of Birth (Optional YYYY-MM-DD)", font=("Helvetica", 11), text_color=TEXT_MUTED).grid(row=5, column=0, sticky="w", padx=15, pady=(5, 1))
        dob_entry = ctk.CTkEntry(scroll_form, height=28)
        dob_entry.grid(row=6, column=0, sticky="ew", padx=15)
        if member and member['dob']: dob_entry.insert(0, member['dob'])

        def auto_fill_age(event=None):
            dob_str = dob_entry.get().strip()
            if dob_str:
                try:
                    dob_date = datetime.strptime(dob_str, "%Y-%m-%d")
                    today = datetime.today()
                    calculated_age = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))
                    if calculated_age >= 0:
                        age_entry.delete(0, 'end')
                        age_entry.insert(0, str(calculated_age))
                except ValueError:
                    pass

        dob_entry.bind("<KeyRelease>", auto_fill_age)
        dob_entry.bind("<FocusOut>", auto_fill_age)

        # Accent Color dropdown
        ctk.CTkLabel(scroll_form, text="Visual Profile Accent Color *", font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=7, column=0, sticky="w", padx=15, pady=(5, 1))
        color_cb = ctk.CTkComboBox(scroll_form, values=list(ACCENT_COLORS.keys()), height=28)
        color_cb.grid(row=8, column=0, sticky="ew", padx=15)
        if member: color_cb.set(member['accent_color'])
        else: color_cb.set("Blue")

        # Notes
        ctk.CTkLabel(scroll_form, text="Medical/Care Notes", font=("Helvetica", 11), text_color=TEXT_MUTED).grid(row=9, column=0, sticky="w", padx=15, pady=(5, 1))
        notes_entry = ctk.CTkEntry(scroll_form, height=28)
        notes_entry.grid(row=10, column=0, sticky="ew", padx=15)
        if member and member['notes']: notes_entry.insert(0, member['notes'])

        # Status Active/Archived
        ctk.CTkLabel(scroll_form, text="Status", font=("Helvetica", 11), text_color=TEXT_MUTED).grid(row=11, column=0, sticky="w", padx=15, pady=(5, 1))
        status_cb = ctk.CTkComboBox(scroll_form, values=["Active", "Archived"], height=28)
        status_cb.grid(row=12, column=0, sticky="ew", padx=15)
        if member: status_cb.set(member['status'])
        else: status_cb.set("Active")

        # Actions
        btn_action_frame = ctk.CTkFrame(scroll_form, fg_color="transparent")
        btn_action_frame.grid(row=13, column=0, sticky="ew", padx=15, pady=(15, 15))

        def save_profile():
            name = name_entry.get().strip()
            if not name:
                messagebox.showerror("Error", "Name is required.")
                return

            age_val = age_entry.get().strip()
            age = None
            if age_val:
                try:
                    age = int(age_val)
                    if age < 0: raise ValueError()
                except:
                    messagebox.showerror("Error", "Age must be a positive integer.")
                    return

            dob = dob_entry.get().strip() or None
            notes = notes_entry.get().strip() or None
            accent_color = color_cb.get()
            status = status_cb.get()

            if self.editing_profile_id is None:
                # Add
                new_id = self.db.add_family_member(name, age, dob, None, accent_color, notes)
                self.on_profile_changed(new_id) # Auto switch to new profile
            else:
                # Edit
                self.db.update_family_member(self.editing_profile_id, name, age, dob, None, accent_color, notes, status)
                self.on_profile_changed(self.editing_profile_id)

            self.refresh_profiles()
            self.hide_form()

        btn_save = ctk.CTkButton(btn_action_frame, text="Save Changes" if member else "Create Profile", font=("Helvetica", 11, "bold"),
                                  fg_color="#8b5cf6", hover_color="#7c3aed", height=32, command=save_profile)
        btn_save.pack(side="left", fill="x", expand=True, padx=(0, 5))

        btn_cancel = ctk.CTkButton(btn_action_frame, text="Cancel", font=("Helvetica", 11, "bold"),
                                    fg_color="#2e3244", hover_color="#3a3f55", height=32, command=self.hide_form)
        btn_cancel.pack(side="left", padx=(5, 0))


class SettingsAboutView(ctk.CTkScrollableFrame):
    def __init__(self, parent, db, backup_manager, on_backup_restored_callback):
        super().__init__(parent, fg_color="transparent")
        self.db = db
        self.backup = backup_manager
        self.on_backup_restored = on_backup_restored_callback
        
        # Load developer info file path
        # If running from PyInstaller package, look in directory of executable
        self.dev_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "developer_info.json")
        if not os.path.exists(self.dev_file_path):
            # Fallback for pyinstaller bundle
            self.dev_file_path = "developer_info.json"
            
        self.grid_columnconfigure(0, weight=1)
        self.refresh_view()

    def load_dev_info(self):
        try:
            with open(self.dev_file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print("Error loading developer details:", e)
            return {
                "name": "Sagar",
                "role": "Lead Developer",
                "email": "developer@medicare.com",
                "website": "www.medicarecompanion.com",
                "bio": "Building healthcare companion applications.",
                "app_version": "1.0.0",
                "description": "MediCare Medication & Water Management Application"
            }

    def save_dev_info(self, data):
        try:
            with open(self.dev_file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            messagebox.showerror("Error Saving Details", f"Failed to save: {str(e)}")
            return False

    def refresh_view(self):
        for w in self.winfo_children():
            widget_type = type(w).__name__
            # Skip open forms
            if "Frame" in widget_type and w.winfo_name() == "edit_dev_frame":
                continue
            w.destroy()

        # 1. Title Banner
        title_card = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        title_card.grid(row=0, column=0, padx=15, pady=(15, 10), sticky="ew")
        ctk.CTkLabel(title_card, text="⚙️ SETTINGS & DEVELOPER INFO", font=("Helvetica", 14, "bold"), text_color="#f97316").pack(side="left", padx=20, pady=12)

        # 2. Database Backup & Restore Card
        db_card = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        db_card.grid(row=1, column=0, padx=15, pady=8, sticky="ew")
        db_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(db_card, text="📦 PROFILE BACKUP & RESTORE", font=("Helvetica", 12, "bold"), text_color=TEXT_MAIN).grid(row=0, column=0, sticky="w", padx=20, pady=(15, 2))
        ctk.CTkLabel(db_card, text="Save or load the database containing all family member profiles, medication routines, and history logs to/from a single JSON file.", font=("Helvetica", 10.5), text_color=TEXT_MUTED, wraplength=550, justify="left").grid(row=1, column=0, sticky="w", padx=20, pady=(0, 10))

        btn_frame = ctk.CTkFrame(db_card, fg_color="transparent")
        btn_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(5, 15))

        def run_backup():
            fp = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON Files", "*.json")])
            if fp:
                success, msg = self.backup.export_backup(fp)
                if success:
                    messagebox.showinfo("Backup Success", msg)
                else:
                    messagebox.showerror("Backup Error", msg)

        def run_restore():
            if messagebox.askyesno("⚠ WARNING: Overwrite Database", "Restoring a backup will completely OVERWRITE your current settings, family profiles, medication routines, and histories.\n\nAre you sure you want to continue?", icon='warning'):
                fp = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
                if fp:
                    success, msg = self.backup.import_backup(fp)
                    if success:
                        messagebox.showinfo("Restore Success", msg)
                        self.on_backup_restored()
                    else:
                        messagebox.showerror("Restore Error", msg)

        btn_back = ctk.CTkButton(btn_frame, text="Backup Profiles & Records", font=("Helvetica", 11, "bold"),
                                  fg_color="#f97316", hover_color="#ea580c", height=32, command=run_backup)
        btn_back.pack(side="left", padx=(0, 10))

        btn_rest = ctk.CTkButton(btn_frame, text="Restore from JSON Backup", font=("Helvetica", 11, "bold"),
                                  fg_color="#2e3244", hover_color="#3a3f55", height=32, command=run_restore)
        btn_rest.pack(side="left")

        # 3. Developer Info Card
        dev_card = ctk.CTkFrame(self, fg_color=BG_CARD, border_width=1, border_color=BORDER_COLOR, corner_radius=12)
        dev_card.grid(row=2, column=0, padx=15, pady=8, sticky="ew")
        dev_card.grid_columnconfigure(0, weight=1)

        dev_data = self.load_dev_info()

        ctk.CTkLabel(dev_card, text="ℹ️ ABOUT THE DEVELOPER", font=("Helvetica", 12, "bold"), text_color=TEXT_MAIN).grid(row=0, column=0, sticky="w", padx=20, pady=(15, 2))
        
        info_str = (
            f"Developer Name: {dev_data.get('name', 'N/A')}\n"
            f"Role: {dev_data.get('role', 'N/A')}\n"
            f"Contact: {dev_data.get('email', 'N/A')}\n"
            f"Website: {dev_data.get('website', 'N/A')}\n"
            f"App Version: v{dev_data.get('app_version', 'N/A')}\n\n"
            f"Bio: {dev_data.get('bio', 'N/A')}\n\n"
            f"Description: {dev_data.get('description', 'N/A')}"
        )
        lbl_info = ctk.CTkLabel(dev_card, text=info_str, font=("Helvetica", 11), text_color=TEXT_MUTED, justify="left", wraplength=550)
        lbl_info.grid(row=1, column=0, sticky="w", padx=20, pady=10)

        def edit_dev():
            self.show_edit_dev_form(dev_card, dev_data)

        btn_edit_dev = ctk.CTkButton(dev_card, text="Edit Developer Info", font=("Helvetica", 11, "bold"),
                                      fg_color="#2e3244", hover_color="#3b82f6", height=28, command=edit_dev)
        btn_edit_dev.grid(row=2, column=0, sticky="w", padx=20, pady=(0, 15))

    def show_edit_dev_form(self, container_card, dev_data):
        # Create popup window or overlay in settings view
        form_win = ctk.CTkToplevel(self)
        form_win.title("Edit Developer Information")
        form_win.geometry("450x550")
        form_win.resizable(False, False)
        form_win.attributes("-topmost", True)
        
        # Grid Configuration
        form_win.grid_columnconfigure(0, weight=1)

        # Inner container
        inner_frame = ctk.CTkFrame(form_win, fg_color=BG_CARD, corner_radius=0)
        inner_frame.pack(fill="both", expand=True)
        inner_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(inner_frame, text="EDIT DEVELOPER METADATA", font=("Helvetica", 13, "bold"), text_color="#f97316").grid(row=0, column=0, sticky="w", padx=20, pady=15)

        # Fields
        fields = [
            ("name", "Developer Name *"),
            ("role", "Developer Role"),
            ("email", "Email Address"),
            ("website", "Website"),
            ("app_version", "App Version Number"),
            ("bio", "Short Biography"),
            ("description", "Software Description")
        ]

        entries = {}
        row_c = 1
        for key, label in fields:
            ctk.CTkLabel(inner_frame, text=label, font=("Helvetica", 11, "bold"), text_color=TEXT_MAIN).grid(row=row_c, column=0, sticky="w", padx=20, pady=(5, 1))
            entry = ctk.CTkEntry(inner_frame, height=28)
            entry.grid(row=row_c+1, column=0, sticky="ew", padx=20)
            entry.insert(0, dev_data.get(key, ""))
            entries[key] = entry
            row_c += 2

        # Save Button
        btn_frame = ctk.CTkFrame(inner_frame, fg_color="transparent")
        btn_frame.grid(row=row_c, column=0, sticky="ew", padx=20, pady=20)

        def save_changes():
            name = entries['name'].get().strip()
            if not name:
                messagebox.showerror("Error", "Developer Name is required.")
                return

            new_data = {
                "name": name,
                "role": entries['role'].get().strip(),
                "email": entries['email'].get().strip(),
                "website": entries['website'].get().strip(),
                "app_version": entries['app_version'].get().strip(),
                "bio": entries['bio'].get().strip(),
                "description": entries['description'].get().strip()
            }

            if self.save_dev_info(new_data):
                form_win.destroy()
                self.refresh_view()

        btn_save = ctk.CTkButton(btn_frame, text="Save Settings", font=("Helvetica", 11, "bold"),
                                  fg_color="#10b981", hover_color="#059669", height=32, command=save_changes)
        btn_save.pack(side="left", fill="x", expand=True, padx=(0, 5))

        btn_cancel = ctk.CTkButton(btn_frame, text="Cancel", font=("Helvetica", 11, "bold"),
                                    fg_color="#2e3244", hover_color="#3a3f55", height=32, command=form_win.destroy)
        btn_cancel.pack(side="left", padx=(5, 0))
