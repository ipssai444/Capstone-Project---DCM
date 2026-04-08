import codecs

filepath = 'app.py'
with codecs.open(filepath, 'r', 'utf-8') as f:
    lines = f.read().splitlines()

# Reconstruct everything
new_lines = []
skip = False
for line in lines:
    if line.strip() == "else:":
        new_lines.append("            else:")
        new_lines.append("                 pass # print('--- SLA CHECK COMPLETE: No open cases... ---')")
        skip = True
    elif skip and line.strip().startswith("except Exception"):
        skip = False
        new_lines.append("        except Exception as e:")
    elif not skip:
        new_lines.append(line)

with codecs.open(filepath, 'w', 'utf-8') as f:
    f.write('\n'.join(new_lines))

print("Fixed lines perfectly.")
