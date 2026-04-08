import codecs

def inject_premium_analytics():
    filepath = 'templates/citizen_dashboard.html'
    try:
        with codecs.open(filepath, 'r', 'utf-8') as f:
            content = f.read()

        # Remove the old static modal if present
        if 'id="analyticsModal"' in content:
            # We need to strip out the old modal and script. 
            # Easiest way is to slice the string based on known markers we injected.
            old_start = content.find('<!-- Analytics Modal -->')
            old_end = content.find('  </div>\n\n<script>\n    // --- ANALYTICS MODAL LOGIC ---')
            if old_start != -1 and old_end != -1:
                # Remove up to the exact ending of the old script
                script_end = content.find('</script>\n\n</body>', old_end)
                if script_end != -1:
                    content = content[:old_start] + '\n</body>'

        # New highly stylized Premium Modal
        premium_html_and_js = """
  <!-- Premium Analytics Modal -->
  <div id="analyticsModal" class="modal-overlay" style="display: none; align-items: center; justify-content: center; background: rgba(15, 23, 42, 0.85); backdrop-filter: blur(8px); z-index: 9999;">
    <div class="modal" style="max-width: 900px; width: 95%; background: linear-gradient(145deg, #ffffff, #f8fafc); border-radius: 20px; box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.4); border: 1px solid rgba(255,255,255,0.2); overflow: hidden; transform: scale(0.95); opacity: 0; transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);">
      
      <!-- Header -->
      <div class="modal-header" style="background: linear-gradient(90deg, var(--primary-dark), var(--primary)); padding: 25px 30px; border-bottom: none; display: flex; justify-content: space-between; align-items: center;">
        <h2 style="color: white; font-size: 24px; margin: 0; display: flex; align-items: center; gap: 12px; font-weight: 700; letter-spacing: 0.5px;">
            <i class="fas fa-chart-pie" style="font-size: 28px; filter: drop-shadow(0 2px 4px rgba(0,0,0,0.2));"></i> Global Analytics
        </h2>
        <button class="close-btn" onclick="closeAnalyticsModal()" style="color: white; opacity: 0.8; font-size: 28px; transition: all 0.2s; background: transparent; border: none; cursor: pointer;">&times;</button>
      </div>
      
      <!-- Content -->
      <div class="modal-content" style="padding: 35px;">
        <p style="color: #64748b; margin-bottom: 25px; font-size: 16px; font-weight: 500;">Real-time intelligence on your case portfolio.</p>
        
        <!-- KPI METRICS -->
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-bottom: 35px;">
            <div style="background: white; border: 1px solid #e2e8f0; padding: 20px; border-radius: 16px; text-align: center; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05); transition: transform 0.2s;" onmouseover="this.style.transform='translateY(-5px)'" onmouseout="this.style.transform='none'">
                <i class="fas fa-folder-open" style="font-size: 24px; color: var(--primary); margin-bottom: 15px; opacity: 0.8;"></i>
                <h4 style="color: #64748b; margin-bottom: 5px; font-size: 13px; text-transform: uppercase; letter-spacing: 1px;">Lifetime Cases</h4>
                <div id="metricTotalCases" style="font-size: 36px; font-weight: 800; color: #1e293b; font-family: 'Inter', sans-serif;">0</div>
            </div>
            <div style="background: white; border: 1px solid #e2e8f0; padding: 20px; border-radius: 16px; text-align: center; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05); transition: transform 0.2s;" onmouseover="this.style.transform='translateY(-5px)'" onmouseout="this.style.transform='none'">
                <i class="fas fa-check-circle" style="font-size: 24px; color: var(--secondary); margin-bottom: 15px; opacity: 0.8;"></i>
                <h4 style="color: #64748b; margin-bottom: 5px; font-size: 13px; text-transform: uppercase; letter-spacing: 1px;">Resolved Success</h4>
                <div id="metricResolvedCases" style="font-size: 36px; font-weight: 800; color: #1e293b; font-family: 'Inter', sans-serif;">0</div>
            </div>
            <div style="background: white; border: 1px solid #e2e8f0; padding: 20px; border-radius: 16px; text-align: center; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05); transition: transform 0.2s;" onmouseover="this.style.transform='translateY(-5px)'" onmouseout="this.style.transform='none'">
                <i class="fas fa-hourglass-half" style="font-size: 24px; color: var(--accent); margin-bottom: 15px; opacity: 0.8;"></i>
                <h4 style="color: #64748b; margin-bottom: 5px; font-size: 13px; text-transform: uppercase; letter-spacing: 1px;">Action Required</h4>
                <div id="metricPendingCases" style="font-size: 36px; font-weight: 800; color: #1e293b; font-family: 'Inter', sans-serif;">0</div>
            </div>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 30px;">
          <!-- Status Chart -->
          <div style="background: white; border: 1px solid #e2e8f0; border-radius: 16px; padding: 25px; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.05);">
            <h3 style="font-size: 18px; font-weight: 700; margin-bottom: 20px; color: #334155; display: flex; align-items: center; gap: 8px;">
                <i class="fas fa-chart-line" style="color: var(--primary-light);"></i> Operational Status
            </h3>
            <div style="position: relative; height: 280px; width: 100%;">
                <canvas id="statusChart"></canvas>
            </div>
          </div>

          <!-- Category Chart -->
          <div style="background: white; border: 1px solid #e2e8f0; border-radius: 16px; padding: 25px; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.05);">
            <h3 style="font-size: 18px; font-weight: 700; margin-bottom: 20px; color: #334155; display: flex; align-items: center; gap: 8px;">
                <i class="fas fa-layer-group" style="color: var(--primary-light);"></i> Case Categorization
            </h3>
            <div style="position: relative; height: 280px; width: 100%;">
                <canvas id="categoryChart"></canvas>
            </div>
          </div>
        </div>
      </div>
      
      <!-- Footer -->
      <div class="modal-footer" style="padding: 20px 35px; background: #f8fafc; border-top: 1px solid #e2e8f0; display: flex; justify-content: flex-end;">
        <button onclick="closeAnalyticsModal()" style="padding: 12px 28px; border-radius: 8px; cursor: pointer; background: white; border: 1px solid #cbd5e1; color: #475569; font-weight: 600; font-size: 15px; transition: all 0.2s; box-shadow: 0 1px 2px rgba(0,0,0,0.05);" onmouseover="this.style.background='#f1f5f9'; this.style.borderColor='#94a3b8';" onmouseout="this.style.background='white'; this.style.borderColor='#cbd5e1';">Dismiss</button>
      </div>
    </div>
  </div>

<script>
    let statusChartInstance = null;
    let categoryChartInstance = null;

    // Attach listener globally to bypass inline HTML quirks
    document.addEventListener('DOMContentLoaded', () => {
        document.querySelectorAll('a').forEach(link => {
            if (link.innerHTML.includes('My Analytics')) {
                link.setAttribute('onclick', 'openAnalyticsModal(event)');
            }
        });
    });

    window.openAnalyticsModal = function(event) {
        if (event) {
            event.preventDefault();
            event.stopPropagation();
        }
        const overlay = document.getElementById('analyticsModal');
        overlay.style.display = 'flex';
        
        // Next frame animation trigger
        requestAnimationFrame(() => {
            const modalWindow = overlay.querySelector('.modal');
            modalWindow.style.opacity = '1';
            modalWindow.style.transform = 'scale(1)';
        });
        
        fetchCitizenAnalytics();
    }

    window.closeAnalyticsModal = function() {
        const overlay = document.getElementById('analyticsModal');
        const modalWindow = overlay.querySelector('.modal');
        modalWindow.style.opacity = '0';
        modalWindow.style.transform = 'scale(0.95)';
        
        setTimeout(() => {
            overlay.style.display = 'none';
        }, 300); // Wait for transition
        
        if (statusChartInstance) statusChartInstance.destroy();
        if (categoryChartInstance) categoryChartInstance.destroy();
    }

    async function fetchCitizenAnalytics() {
        try {
            const response = await fetch('/api/citizen/analytics');
            const data = await response.json();
            
            if (data.success) {
                // Animated counting
                animateValue('metricTotalCases', 0, data.total_complaints || 0, 1000);
                animateValue('metricResolvedCases', 0, data.status_distribution['Resolved'] || 0, 1000);
                
                let pendingTotal = 0;
                ['Pending', 'In Progress', 'In Review', 'Overdue'].forEach(s => {
                    if (data.status_distribution[s]) pendingTotal += data.status_distribution[s];
                });
                animateValue('metricPendingCases', 0, pendingTotal, 1000);

                renderStatusChart(data.status_distribution);
                renderCategoryChart(data.category_distribution);
            }
        } catch (error) {
            console.error("Analytics Error:", error);
        }
    }

    function animateValue(id, start, end, duration) {
        if (start === end) {
            document.getElementById(id).innerHTML = end;
            return;
        }
        let range = end - start;
        let current = start;
        let increment = end > start ? 1 : -1;
        let stepTime = Math.abs(Math.floor(duration / range));
        if (stepTime < 10) stepTime = 10;
        let obj = document.getElementById(id);
        let timer = setInterval(function() {
            current += increment;
            obj.innerHTML = current;
            if (current == end) clearInterval(timer);
        }, stepTime);
    }

    function renderStatusChart(statusData) {
        const ctx = document.getElementById('statusChart').getContext('2d');
        const labels = Object.keys(statusData);
        const values = Object.values(statusData);

        // Premium Vibrant Colors
        const rawColors = labels.map(label => {
            let l = label.toLowerCase();
            if (l.includes('resolve') || l.includes('close')) return {base: '#10b981', hover: '#059669'};
            if (l.includes('pending')) return {base: '#f59e0b', hover: '#d97706'};
            if (l.includes('overdue')) return {base: '#ef4444', hover: '#b91c1c'};
            if (l.includes('progress')) return {base: '#3b82f6', hover: '#2563eb'};
            return {base: '#8b5cf6', hover: '#7c3aed'};
        });

        statusChartInstance = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: labels,
                datasets: [{
                    data: values,
                    backgroundColor: rawColors.map(c => c.base),
                    hoverBackgroundColor: rawColors.map(c => c.hover),
                    borderWidth: 3,
                    borderColor: '#ffffff',
                    hoverOffset: 10
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: { animateScale: true, animateRotate: true, duration: 1500, easing: 'easeOutQuart' },
                plugins: {
                    legend: { position: 'right', labels: { padding: 20, font: { family: 'Inter', size: 13, weight: '500' } } },
                    tooltip: { backgroundColor: '#1e293b', titleFont: { size: 14 }, bodyFont: { size: 14 }, padding: 12, cornerRadius: 8, displayColors: true }
                },
                cutout: '70%'
            }
        });
    }

    function renderCategoryChart(catData) {
        const ctx = document.getElementById('categoryChart').getContext('2d');
        const labels = Object.keys(catData);
        const values = Object.values(catData);

        // Gradient for bars
        let gradient = ctx.createLinearGradient(0, 0, 0, 400);
        gradient.addColorStop(0, '#6366f1'); // Indigo 500
        gradient.addColorStop(1, '#a855f7'); // Purple 500

        categoryChartInstance = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: ' Filed Components ',
                    data: values,
                    backgroundColor: gradient,
                    borderRadius: 8,
                    borderSkipped: false,
                    barThickness: 25
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: { duration: 1500, easing: 'easeOutQuart' },
                plugins: {
                    legend: { display: false },
                    tooltip: { backgroundColor: '#1e293b', padding: 12, cornerRadius: 8 }
                },
                scales: {
                    y: { beginAtZero: true, grid: { color: '#f1f5f9', drawBorder: false }, ticks: { precision: 0, font: { family: 'Inter' } } },
                    x: { grid: { display: false, drawBorder: false }, ticks: { font: { family: 'Inter', size: 12 } } }
                }
            }
        });
    }
</script>
"""
        # We always want this perfectly before </body>
        content = content.replace('</body>', premium_html_and_js + '\n</body>')
        
        with codecs.open(filepath, 'w', 'utf-8') as f:
            f.write(content)
        
        print("Premium Analytics Fully Injected!")

    except Exception as e:
        print(f"Error: {e}")

inject_premium_analytics()
