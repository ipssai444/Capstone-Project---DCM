import codecs

def update_chart_colors():
    filepath = 'templates/citizen_analytics.html'
    try:
        with codecs.open(filepath, 'r', 'utf-8') as f:
            content = f.read()

        old_color_logic = """
        const rawColors = labels.map(label => {
            let l = label.toLowerCase();
            if (l.includes('resolve') || l.includes('close')) return {base: '#10b981', hover: '#059669'};
            if (l.includes('pending')) return {base: '#f59e0b', hover: '#d97706'};
            if (l.includes('overdue')) return {base: '#ef4444', hover: '#b91c1c'};
            if (l.includes('progress')) return {base: '#3b82f6', hover: '#2563eb'};
            return {base: '#8b5cf6', hover: '#7c3aed'};
        });
"""

        new_color_logic = """
        // Premium Distinct Colors Palette
        const palette = [
            {base: '#3b82f6', hover: '#2563eb'}, // Blue
            {base: '#f59e0b', hover: '#d97706'}, // Amber
            {base: '#10b981', hover: '#059669'}, // Emerald
            {base: '#8b5cf6', hover: '#7c3aed'}, // Violet
            {base: '#ec4899', hover: '#db2777'}, // Pink
            {base: '#06b6d4', hover: '#0891b2'}, // Cyan
            {base: '#ef4444', hover: '#b91c1c'}, // Red
            {base: '#f97316', hover: '#ea580c'}  // Orange
        ];

        const rawColors = labels.map((label, index) => {
            let l = label.toLowerCase();
            // Specific overrides for critical statuses
            if (l.includes('resolve') || l.includes('close') || l.includes('success')) return {base: '#10b981', hover: '#059669'};
            if (l.includes('overdue') || l.includes('reject')) return {base: '#ef4444', hover: '#b91c1c'};
            if (l.includes('pending') || l.includes('awaiting')) return {base: '#f59e0b', hover: '#d97706'};
            
            // For anything else (like 'Assigned'), dynamically pull a vibrant distinct color
            return palette[index % palette.length];
        });
"""
        
        # It's possible whitespace is slightly different due to python formatting
        # So instead of exact string replace, I will locate the function and replace it.
        # renderStatusChart
        
        if "labels.map(label => {" in content:
            # We can use a simpler replacement
            # Just find indexOf
            start_str = "        const rawColors = labels.map("
            end_str = "        });"
            start_idx = content.find(start_str)
            if start_idx != -1:
                end_idx = content.find(end_str, start_idx) + len(end_str)
                content = content[:start_idx] + new_color_logic.strip() + content[end_idx:]
                with codecs.open(filepath, 'w', 'utf-8') as f:
                    f.write(content)
                print("Colors successfully updated!")
            else:
                print("Could not find start_str")

    except Exception as e:
        print(f"Error: {e}")

update_chart_colors()
