import urllib.request
import json
import re

# Fetch the raw json data containing states and their respective districts
url = 'https://raw.githubusercontent.com/sab99r/Indian-States-And-Districts/master/states-and-districts.json'
try:
    with urllib.request.urlopen(url) as response:
        data = json.loads(response.read().decode('utf-8'))
except Exception as e:
    print(f"Failed to fetch JSON: {e}")
    exit(1)

# Format the fetched JSON into an optimized JS Variable format
india_graph = {}
for state_obj in data['states']:
    state_name = state_obj['state']
    districts = state_obj['districts']
    india_graph[state_name] = districts

js_graph = f"const indiaGraph = {json.dumps(india_graph, indent=4)};\n"

file_path = "c:/Users/Pavan Sri Sai/Downloads/CAPSTONEF/templates/file_complaint.html"

# Read target html file
with open(file_path, "r", encoding="utf-8") as f:
    html_content = f.read()

# Replace the existing hardcoded graph with the fetched one
pattern = re.compile(r"const indiaGraph = \{[\s\S]*?\};\n")

# Replace and write back
new_content = pattern.sub(js_graph, html_content)
with open(file_path, "w", encoding="utf-8") as f:
    f.write(new_content)
    
print(f"Successfully injected massive jurisdiction graph! Processed {len(india_graph)} States and UTs.")
