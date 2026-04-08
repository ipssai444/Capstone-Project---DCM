import codecs

filepath = 'app.py'
with codecs.open(filepath, 'r', 'utf-8') as f:
    content = f.read()

target = '''            else:
                 # print("--- SLA CHECK COMPLETE: No open cases to update. ---")

        except Exception as e:'''
            
replacement = '''            else:
                 pass # print("--- SLA CHECK COMPLETE: No open cases to update. ---")

        except Exception as e:'''

content = content.replace(target, replacement)

with codecs.open(filepath, 'w', 'utf-8') as f:
    f.write(content)

print(f"Is target in content? {target in content}")
print("Syntax error fixed.")
