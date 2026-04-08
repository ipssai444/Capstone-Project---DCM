import os
import re

template_dir = r"c:/Users/Pavan Sri Sai/Downloads/CAPSTONEF/templates"

for filename in os.listdir(template_dir):
    if not filename.endswith('.html'):
        continue
    
    filepath = os.path.join(template_dir, filename)
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Skip files that already use template inheritance
    if '{% extends' in content:
        continue 

    print(f"Refactoring {filename}...")

    # Extract title
    title_match = re.search(r'<title>(.*?)</title>', content, re.IGNORECASE)
    title = title_match.group(1) if title_match else filename.replace('.html', '').replace('_', ' ').title()

    # Extract styles
    style_match = re.search(r'(<style>.*?</style>)', content, re.IGNORECASE | re.DOTALL)
    style_content = style_match.group(1) if style_match else ''

    # Extract body content
    body_match = re.search(r'<body[^>]*>(.*?)</body>', content, re.IGNORECASE | re.DOTALL)
    body_content = body_match.group(1) if body_match else ''

    if not body_content:
        # Fallback if no body tag found
        print(f"WARNING: No body tag found in {filename}. Skipping.")
        continue

    # Remove duplicated flash message blocks from the child body to prevent double rendering
    body_content = re.sub(r'{%\s*with\s+messages\s*=\s*get_flashed_messages.*?{%\s*endwith\s*%}', '', body_content, flags=re.IGNORECASE | re.DOTALL)

    # Reconstruct using base.html
    new_content = f"""{{% extends 'base.html' %}}

{{% block title %}}{title}{{% endblock %}}

{{% block styles %}}
{style_content}
{{% endblock %}}

{{% block content %}}
{body_content}
{{% endblock %}}
"""
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)

print("Refactoring complete.")
