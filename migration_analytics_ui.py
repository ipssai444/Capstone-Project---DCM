import codecs

def inject_analytics_ui():
    filepath = 'templates/citizen_dashboard.html'
    try:
        with codecs.open(filepath, 'r', 'utf-8') as f:
            content = f.read()

        # 1. Inject Chart.js CDN
        chartjs_cdn = '<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>'
        if chartjs_cdn not in content:
            content = content.replace('<title>Citizen Dashboard | Digital Complaint Management System</title>', '<title>Citizen Dashboard | Digital Complaint Management System</title>\n  ' + chartjs_cdn)

        # 2. Modify Sidebar Button
        old_button = '<li><a href="#"><i class="fas fa-chart-bar"></i> My Analytics</a></li>'
        new_button = '<li><a href="#" onclick="openAnalyticsModal(event)"><i class="fas fa-chart-bar"></i> My Analytics</a></li>'
        content = content.replace(old_button, new_button)

        # 3. Add Modal HTML Object
        modal_html = """
  <!-- Analytics Modal -->
  <div id="analyticsModal" class="modal-overlay">
    <div class="modal" style="max-width: 800px; width: 90%;">
      <div class="modal-header">
        <h2><i class="fas fa-chart-bar" style="color: var(--primary);"></i> My Analytics</h2>
        <button class="close-btn" onclick="closeAnalyticsModal()">&times;</button>
      </div>
      <div class="modal-content" style="padding: 24px;">
        <p style="color: var(--text-secondary); margin-bottom: 20px;">Tracking your cases and resolution progress across the digital platform.</p>
        
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 30px; margin-top: 20px;">
          <!-- Status Chart Container -->
          <div style="background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
            <h3 style="font-size: 16px; margin-bottom: 15px; color: var(--text-primary); text-align: center;">Case Status Distribution</h3>
            <div style="position: relative; height: 250px; width: 100%;">
                <canvas id="statusChart"></canvas>
            </div>
          </div>

          <!-- Category Chart Container -->
          <div style="background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
            <h3 style="font-size: 16px; margin-bottom: 15px; color: var(--text-primary); text-align: center;">Cases by Category</h3>
            <div style="position: relative; height: 250px; width: 100%;">
                <canvas id="categoryChart"></canvas>
            </div>
          </div>
        </div>

        <!-- Metric Cards -->
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-top: 30px;">
            <div style="background: rgba(37, 99, 235, 0.05); border: 1px solid rgba(37, 99, 235, 0.2); padding: 15px; border-radius: 8px; text-align: center;">
                <h4 style="color: var(--text-secondary); margin-bottom: 5px; font-size: 14px;">Total Cases Filed</h4>
                <div id="metricTotalCases" style="font-size: 28px; font-weight: 700; color: var(--primary);">0</div>
            </div>
            <div style="background: rgba(16, 185, 129, 0.05); border: 1px solid rgba(16, 185, 129, 0.2); padding: 15px; border-radius: 8px; text-align: center;">
                <h4 style="color: var(--text-secondary); margin-bottom: 5px; font-size: 14px;">Cases Resolved</h4>
                <div id="metricResolvedCases" style="font-size: 28px; font-weight: 700; color: var(--secondary);">0</div>
            </div>
            <div style="background: rgba(245, 158, 11, 0.05); border: 1px solid rgba(245, 158, 11, 0.2); padding: 15px; border-radius: 8px; text-align: center;">
                <h4 style="color: var(--text-secondary); margin-bottom: 5px; font-size: 14px;">Pending Review</h4>
                <div id="metricPendingCases" style="font-size: 28px; font-weight: 700; color: var(--accent);">0</div>
            </div>
        </div>
      </div>
      <div class="modal-footer" style="padding-top: 20px; border-top: 1px solid var(--border); display: flex; justify-content: flex-end;">
        <button class="btn-cancel" style="padding: 10px 20px; border-radius: 6px; cursor: pointer;" onclick="closeAnalyticsModal()">Close Analytics</button>
      </div>
    </div>
  </div>
"""
        if 'id="analyticsModal"' not in content:
            content = content.replace('</body>', modal_html + '\n</body>')

        # 4. Add JavaScript Logic
        js_logic = """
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
            if (label === 'Overdue') return 'rgba(239, 68, 68, 0.8)'; // Red
            if (label === 'In Progress') return 'rgba(59, 130, 246, 0.8)'; // Blue
            return 'rgba(156, 163, 175, 0.8)'; // Gray fallbacl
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
"""
        if 'openAnalyticsModal(event)' not in content:
            content = content.replace('</script>\n</body>', js_logic + '\n</script>\n</body>')
        elif 'function openAnalyticsModal' not in content:
            content = content.replace('</script>\n</body>', js_logic + '\n</script>\n</body>')


        with codecs.open(filepath, 'w', 'utf-8') as f:
            f.write(content)
        print("UI successfully injected!")

    except Exception as e:
        print(f"Error: {e}")

inject_analytics_ui()
