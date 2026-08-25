import sqlite3
import os
import threading
from datetime import datetime

class DatabaseManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if not cls._instance:
                cls._instance = super(DatabaseManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self, db_path="medicare.db"):
        if self._initialized:
            if hasattr(self, 'db_path') and self.db_path != db_path:
                self.db_path = db_path
                self.init_db()
            return
        self.db_path = db_path
        self.conn_lock = threading.Lock()
        self.init_db()
        self._initialized = True

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_db(self):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # 1. Family Members Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS family_members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    age INTEGER,
                    dob TEXT,
                    avatar_path TEXT,
                    accent_color TEXT DEFAULT 'Blue', -- Blue, Green, Purple, Red, Orange
                    notes TEXT,
                    status TEXT DEFAULT 'Active', -- Active, Archived
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 2. Medications Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS medications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    generic_name TEXT,
                    dosage REAL NOT NULL,
                    dosage_unit TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    quantity_unit TEXT NOT NULL,
                    instructions TEXT,
                    food_relation TEXT, -- Before food, After food, With food, On an empty stomach, etc.
                    active INTEGER DEFAULT 1, -- 1 = Active, 0 = Inactive
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(profile_id) REFERENCES family_members(id) ON DELETE CASCADE
                )
            """)

            # 3. Medication Schedules Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS medication_schedules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    medication_id INTEGER NOT NULL,
                    time TEXT NOT NULL, -- e.g. "08:00 AM"
                    days TEXT NOT NULL DEFAULT 'Everyday', -- Everyday, or Mon,Tue,etc.
                    start_date TEXT, -- YYYY-MM-DD
                    end_date TEXT,   -- YYYY-MM-DD
                    order_number INTEGER DEFAULT 1,
                    enabled INTEGER DEFAULT 1,
                    FOREIGN KEY(profile_id) REFERENCES family_members(id) ON DELETE CASCADE,
                    FOREIGN KEY(medication_id) REFERENCES medications(id) ON DELETE CASCADE
                )
            """)

            # 4. Medication Logs Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS medication_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    medication_id INTEGER NOT NULL,
                    scheduled_time TEXT NOT NULL, -- "HH:MM AM/PM" or timestamp
                    actual_time TEXT, -- YYYY-MM-DD HH:MM:SS
                    status TEXT NOT NULL, -- Taken, Missed, Skipped
                    notes TEXT,
                    FOREIGN KEY(profile_id) REFERENCES family_members(id) ON DELETE CASCADE,
                    FOREIGN KEY(medication_id) REFERENCES medications(id) ON DELETE CASCADE
                )
            """)

            # 5. Water Settings Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS water_settings (
                    profile_id INTEGER PRIMARY KEY,
                    amount_ml INTEGER DEFAULT 250,
                    interval_minutes INTEGER DEFAULT 120,
                    start_time TEXT DEFAULT '08:00 AM',
                    end_time TEXT DEFAULT '10:00 PM',
                    daily_target_ml INTEGER DEFAULT 2000,
                    enabled INTEGER DEFAULT 1,
                    FOREIGN KEY(profile_id) REFERENCES family_members(id) ON DELETE CASCADE
                )
            """)

            # 6. Water Logs Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS water_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    scheduled_time TEXT NOT NULL,
                    actual_time TEXT NOT NULL, -- YYYY-MM-DD HH:MM:SS
                    amount_ml INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Drank',
                    FOREIGN KEY(profile_id) REFERENCES family_members(id) ON DELETE CASCADE
                )
            """)

            # Indexes for faster profile filtering
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_meds_profile ON medications(profile_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sched_profile ON medication_schedules(profile_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_logs_profile ON medication_logs(profile_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_water_logs_profile ON water_logs(profile_id);")

            conn.commit()
            conn.close()

    # --- Family Members DB Methods ---
    def add_family_member(self, name, age=None, dob=None, avatar_path=None, accent_color='Blue', notes=None):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO family_members (name, age, dob, avatar_path, accent_color, notes, status)
                VALUES (?, ?, ?, ?, ?, ?, 'Active')
            """, (name, age, dob, avatar_path, accent_color, notes))
            new_id = cursor.lastrowid
            
            # Auto-create default water settings
            cursor.execute("""
                INSERT OR IGNORE INTO water_settings (profile_id, amount_ml, interval_minutes, start_time, end_time, daily_target_ml, enabled)
                VALUES (?, 250, 120, '08:00 AM', '10:00 PM', 2000, 1)
            """, (new_id,))
            
            conn.commit()
            conn.close()
            return new_id

    def update_family_member(self, member_id, name, age=None, dob=None, avatar_path=None, accent_color='Blue', notes=None, status='Active'):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE family_members
                SET name = ?, age = ?, dob = ?, avatar_path = ?, accent_color = ?, notes = ?, status = ?
                WHERE id = ?
            """, (name, age, dob, avatar_path, accent_color, notes, status, member_id))
            conn.commit()
            conn.close()

    def delete_family_member(self, member_id):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM family_members WHERE id = ?", (member_id,))
            conn.commit()
            conn.close()

    def get_family_members(self, include_archived=False):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            if include_archived:
                cursor.execute("SELECT * FROM family_members ORDER BY name ASC")
            else:
                cursor.execute("SELECT * FROM family_members WHERE status = 'Active' ORDER BY name ASC")
            rows = [dict(r) for r in cursor.fetchall()]
            conn.close()
            return rows

    def get_family_member(self, member_id):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM family_members WHERE id = ?", (member_id,))
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None

    # --- Medications DB Methods ---
    def add_medication(self, profile_id, name, generic_name=None, dosage=1.0, dosage_unit='mg', quantity=1.0, quantity_unit='tablet', instructions=None, food_relation='After food', active=1):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                INSERT INTO medications (profile_id, name, generic_name, dosage, dosage_unit, quantity, quantity_unit, instructions, food_relation, active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (profile_id, name, generic_name, dosage, dosage_unit, quantity, quantity_unit, instructions, food_relation, active, now, now))
            med_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return med_id

    def update_medication(self, med_id, name, generic_name=None, dosage=1.0, dosage_unit='mg', quantity=1.0, quantity_unit='tablet', instructions=None, food_relation='After food', active=1):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE medications
                SET name = ?, generic_name = ?, dosage = ?, dosage_unit = ?, quantity = ?, quantity_unit = ?, instructions = ?, food_relation = ?, active = ?, updated_at = ?
                WHERE id = ?
            """, (name, generic_name, dosage, dosage_unit, quantity, quantity_unit, instructions, food_relation, active, now, med_id))
            conn.commit()
            conn.close()

    def delete_medication(self, med_id):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM medications WHERE id = ?", (med_id,))
            conn.commit()
            conn.close()

    def get_medications(self, profile_id, search_query=None, filter_type='All'):
        # Filter type: 'All', 'Active', 'Inactive', 'Morning', 'Afternoon', 'Evening', 'Night'
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = "SELECT * FROM medications WHERE profile_id = ?"
            params = [profile_id]
            
            if filter_type == 'Active':
                query += " AND active = 1"
            elif filter_type == 'Inactive':
                query += " AND active = 0"
                
            if search_query:
                query += " AND (name LIKE ? OR generic_name LIKE ?)"
                params.extend([f"%{search_query}%", f"%{search_query}%"])
                
            query += " ORDER BY name ASC"
            cursor.execute(query, params)
            meds = [dict(r) for r in cursor.fetchall()]
            
            # Post-filtering for routines based on schedules
            if filter_type in ['Morning', 'Afternoon', 'Evening', 'Night']:
                filtered_meds = []
                for m in meds:
                    cursor.execute("SELECT time FROM medication_schedules WHERE medication_id = ? AND enabled = 1", (m['id'],))
                    times = [r['time'] for r in cursor.fetchall()]
                    matches_routine = False
                    for t in times:
                        # Determine routine by hour
                        try:
                            # Parse "08:00 AM"
                            dt = datetime.strptime(t, "%I:%M %p")
                            hour = dt.hour
                            if filter_type == 'Morning' and (5 <= hour < 12):
                                matches_routine = True
                            elif filter_type == 'Afternoon' and (12 <= hour < 17):
                                matches_routine = True
                            elif filter_type == 'Evening' and (17 <= hour < 21):
                                matches_routine = True
                            elif filter_type == 'Night' and (hour >= 21 or hour < 5):
                                matches_routine = True
                        except:
                            pass
                    if matches_routine:
                        filtered_meds.append(m)
                meds = filtered_meds
                
            conn.close()
            return meds

    # --- Schedules DB Methods ---
    def add_schedule(self, profile_id, medication_id, time, days='Everyday', start_date=None, end_date=None, order_number=1, enabled=1):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO medication_schedules (profile_id, medication_id, time, days, start_date, end_date, order_number, enabled)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (profile_id, medication_id, time, days, start_date, end_date, order_number, enabled))
            sched_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return sched_id

    def update_schedule(self, sched_id, time, days='Everyday', start_date=None, end_date=None, order_number=1, enabled=1):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE medication_schedules
                SET time = ?, days = ?, start_date = ?, end_date = ?, order_number = ?, enabled = ?
                WHERE id = ?
            """, (time, days, start_date, end_date, order_number, enabled, sched_id))
            conn.commit()
            conn.close()

    def delete_schedule(self, sched_id):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM medication_schedules WHERE id = ?", (sched_id,))
            conn.commit()
            conn.close()

    def check_schedule_duplicate(self, profile_id, medication_id, time):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 1 FROM medication_schedules 
                WHERE profile_id = ? AND medication_id = ? AND time = ? AND enabled = 1
            """, (profile_id, medication_id, time))
            row = cursor.fetchone()
            conn.close()
            return row is not None

    def get_schedules(self, profile_id, enabled_only=False):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            query = """
                SELECT s.*, m.name as medication_name, m.dosage, m.dosage_unit, m.quantity, m.quantity_unit, m.instructions, m.food_relation
                FROM medication_schedules s
                JOIN medications m ON s.medication_id = m.id
                WHERE s.profile_id = ?
            """
            if enabled_only:
                query += " AND s.enabled = 1 AND m.active = 1"
            query += " ORDER BY s.time ASC, s.order_number ASC"
            cursor.execute(query, (profile_id,))
            rows = [dict(r) for r in cursor.fetchall()]
            conn.close()
            return rows

    def update_schedule_order(self, sched_id, order_number):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE medication_schedules SET order_number = ? WHERE id = ?", (order_number, sched_id))
            conn.commit()
            conn.close()

    # --- Medication Logs DB Methods ---
    def log_medication(self, profile_id, medication_id, scheduled_time, status, notes=None):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            actual_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Check if there is already an entry for this medication + scheduled time TODAY to prevent duplicates
            today_start = datetime.now().strftime("%Y-%m-%d 00:00:00")
            cursor.execute("""
                SELECT id FROM medication_logs 
                WHERE profile_id = ? AND medication_id = ? AND scheduled_time = ? AND actual_time >= ?
            """, (profile_id, medication_id, scheduled_time, today_start))
            row = cursor.fetchone()
            
            if row:
                cursor.execute("""
                    UPDATE medication_logs
                    SET actual_time = ?, status = ?, notes = ?
                    WHERE id = ?
                """, (actual_time, status, notes, row['id']))
            else:
                cursor.execute("""
                    INSERT INTO medication_logs (profile_id, medication_id, scheduled_time, actual_time, status, notes)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (profile_id, medication_id, scheduled_time, actual_time, status, notes))
            conn.commit()
            conn.close()

    def get_medication_logs_today(self, profile_id):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            today_start = datetime.now().strftime("%Y-%m-%d 00:00:00")
            cursor.execute("""
                SELECT * FROM medication_logs
                WHERE profile_id = ? AND actual_time >= ?
            """, (profile_id, today_start))
            rows = [dict(r) for r in cursor.fetchall()]
            conn.close()
            return rows

    def get_medication_logs_history(self, profile_id, limit=200):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT l.*, m.name as medication_name, m.dosage, m.dosage_unit
                FROM medication_logs l
                JOIN medications m ON l.medication_id = m.id
                WHERE l.profile_id = ?
                ORDER BY l.actual_time DESC
                LIMIT ?
            """, (profile_id, limit))
            rows = [dict(r) for r in cursor.fetchall()]
            conn.close()
            return rows

    # --- Water Settings & Logs Methods ---
    def get_water_settings(self, profile_id):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM water_settings WHERE profile_id = ?", (profile_id,))
            row = cursor.fetchone()
            
            if not row:
                # Insert default settings
                cursor.execute("""
                    INSERT INTO water_settings (profile_id, amount_ml, interval_minutes, start_time, end_time, daily_target_ml, enabled)
                    VALUES (?, 250, 120, '08:00 AM', '10:00 PM', 2000, 1)
                """, (profile_id,))
                conn.commit()
                cursor.execute("SELECT * FROM water_settings WHERE profile_id = ?", (profile_id,))
                row = cursor.fetchone()
                
            conn.close()
            return dict(row)

    def save_water_settings(self, profile_id, amount_ml, interval_minutes, start_time, end_time, daily_target_ml, enabled):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO water_settings (profile_id, amount_ml, interval_minutes, start_time, end_time, daily_target_ml, enabled)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (profile_id, amount_ml, interval_minutes, start_time, end_time, daily_target_ml, enabled))
            conn.commit()
            conn.close()

    def log_water(self, profile_id, amount_ml, scheduled_time=None):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            actual_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if not scheduled_time:
                scheduled_time = datetime.now().strftime("%I:%M %p")
            cursor.execute("""
                INSERT INTO water_logs (profile_id, scheduled_time, actual_time, amount_ml, status)
                VALUES (?, ?, ?, ?, 'Drank')
            """, (profile_id, scheduled_time, actual_time, amount_ml))
            conn.commit()
            conn.close()

    def get_water_intake_today(self, profile_id):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            today_start = datetime.now().strftime("%Y-%m-%d 00:00:00")
            cursor.execute("""
                SELECT SUM(amount_ml) as total FROM water_logs
                WHERE profile_id = ? AND actual_time >= ? AND status = 'Drank'
            """, (profile_id, today_start))
            row = cursor.fetchone()
            total = row['total'] if row and row['total'] else 0
            conn.close()
            return total

    def get_water_logs_history(self, profile_id, limit=100):
        with self.conn_lock:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM water_logs
                WHERE profile_id = ?
                ORDER BY actual_time DESC
                LIMIT ?
            """, (profile_id, limit))
            rows = [dict(r) for r in cursor.fetchall()]
            conn.close()
            return rows

    # --- Family Overview Helpers ---
    def get_family_overview_data(self):
        # Fetch active members and calculate today's progress & next medication
        members = self.get_family_members()
        overview = []
        now_time = datetime.now().strftime("%I:%M %p")
        now_dt = datetime.now()
        
        for m in members:
            # 1. Calculate today's medication logs
            schedules = self.get_schedules(m['id'], enabled_only=True)
            logs = self.get_medication_logs_today(m['id'])
            
            # Today's total scheduled items
            total_scheduled = len(schedules)
            
            # Map of medication_id -> set of scheduled times taken today
            taken_schedules = set()
            for l in logs:
                if l['status'] == 'Taken':
                    taken_schedules.add(f"{l['medication_id']}@{l['scheduled_time']}")
            
            completed_count = 0
            next_schedule = None
            min_diff = None
            
            for s in schedules:
                sched_key = f"{s['medication_id']}@{s['time']}"
                if sched_key in taken_schedules:
                    completed_count += 1
                
                # Check for "next schedule"
                try:
                    sched_dt = datetime.strptime(s['time'], "%I:%M %p")
                    # Replace year, month, day with today's
                    sched_dt = sched_dt.replace(year=now_dt.year, month=now_dt.month, day=now_dt.day)
                    
                    diff = (sched_dt - now_dt).total_seconds()
                    # If scheduled time is in the future today
                    if diff > 0:
                        if min_diff is None or diff < min_diff:
                            min_diff = diff
                            next_schedule = s
                except Exception as e:
                    print("Error parsing schedule time in overview:", e)
                    
            overview.append({
                'member': m,
                'total_today': total_scheduled,
                'completed_today': completed_count,
                'next_schedule': next_schedule
            })
            
        return overview
