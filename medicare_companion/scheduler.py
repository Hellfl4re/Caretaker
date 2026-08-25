import time
import threading
from datetime import datetime, timedelta
from database import DatabaseManager

class BackgroundScheduler:
    def __init__(self, db_manager: DatabaseManager, app):
        self.db = db_manager
        self.app = app
        self.running = False
        self.thread = None
        # Track sent notifications to avoid duplicates: (type, profile_id, identifier, date_str, time_str)
        self.sent_notifications = set()
        # Track last water check times for each profile
        self.last_water_reminder = {} # profile_id -> datetime

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self.run_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False

    def run_loop(self):
        # Allow the app to load fully
        time.sleep(3)
        while self.running:
            try:
                self.check_medications()
                self.check_water()
            except Exception as e:
                print("Error in scheduler loop:", e)
            # Check every 15 seconds
            for _ in range(15):
                if not self.running:
                    break
                time.sleep(1)

    def parse_time_str(self, time_str):
        # Parse "08:00 AM" into datetime time object
        try:
            return datetime.strptime(time_str, "%I:%M %p").time()
        except Exception as e:
            print("Error parsing time string:", time_str, e)
            return None

    def check_medications(self):
        now = datetime.now()
        today_str = now.strftime("%Y-%m-%d")
        now_time_str = now.strftime("%I:%M %p") # e.g. "08:00 AM"
        
        # We also check exact matching hour and minute
        now_hm_str = now.strftime("%I:%M %p")
        
        # Get all active family members
        members = self.db.get_family_members()
        
        for m in members:
            profile_id = m['id']
            # Get schedules for this member
            schedules = self.db.get_schedules(profile_id, enabled_only=True)
            # Get logs for today to see what's already taken/missed/skipped
            logs = self.db.get_medication_logs_today(profile_id)
            logged_med_times = set(f"{l['medication_id']}@{l['scheduled_time']}" for l in logs)
            
            for s in schedules:
                med_id = s['medication_id']
                sched_time = s['time']
                sched_key = f"{med_id}@{sched_time}"
                
                # Check if this schedule matches current minute
                if sched_time == now_hm_str:
                    # Check if already logged today
                    if sched_key not in logged_med_times:
                        # Check if already notified in this exact minute session
                        notify_key = ('med', profile_id, sched_key, today_str, now_hm_str)
                        if notify_key not in self.sent_notifications:
                            self.sent_notifications.add(notify_key)
                            self.trigger_medication_notification(m, s)

    def check_water(self):
        now = datetime.now()
        today_str = now.strftime("%Y-%m-%d")
        
        members = self.db.get_family_members()
        
        for m in members:
            profile_id = m['id']
            water_settings = self.db.get_water_settings(profile_id)
            
            if not water_settings or not water_settings['enabled']:
                continue
                
            start_time = self.parse_time_str(water_settings['start_time'])
            end_time = self.parse_time_str(water_settings['end_time'])
            
            if not start_time or not end_time:
                continue
                
            current_time = now.time()
            
            # Check if current time is within water reminder window
            in_window = False
            if start_time <= end_time:
                in_window = start_time <= current_time <= end_time
            else:
                # Spans midnight
                in_window = current_time >= start_time or current_time <= end_time
                
            if in_window:
                # Check when water was last logged today
                water_logs = self.db.get_water_logs_history(profile_id, limit=1)
                last_log_time = None
                
                if water_logs:
                    # Parse log actual_time e.g. "2026-08-20 18:00:00"
                    log = water_logs[0]
                    try:
                        last_log_time = datetime.strptime(log['actual_time'], "%Y-%m-%d %H:%M:%S")
                    except:
                        pass
                
                interval = timedelta(minutes=water_settings['interval_minutes'])
                
                # Determine if it's time to remind
                should_remind = False
                if not last_log_time:
                    # No water logged yet today. Check if start time has passed
                    today_start_dt = datetime.combine(now.date(), start_time)
                    if now >= today_start_dt + interval:
                        should_remind = True
                else:
                    # Water was logged. Check if interval has elapsed since last log
                    if now - last_log_time >= interval:
                        should_remind = True
                        
                # Check if we already reminded recently (within interval) to prevent multiple popups
                if should_remind:
                    last_remind = self.last_water_reminder.get(profile_id)
                    if not last_remind or (now - last_remind >= interval - timedelta(minutes=1)):
                        self.last_water_reminder[profile_id] = now
                        self.trigger_water_notification(m, water_settings)

    def trigger_medication_notification(self, member, schedule):
        # Format strings for notification
        title = f"💊 MEDICATION REMINDER – {member['name']}"
        desc = (
            f"Medicine: {schedule['medication_name']}\n"
            f"Dosage: {schedule['dosage']} {schedule['dosage_unit']} – {schedule['quantity']} {schedule['quantity_unit']}\n"
            f"Instructions: {schedule['food_relation']} – {schedule['instructions'] or 'Take as scheduled'}"
        )
        
        # 1. Native Tray Notification (runs asynchronously via pystray)
        if self.app.tray and self.app.tray.icon:
            self.app.tray.icon.notify(desc, title)
            
        # 2. Show alert window in GUI (via app main thread)
        self.app.after(0, lambda: self.app.show_medication_alert(
            member,
            schedule
        ))

    def trigger_water_notification(self, member, settings):
        title = f"💧 WATER REMINDER – {member['name']}"
        desc = f"Time to drink water.\nTarget intake amount: {settings['amount_ml']} ml"
        
        # 1. Native Tray Notification
        if self.app.tray and self.app.tray.icon:
            self.app.tray.icon.notify(desc, title)
            
        # 2. Show alert window in GUI
        self.app.after(0, lambda: self.app.show_water_alert(
            member,
            settings['amount_ml']
        ))
