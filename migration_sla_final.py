import codecs

filepath = 'app.py'
with codecs.open(filepath, 'r', 'utf-8') as f:
    content = f.read()

content = content.replace('print(f"--- SLA CHECK STARTING: {datetime.now()} ---")', '# print(f"--- SLA CHECK STARTING: {datetime.now()} ---")')
content = content.replace('print(f"--- SLA CHECK COMPLETE: Updated {len(updates)} complaints. ---")', '# print(f"--- SLA CHECK COMPLETE: Updated {len(updates)} complaints. ---")')
content = content.replace('print("--- SLA CHECK COMPLETE: No open cases to update. ---")', 'pass # print("--- SLA CHECK COMPLETE: No open cases to update. ---")')

with codecs.open(filepath, 'w', 'utf-8') as f:
    f.write(content)

print("SLA prints silenced correctly.")
