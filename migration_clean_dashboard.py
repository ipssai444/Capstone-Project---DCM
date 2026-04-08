import codecs

def clean_dashboard():
    filepath = 'templates/citizen_dashboard.html'
    try:
        with codecs.open(filepath, 'r', 'utf-8') as f:
            content = f.read()

        # Update the My Analytics href
        content = content.replace(
            '<li><a href="#" onclick="openAnalyticsModal(event)"><i class="fas fa-chart-bar"></i> My Analytics</a></li>',
            '<li><a href="/citizen/analytics"><i class="fas fa-chart-bar"></i> My Analytics</a></li>'
        )

        # There are two versions: the one from 'migration_analytics_ui.py' and 'premium_analytics.py'
        start_markers = ['<!-- Analytics Modal -->', '<!-- Premium Analytics Modal -->']
        for marker in start_markers:
            start_idx = content.find(marker)
            if start_idx != -1:
                # Find the very last script end before body
                script_end = content.find('</script>\n</body>', start_idx)
                if script_end != -1:
                    # Snip all of it out
                    content = content[:start_idx] + '</body>'
                
                # Check for alternative spacing
                alt_end = content.find('</script>\n\n</body>', start_idx)
                if alt_end != -1:
                    content = content[:start_idx] + '</body>'

        with codecs.open(filepath, 'w', 'utf-8') as f:
            f.write(content)
        
        print("Dashboard cleaned successfully!")
    except Exception as e:
        print(f"Error: {e}")

clean_dashboard()
