with open("c:/Users/Pavan Sri Sai/Downloads/CAPSTONEF/app.py", "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        if "file_complaint" in line:
            print(f"{i+1}: {line.strip()}")
