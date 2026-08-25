import os
import json
from database import DatabaseManager
from app_window import MediCareApp

def init_developer_info():
    dev_path = "developer_info.json"
    if not os.path.exists(dev_path):
        default_dev = {
            "name": "Sagar (Lead Developer)",
            "role": "Healthcare Solutions Architect",
            "email": "sagar@medicarecompanion.com",
            "bio": "Dedicated to building elegant, high-contrast, data-driven utility software for senior care and health management.",
            "app_version": "2.1.0",
            "description": "MediCare Companion is a generic medication-management and hydration tracker tailored for home-care environments."
        }
        try:
            with open(dev_path, "w", encoding="utf-8") as f:
                json.dump(default_dev, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print("Warning: Could not create developer_info.json:", e)

def seed_demo_data(db: DatabaseManager):
    members = db.get_family_members()
    if len(members) == 0:
        print("Empty database detected. Seeding sample family members and medication schedules...")
        
        # 1. Grandmother Profile
        g_id = db.add_family_member(
            name="Grandmother",
            age=82,
            dob="1944-03-12",
            accent_color="Purple",
            notes="Requires assistance with tablets. Has diabetes and osteoporosis."
        )
        
        # Meds for Grandmother
        metformin_id = db.add_medication(
            profile_id=g_id,
            name="Metformin",
            generic_name="Metformin Hydrochloride",
            dosage=500,
            dosage_unit="mg",
            quantity=1,
            quantity_unit="tablet",
            instructions="Take with a full glass of water",
            food_relation="After dinner"
        )
        
        vit_d_id = db.add_medication(
            profile_id=g_id,
            name="Vitamin D3",
            generic_name="Cholecalciferol",
            dosage=2000,
            dosage_unit="IU",
            quantity=1,
            quantity_unit="capsule",
            instructions="Supports bone health",
            food_relation="With food"
        )
        
        # Schedules for Grandmother
        # 08:00 AM - Vitamin D
        db.add_schedule(
            profile_id=g_id,
            medication_id=vit_d_id,
            time="08:00 AM",
            days="Everyday",
            start_date="2026-08-20",
            order_number=1
        )
        
        # 08:00 PM - Metformin
        db.add_schedule(
            profile_id=g_id,
            medication_id=metformin_id,
            time="08:00 PM",
            days="Everyday",
            start_date="2026-08-20",
            order_number=2
        )
        
        # Water settings update for Grandmother
        db.save_water_settings(
            profile_id=g_id,
            amount_ml=200,
            interval_minutes=120,
            start_time="08:00 AM",
            end_time="10:00 PM",
            daily_target_ml=1800,
            enabled=1
        )

        # 2. Grandfather Profile
        gf_id = db.add_family_member(
            name="Grandfather",
            age=85,
            dob="1941-09-05",
            accent_color="Green",
            notes="Slight memory issues. High blood pressure."
        )
        
        # Meds for Grandfather
        amlodipine_id = db.add_medication(
            profile_id=gf_id,
            name="Amlodipine",
            generic_name="Amlodipine Besylate",
            dosage=5,
            dosage_unit="mg",
            quantity=1,
            quantity_unit="tablet",
            instructions="Monitor blood pressure weekly",
            food_relation="Before breakfast"
        )
        
        multivit_id = db.add_medication(
            profile_id=gf_id,
            name="Multivitamin",
            generic_name="Geriatric Formulation",
            dosage=1,
            dosage_unit="tablet",
            quantity=1,
            quantity_unit="tablet",
            instructions="General health supplement",
            food_relation="With food"
        )
        
        # Schedules for Grandfather
        # 07:00 AM - Amlodipine
        db.add_schedule(
            profile_id=gf_id,
            medication_id=amlodipine_id,
            time="07:00 AM",
            days="Everyday",
            start_date="2026-08-20",
            order_number=1
        )
        
        # 12:00 PM - Multivitamin
        db.add_schedule(
            profile_id=gf_id,
            medication_id=multivit_id,
            time="12:00 PM",
            days="Everyday",
            start_date="2026-08-20",
            order_number=2
        )
        
        # Water settings for Grandfather
        db.save_water_settings(
            profile_id=gf_id,
            amount_ml=250,
            interval_minutes=90,
            start_time="07:00 AM",
            end_time="09:00 PM",
            daily_target_ml=2200,
            enabled=1
        )
        print("Demo data seeded successfully.")

if __name__ == "__main__":
    init_developer_info()
    db_mgr = DatabaseManager("medicare.db")
    seed_demo_data(db_mgr)
    
    # Start Application
    print("Launching MediCare Companion App...")
    app = MediCareApp("medicare.db")
    app.mainloop()
