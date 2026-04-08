import codecs

def fix_bubbling(filepath):
    try:
        with codecs.open(filepath, 'r', 'utf-8') as f:
            content = f.read()
        
        target = '''    // Close panel when clicking outside
    document.addEventListener('click', (event) => {
        const widget = document.querySelector('.notification-widget');
        if (widget && !widget.contains(event.target) && notificationPanel.style.display === 'block') {
            notificationPanel.style.display = 'none';
        }
    });'''

        replacement = '''    // Close panel when clicking outside
    document.addEventListener('click', (event) => {
        const widget = document.querySelector('.notification-widget');
        // Do not close if clicking an element designed to toggle the panel
        if (event.target.closest && event.target.closest('[onclick*="toggleNotification"]')) {
            return;
        }
        if (widget && !widget.contains(event.target) && notificationPanel.style.display === 'block') {
            notificationPanel.style.display = 'none';
        }
    });'''

        if target in content:
            new_content = content.replace(target, replacement)
            with codecs.open(filepath, 'w', 'utf-8') as f:
                f.write(new_content)
            print(f"Fixed {filepath}")
        else:
            # Maybe the element uses a different variable name in advocate_dashboard
            target2 = '''    // Close notification panel when clicking outside
    document.addEventListener('click', (event) => {
        const widget = document.querySelector('.notification-widget');
        const panel = document.getElementById('notificationPanelAdv');
        if (widget && !widget.contains(event.target) && panel.style.display === 'block') {
            panel.style.display = 'none';
        }
    });'''
            replacement2 = '''    // Close notification panel when clicking outside
    document.addEventListener('click', (event) => {
        const widget = document.querySelector('.notification-widget');
        const panel = document.getElementById('notificationPanelAdv');
        if (event.target.closest && event.target.closest('[onclick*="toggleNotification"]')) return;
        if (widget && !widget.contains(event.target) && panel.style.display === 'block') {
            panel.style.display = 'none';
        }
    });'''
            if target2 in content:
                new_content = content.replace(target2, replacement2)
                with codecs.open(filepath, 'w', 'utf-8') as f:
                    f.write(new_content)
                print(f"Fixed {filepath} (advocate target)")
            else:
                print(f"Target not found in {filepath}")
    except Exception as e:
        print(f"Failed {filepath}: {e}")

fix_bubbling('templates/citizen_dashboard.html')
fix_bubbling('templates/advocate_dashboard.html')
