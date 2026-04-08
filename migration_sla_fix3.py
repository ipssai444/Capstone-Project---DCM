import codecs
import re

filepath = 'app.py'
with codecs.open(filepath, 'r', 'utf-8') as f:
    content = f.read()

# Replace using regex to be resilient to spaces/newlines
pattern = r'(else:\s*# print\("--- SLA CHECK COMPLETE: No open cases to update\. ---"\)\s*)(except Exception as e:)'
replacement = r'\1    pass\n\n        \2'

new_content = re.sub(pattern, replacement, content)

if new_content != content:
    with codecs.open(filepath, 'w', 'utf-8') as f:
        f.write(new_content)
    print("Regex replacement successful!")
else:
    print("Regex replacement failed.")
