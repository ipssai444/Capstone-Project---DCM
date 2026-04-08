import codecs

filepath = 'app.py'
with codecs.open(filepath, 'r', 'utf-8') as f:
    content = f.read()

target = '''            else:
                 # print("--- SLA CHECK COMPLETE: No open cases to update. ---")
            
            cur.close()'''
            
replacement = '''            else:
                 pass # print("--- SLA CHECK COMPLETE: No open cases to update. ---")
            
            cur.close()'''

content = content.replace(target, replacement)

with codecs.open(filepath, 'w', 'utf-8') as f:
    f.write(content)

print("Syntax error fixed.")
