# Manager Communicator - Advanced Version
import json
import datetime
from pathlib import Path

class ManagerCommunicator:
    def __init__(self):
        self.projects = [
            {"name": "Qodo AI Development", "progress": 75, "team": 8, "deadline": "2024-12-01"},
            {"name": "Mobile App Integration", "progress": 45, "team": 5, "deadline": "2024-11-15"},
            {"name": "Security Enhancement", "progress": 90, "team": 3, "deadline": "2024-10-30"}
        ]
        
    def generate_management_report(self):
        print("=== MANAGEMENT REPORT ===")
        print(f"Date: {datetime.datetime.now().strftime('%Y-%m-%d')}")
        print()
        
        total_progress = sum(p["progress"] for p in self.projects) / len(self.projects)
        print(f"Overall Progress: {total_progress:.1f}%")
        print(f"Active Projects: {len(self.projects)}")
        print(f"Total Team Size: {sum(p['team'] for p in self.projects)}")
        print()
        
        print("PROJECT DETAILS:")
        for project in self.projects:
            status = "?? On Track" if project["progress"] > 70 else "?? Needs Attention" if project["progress"] > 40 else "?? Behind Schedule"
            print(f"? {project['name']}: {project['progress']}% - {status}")
        
        print()
        print("RECOMMENDATIONS:")
        print("1. Schedule project review meeting")
        print("2. Allocate additional resources to Mobile App")
        print("3. Prepare demo for Qodo AI")
        print()
        print("=== REPORT READY FOR MANAGEMENT ===")
    
    def prepare_meeting_agenda(self):
        print("=== MANAGEMENT MEETING AGENDA ===")
        print("Suggested Topics:")
        print("1. Project status review")
        print("2. Resource allocation discussion")
        print("3. Upcoming deadlines planning")
        print("4. Risk assessment update")
        print("5. Team performance review")
        print()
        print("Recommended Attendees:")
        print("? Project Manager")
        print("? Tech Lead") 
        print("? Development Team Leads")
        print("? QA Manager")
        print()
        print("=== AGENDA PREPARED ===")
    
    def send_urgent_update(self):
        print("=== URGENT MANAGEMENT UPDATE ===")
        print("Priority: High")
        print("Subject: Project Risk Alert")
        print()
        print("Issues Identified:")
        print("? Mobile App project behind schedule (45%)")
        print("? Need additional 2 developers")
        print("? Deadline at risk")
        print()
        print("Action Required:")
        print("? Immediate resource reallocation")
        print("? Schedule emergency meeting")
        print("? Review project timeline")
        print()
        print("=== ALERT SENT TO MANAGEMENT ===")

def main():
    communicator = ManagerCommunicator()
    
    print("?? MANAGER COMMUNICATION SYSTEM")
    print("=" * 50)
    print("1. Generate Management Report")
    print("2. Prepare Meeting Agenda")
    print("3. Send Urgent Update")
    print("4. Full Communication Package")
    print("=" * 50)
    
    choice = input("Select option (1-4): ").strip()
    
    print()
    
    if choice == "1":
        communicator.generate_management_report()
    elif choice == "2":
        communicator.prepare_meeting_agenda()
    elif choice == "3":
        communicator.send_urgent_update()
    elif choice == "4":
        communicator.generate_management_report()
        print("\\n" + "="*50 + "\\n")
        communicator.prepare_meeting_agenda()
        print("\\n" + "="*50 + "\\n")
        communicator.send_urgent_update()
    else:
        print("Using default management report...")
        communicator.generate_management_report()
    
    print("\\n" + "="*50)
    print("? Manager communication tools ready for use!")

if __name__ == "__main__":
    main()
