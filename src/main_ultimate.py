# Qodo AI System - Ultimate Stable Version
import os

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def show_menu():
    print("Qodo AI System - Ultimate Edition")
    print("========================================")
    print("1.  Code Review Agent")
    print("2.  Test Generator Agent")
    print("3.  AI Documenter Agent")
    print("4.  Deployment Assistant")
    print("5.  Self Healing Agent")
    print("6.  Project Manager")
    print("7.  Team Coordinator")
    print("8.  Manager Communicator")
    print("9.  Code Architect")
    print("10. AI Trainer")
    print("11. Security Auditor")
    print("0.  Exit")
    print("========================================")

def run_agent(choice):
    agents = {
        "1": "code_review.py",
        "2": "test_generator.py",
        "3": "ai_documenter.py",
        "4": "deployment.py",
        "5": "self_healing.py",
        "6": "project_manager.py",
        "7": "team_coordinator.py",
        "8": "manager_communicator.py",
        "9": "code_architect.py",
        "10": "ai_trainer.py",
        "11": "security_auditor.py"
    }
    
    if choice in agents:
        file_path = os.path.join("src", agents[choice])
        if os.path.exists(file_path):
            with open(file_path, 'r') as f:
                exec(f.read())
        else:
            print(f"Agent {choice} - Configuration ready, implementation in progress")
    else:
        print("Invalid choice")

def main():
    while True:
        clear_screen()
        show_menu()
        choice = input("Select agent (0-11): ").strip()
        
        if choice == "0":
            print("Thank you for using Qodo AI System!")
            break
        elif choice in [str(i) for i in range(1, 12)]:
            print()
            run_agent(choice)
            print()
            input("Press Enter to continue...")
        else:
            print("Invalid choice. Please try again.")
            input("Press Enter to continue...")

if __name__ == "__main__":
    main()
