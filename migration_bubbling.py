import codecs

def fix_clicks(filepath):
    try:
        with codecs.open(filepath, 'r', 'utf-8') as f:
            content = f.read()

        new_content = content.replace("onclick=\"toggleNotificationPanel()\"", "onclick=\"toggleNotificationPanel(event)\"")
        new_content = new_content.replace(
            "window.toggleNotificationPanel = function() {", 
            "window.toggleNotificationPanel = function(event) {\n        if (event && event.stopPropagation) { event.stopPropagation(); }"
        )
        new_content = new_content.replace(
            "function toggleNotificationPanel() {", 
            "function toggleNotificationPanel(event) {\n        if (event && event.stopPropagation) { event.stopPropagation(); }"
        )

        with codecs.open(filepath, 'w', 'utf-8') as f:
            f.write(new_content)
        print(f"Fixed {filepath}")
    except Exception as e:
        print(f"Failed {filepath}: {e}")

fix_clicks('templates/citizen_dashboard.html')
fix_clicks('templates/advocate_dashboard.html')
