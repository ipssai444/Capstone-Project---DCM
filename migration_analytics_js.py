import codecs

def inject_analytics_js():
    filepath = 'templates/citizen_dashboard.html'
    try:
        with codecs.open(filepath, 'r', 'utf-8') as f:
            content = f.read()

        js_logic = """
<script>
    // --- ANALYTICS MODAL LOGIC ---
    let statusChartInstance = null;
    let categoryChartInstance = null;

    function openAnalyticsModal(event) {
        if (event) event.preventDefault();
        const modal = document.getElementById('analyticsModal');
        modal.style.display = 'flex';
        
        // Fetch fresh data
        fetchCitizenAnalytics();
    }

    function closeAnalyticsModal() {
        document.getElementById('analyticsModal').style.display = 'none';
        if (statusChartInstance) statusChartInstance.destroy(); // Clear old chart memory
        if (categoryChartInstance) categoryChartInstance.destroy();
    }

    async function fetchCitizenAnalytics() {
        try {
            const response = await fetch('/api/citizen/analytics');
            const data = await response.json();
            
            if (data.success) {
                // Update Numeric Metrics
                document.getElementById('metricTotalCases').innerText = data.total_complaints;
                document.getElementById('metricResolvedCases').innerText = data.status_distribution['Resolved'] || 0;
                // Calculate total pending/in-progress
                let pendingTotal = 0;
                ['Pending', 'In Progress', 'In Review', 'Overdue'].forEach(s => {
                    if (data.status_distribution[s]) pendingTotal += data.status_distribution[s];
                });
                document.getElementById('metricPendingCases').innerText = pendingTotal;

                // Render Charts
                renderStatusChart(data.status_distribution);
                renderCategoryChart(data.category_distribution);
            } else {
                console.error("Failed to fetch analytics:", data.error);
            }
        } catch (error) {
            console.error("Error fetching analytics:", error);
        }
    }

    function renderStatusChart(statusData) {
        const ctx = document.getElementById('statusChart').getContext('2d');
        if (statusChartInstance) statusChartInstance.destroy();

        const labels = Object.keys(statusData);
        const values = Object.values(statusData);

        // Map colors based on conventional status
        const bgColors = labels.map(label => {
            if (label === 'Resolved' || label === 'Closed') return 'rgba(16, 185, 129, 0.8)'; // Green
            if (label === 'Pending') return 'rgba(245, 158, 11, 0.8)'; // Yellow
            if (label === 'Overdue' || label === 'red') return 'rgba(239, 68, 68, 0.8)'; // Red
            if (label === 'In Progress') return 'rgba(59, 130, 246, 0.8)'; // Blue
            return 'rgba(156, 163, 175, 0.8)'; // Gray fallback
        });

        statusChartInstance = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: labels,
                datasets: [{
                    data: values,
                    backgroundColor: bgColors,
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'bottom' }
                },
                cutout: '65%'
            }
        });
    }

    function renderCategoryChart(catData) {
        const ctx = document.getElementById('categoryChart').getContext('2d');
        if (categoryChartInstance) categoryChartInstance.destroy();

        const labels = Object.keys(catData);
        const values = Object.values(catData);

        categoryChartInstance = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Complaints',
                    data: values,
                    backgroundColor: 'rgba(99, 102, 241, 0.7)', // Indigo
                    borderColor: 'rgba(99, 102, 241, 1)',
                    borderWidth: 1,
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: { beginAtZero: true, ticks: { precision: 0 } }
                }
            }
        });
    }
</script>
"""
        if 'openAnalyticsModal(event)' in content and 'function openAnalyticsModal' not in content:
            content = content.replace('</body>', js_logic + '\n</body>')
            with codecs.open(filepath, 'w', 'utf-8') as f:
                f.write(content)
            print("JS successfully injected!")
        elif 'function openAnalyticsModal' in content:
             print("JS already present")

    except Exception as e:
        print(f"Error: {e}")

inject_analytics_js()
