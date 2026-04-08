import codecs

filepath = 'app.py'
with codecs.open(filepath, 'r', 'utf-8') as f:
    text = f.read()

# 1. Update the env key lookups
text = text.replace("os.environ.get('MAIL_USERNAME', 'mock@domain.com')", "os.environ.get('SENDER_EMAIL', 'mock@domain.com')")
text = text.replace("os.environ.get('MAIL_PASSWORD', 'mockpassword')", "os.environ.get('SENDER_PASSWORD', 'mockpassword')")

# 2. Inject dotenv at the top
if "load_dotenv" not in text:
    text = text.replace("import os", "import os\\nfrom dotenv import load_dotenv\\nload_dotenv()")

with codecs.open(filepath, 'w', 'utf-8') as f:
    f.write(text)

print("Environment mapping updated for real SMTP!")
