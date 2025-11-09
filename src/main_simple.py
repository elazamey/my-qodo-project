print("Qodo AI System - Stable Version")
print("=" * 40)
print("1. Code Review")
print("2. Manager Communicator")
print("0. Exit")
choice = input("Choose: ")

if choice == "1":
    with open("src/code_review_simple.py", "r") as f:
        exec(f.read())
elif choice == "2":
    with open("src/manager_communicator.py", "r") as f:
        exec(f.read())
else:
    print("Goodbye!")
