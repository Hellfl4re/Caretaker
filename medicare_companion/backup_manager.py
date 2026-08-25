import json
import sqlite3
from database import DatabaseManager

class BackupManager:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def export_backup(self, filepath):
        try:
            conn = self.db.get_connection()
            cursor = conn.cursor()
            
            backup_data = {}
            
            # Fetch all tables
            tables = [
                'family_members', 
                'medications', 
                'medication_schedules', 
                'medication_logs', 
                'water_settings', 
                'water_logs'
            ]
            
            for t in tables:
                cursor.execute(f"SELECT * FROM {t}")
                backup_data[t] = [dict(row) for row in cursor.fetchall()]
                
            conn.close()
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(backup_data, f, indent=2, ensure_ascii=False)
                
            return True, "Backup exported successfully."
        except Exception as e:
            return False, f"Failed to export backup: {str(e)}"

    def import_backup(self, filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                backup_data = json.load(f)
                
            # Verify basic structure
            required_tables = [
                'family_members', 
                'medications', 
                'medication_schedules', 
                'medication_logs', 
                'water_settings', 
                'water_logs'
            ]
            for t in required_tables:
                if t not in backup_data:
                    return False, f"Invalid backup file: Missing table '{t}'."
            
            # Write to database
            with self.db.conn_lock:
                conn = self.db.get_connection()
                cursor = conn.cursor()
                
                # Disable foreign key checks momentarily to clear tables
                cursor.execute("PRAGMA foreign_keys = OFF;")
                
                cursor.execute("DELETE FROM water_logs;")
                cursor.execute("DELETE FROM water_settings;")
                cursor.execute("DELETE FROM medication_logs;")
                cursor.execute("DELETE FROM medication_schedules;")
                cursor.execute("DELETE FROM medications;")
                cursor.execute("DELETE FROM family_members;")
                
                # Insert family members
                for m in backup_data['family_members']:
                    cursor.execute("""
                        INSERT INTO family_members (id, name, age, dob, avatar_path, accent_color, notes, status, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (m['id'], m['name'], m['age'], m['dob'], m['avatar_path'], m['accent_color'], m['notes'], m['status'], m['created_at']))
                    
                # Insert medications
                for med in backup_data['medications']:
                    cursor.execute("""
                        INSERT INTO medications (id, profile_id, name, generic_name, dosage, dosage_unit, quantity, quantity_unit, instructions, food_relation, active, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (med['id'], med['profile_id'], med['name'], med['generic_name'], med['dosage'], med['dosage_unit'], med['quantity'], med['quantity_unit'], med['instructions'], med['food_relation'], med['active'], med['created_at'], med['updated_at']))
                    
                # Insert schedules
                for s in backup_data['medication_schedules']:
                    cursor.execute("""
                        INSERT INTO medication_schedules (id, profile_id, medication_id, time, days, start_date, end_date, order_number, enabled)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (s['id'], s['profile_id'], s['medication_id'], s['time'], s['days'], s['start_date'], s['end_date'], s['order_number'], s['enabled']))
                    
                # Insert medication logs
                for l in backup_data['medication_logs']:
                    cursor.execute("""
                        INSERT INTO medication_logs (id, profile_id, medication_id, scheduled_time, actual_time, status, notes)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (l['id'], l['profile_id'], l['medication_id'], l['scheduled_time'], l['actual_time'], l['status'], l['notes']))
                    
                # Insert water settings
                for ws in backup_data['water_settings']:
                    cursor.execute("""
                        INSERT INTO water_settings (profile_id, amount_ml, interval_minutes, start_time, end_time, daily_target_ml, enabled)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (ws['profile_id'], ws['amount_ml'], ws['interval_minutes'], ws['start_time'], ws['end_time'], ws['daily_target_ml'], ws['enabled']))
                    
                # Insert water logs
                for wl in backup_data['water_logs']:
                    cursor.execute("""
                        INSERT INTO water_logs (id, profile_id, scheduled_time, actual_time, amount_ml, status)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (wl['id'], wl['profile_id'], wl['scheduled_time'], wl['actual_time'], wl['amount_ml'], wl['status']))
                
                cursor.execute("PRAGMA foreign_keys = ON;")
                conn.commit()
                conn.close()
                
            return True, "Backup restored successfully."
        except Exception as e:
            return False, f"Failed to restore backup: {str(e)}"
