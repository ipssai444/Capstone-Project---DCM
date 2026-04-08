import codecs

filepath = 'templates/citizen_dashboard.html'
with codecs.open(filepath, 'r', 'utf-8') as f:
    content = f.read()

target = "event.target.classList.contains('feedback-close'))"
replacement = "event.target.classList.contains('feedback-close') || event.target.classList.contains('btn-cancel'))"

content = content.replace(target, replacement)

with codecs.open(filepath, 'w', 'utf-8') as f:
    f.write(content)

print(f"Target found and replaced: {target in content}")
print("Cancel script fixed.")
