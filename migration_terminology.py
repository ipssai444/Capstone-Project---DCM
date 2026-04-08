import codecs

filepath = 'app.py'
with codecs.open(filepath, 'r', 'utf-8') as f:
    text = f.read()

replacements = {
    "An authentic Verification Code has been dispatched to your email inbox.": "A verification code has been sent to your email address.",
    "[System Notice] Using Mock Mode because SMTP credentials are not configured. Your OTP is:": "[Test Mode] SMTP email not configured. Your OTP code is:",
    "Your verification code has officially expired. Please generate a new one.": "Your verification code has expired. Please request a new one.",
    "Verification successful! You may now securely construct your new password.": "Verification successful! You can now create your new password.",
    "The Verification Code provided does not match. Please verify your typing.": "The verification code is incorrect. Please try again.",
    "You strictly must verify your identity via OTP before completing this operation.": "You must verify your OTP before resetting your password.",
    "Core user identity could not be established.": "User account could not be verified.",
    "Cryptographic reset successful! Please log in using your newly constructed credentials.": "Password reset successful! Please log in using your new password."
}

for old, new in replacements.items():
    text = text.replace(old, new)

with codecs.open(filepath, 'w', 'utf-8') as f:
    f.write(text)

print("Terminology replaced successfully.")
