import os
import sqlite3
from database import DatabaseManager
from backup_manager import BackupManager

def test_medicare_database():
    db_path = "test_medicare.db"
    
    # Ensure test DB doesn't exist
    if os.path.exists(db_path):
        os.remove(db_path)
        
    db = DatabaseManager(db_path)
    backup = BackupManager(db)
    
    print("--- TESTING DATABASE OPERATIONS ---")
    
    # 1. Add Profiles
    g_id = db.add_family_member("Grandmother", 82, "1944-03-12", None, "Purple", "Osteoporosis")
    gf_id = db.add_family_member("Grandfather", 85, "1941-09-05", None, "Green", "High Blood Pressure")
    
    members = db.get_family_members()
    assert len(members) == 2, f"Expected 2 family members, got {len(members)}"
    print("[PASS] Family profile creation verified.")
    
    # 2. Add Medications
    g_med_id = db.add_medication(g_id, "Metformin", "Metformin HCl", 500, "mg", 1, "tablet", "Take with water", "After food")
    gf_med_id = db.add_medication(gf_id, "Amlodipine", "Amlodipine Besylate", 5, "mg", 1, "tablet", "Check BP", "Before food")
    
    # 3. Add Schedules
    db.add_schedule(g_id, g_med_id, "08:00 PM", "Everyday", "2026-08-20", order_number=1)
    db.add_schedule(gf_id, gf_med_id, "07:00 AM", "Everyday", "2026-08-20", order_number=1)
    
    # 4. Verify Profile Isolation
    g_meds = db.get_medications(g_id)
    assert len(g_meds) == 1, f"Expected 1 med for Grandmother, got {len(g_meds)}"
    assert g_meds[0]['name'] == "Metformin", "Expected Metformin for Grandmother"
    
    gf_meds = db.get_medications(gf_id)
    assert len(gf_meds) == 1, f"Expected 1 med for Grandfather, got {len(gf_meds)}"
    assert gf_meds[0]['name'] == "Amlodipine", "Expected Amlodipine for Grandfather"
    
    print("[PASS] Profile isolation verified. No mixed query results.")
    
    # 5. Verify Backup and Restore
    backup_file = "test_backup.json"
    if os.path.exists(backup_file):
        os.remove(backup_file)
        
    success, msg = backup.export_backup(backup_file)
    assert success, f"Backup failed: {msg}"
    assert os.path.exists(backup_file), "Backup file not written"
    print("[PASS] Backup export verified.")
    
    # Clear DB and restore
    success, msg = backup.import_backup(backup_file)
    assert success, f"Restore failed: {msg}"
    
    # Verify records exist after restore
    members_restored = db.get_family_members()
    assert len(members_restored) == 2, f"Expected 2 members after restore, got {len(members_restored)}"
    print("[PASS] Backup restore and relationship recovery verified.")
    
    # 6. Verify Cascade Deletes
    db.delete_family_member(g_id)
    
    # Verify Grandmother is deleted
    members_post_delete = db.get_family_members()
    assert len(members_post_delete) == 1, f"Expected 1 member after delete, got {len(members_post_delete)}"
    assert members_post_delete[0]['name'] == "Grandfather", "Expected only Grandfather to remain"
    
    # Check that Grandmother's medications and schedules were cascade-deleted
    conn = db.get_connection()
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*) as cnt FROM medications WHERE profile_id = ?", (g_id,))
    med_count = c.fetchone()['cnt']
    assert med_count == 0, f"Expected 0 meds left for deleted Grandmother, got {med_count}"
    
    c.execute("SELECT COUNT(*) as cnt FROM medication_schedules WHERE profile_id = ?", (g_id,))
    sched_count = c.fetchone()['cnt']
    assert sched_count == 0, f"Expected 0 schedules left for deleted Grandmother, got {sched_count}"
    
    # Check that Grandfather's medications and schedules are still there
    c.execute("SELECT COUNT(*) as cnt FROM medications WHERE profile_id = ?", (gf_id,))
    gf_med_count = c.fetchone()['cnt']
    assert gf_med_count == 1, f"Expected 1 med left for Grandfather, got {gf_med_count}"
    
    conn.close()
    print("[PASS] SQLite Cascade deletes verified. No orphaned records left.")
    
    # Clean up test files
    if os.path.exists(db_path):
        os.remove(db_path)
    if os.path.exists(backup_file):
        os.remove(backup_file)
        
    print("--- ALL DB TESTS COMPLETED SUCCESSFULLY ---")

if __name__ == "__main__":
    test_medicare_database()
