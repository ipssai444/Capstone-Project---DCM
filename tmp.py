import re
lines = open('templates/citizen_dashboard.html', encoding='utf-8').read().splitlines()
for i, l in enumerate(lines):
    if 'document.querySelector(".feedback-submit").addEventListener' in l:
        print('\n'.join(lines[i:i+30]))
        break
