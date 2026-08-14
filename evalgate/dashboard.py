import os
import json
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from evalgate.db import DBLogger

app = FastAPI(title="EvalGate Dashboard")

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>EvalGate Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body class="bg-gray-900 text-white min-h-screen p-8">
    <div class="max-w-6xl mx-auto">
        <!-- Header -->
        <div class="flex items-center justify-between border-b border-gray-800 pb-4 mb-8">
            <div>
                <h1 class="text-3xl font-bold text-cyan-400 flex items-center gap-2">
                    ⚡ EvalGate Telemetry Dashboard
                </h1>
                <p class="text-gray-400 text-sm mt-1">Real-time LLM test metrics & latency trends</p>
            </div>
            <span class="px-3 py-1 bg-green-900 text-green-300 text-sm font-semibold rounded-full border border-green-700">
                Engine Active
            </span>
        </div>

        <!-- Metric Cards -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div class="bg-gray-800 p-6 rounded-xl border border-gray-700 shadow-lg">
                <h3 class="text-gray-400 text-xs font-semibold uppercase tracking-wider">Total Test Runs Logged</h3>
                <p class="text-4xl font-extrabold text-white mt-2">{{ total_runs }}</p>
            </div>
            <div class="bg-gray-800 p-6 rounded-xl border border-gray-700 shadow-lg">
                <h3 class="text-gray-400 text-xs font-semibold uppercase tracking-wider">Overall Pass Rate</h3>
                <p class="text-4xl font-extrabold text-green-400 mt-2">{{ pass_rate }}%</p>
            </div>
            <div class="bg-gray-800 p-6 rounded-xl border border-gray-700 shadow-lg">
                <h3 class="text-gray-400 text-xs font-semibold uppercase tracking-wider">Avg Execution Latency</h3>
                <p class="text-4xl font-extrabold text-yellow-400 mt-2">{{ avg_latency }}ms</p>
            </div>
        </div>

        <!-- Charts Section -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-8 mb-8">
            <!-- Latency Chart -->
            <div class="bg-gray-800 p-6 rounded-xl border border-gray-700 shadow-lg">
                <h3 class="text-lg font-bold text-white mb-4">⏱️ Execution Latency Trend (ms)</h3>
                <div class="h-64">
                    <canvas id="latencyChart"></canvas>
                </div>
            </div>
            <!-- Pass/Fail Chart -->
            <div class="bg-gray-800 p-6 rounded-xl border border-gray-700 shadow-lg">
                <h3 class="text-lg font-bold text-white mb-4">📊 Test Execution Volume & Pass Rate</h3>
                <div class="h-64">
                    <canvas id="volumeChart"></canvas>
                </div>
            </div>
        </div>

        <!-- Run History Table -->
        <div class="bg-gray-800 rounded-xl border border-gray-700 p-6 shadow-lg">
            <h2 class="text-xl font-bold text-white mb-4">Recent Test Runs History (SQLite)</h2>
            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse">
                    <thead>
                        <tr class="text-gray-400 text-xs uppercase tracking-wider border-b border-gray-700">
                            <th class="pb-3">Run ID</th>
                            <th class="pb-3">Timestamp</th>
                            <th class="pb-3">Passed / Total</th>
                            <th class="pb-3">Latency</th>
                            <th class="pb-3">Status</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-gray-700 text-sm">
                        {% for run in runs %}
                        <tr class="hover:bg-gray-750 transition-colors">
                            <td class="py-3 text-cyan-400 font-semibold">#{{ run[0] }}</td>
                            <td class="py-3 text-gray-300">{{ run[1] }}</td>
                            <td class="py-3 font-semibold text-white">{{ run[3] }} / {{ run[2] }}</td>
                            <td class="py-3 text-yellow-400 font-medium">{{ run[5] }}ms</td>
                            <td class="py-3">
                                {% if run[4] == 0 %}
                                <span class="px-2.5 py-1 text-xs font-semibold rounded-md bg-green-900/80 text-green-300 border border-green-700">PASS</span>
                                {% else %}
                                <span class="px-2.5 py-1 text-xs font-semibold rounded-md bg-red-900/80 text-red-300 border border-red-700">FAIL</span>
                                {% endif %}
                            </td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <!-- Chart.js Initialization Script -->
    <script>
        const timestamps = {{ timestamps_json | safe }};
        const latencies = {{ latencies_json | safe }};
        const passedCounts = {{ passed_json | safe }};
        const failedCounts = {{ failed_json | safe }};

        // Latency Trend Line Chart
        const ctxLatency = document.getElementById('latencyChart').getContext('2d');
        new Chart(ctxLatency, {
            type: 'line',
            data: {
                labels: timestamps,
                datasets: [{
                    label: 'Execution Latency (ms)',
                    data: latencies,
                    borderColor: '#facc15',
                    backgroundColor: 'rgba(250, 204, 21, 0.1)',
                    borderWidth: 2.5,
                    fill: true,
                    tension: 0.35,
                    pointRadius: 4,
                    pointHoverRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { ticks: { color: '#9ca3af' }, grid: { color: '#374151' } },
                    y: { ticks: { color: '#9ca3af' }, grid: { color: '#374151' }, beginAtZero: true }
                }
            }
        });

        // Test Execution Volume Bar Chart
        const ctxVolume = document.getElementById('volumeChart').getContext('2d');
        new Chart(ctxVolume, {
            type: 'bar',
            data: {
                labels: timestamps,
                datasets: [
                    {
                        label: 'Passed Tests',
                        data: passedCounts,
                        backgroundColor: '#4ade80',
                        borderRadius: 4
                    },
                    {
                        label: 'Failed Tests',
                        data: failedCounts,
                        backgroundColor: '#f87171',
                        borderRadius: 4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { labels: { color: '#9ca3af' } } },
                scales: {
                    x: { ticks: { color: '#9ca3af' }, grid: { color: '#374151' }, stacked: true },
                    y: { ticks: { color: '#9ca3af' }, grid: { color: '#374151' }, stacked: true, beginAtZero: true }
                }
            }
        });
    </script>
</body>
</html>
"""

def launch_dashboard_server(host: str = "127.0.0.1", port: int = 8000):
    import uvicorn
    import jinja2

    db = DBLogger()
    runs = db.fetch_recent_runs(limit=15)

    total_runs = len(runs)
    if total_runs > 0:
        total_passed = sum(r[3] for r in runs)
        total_tests = sum(r[2] for r in runs)
        pass_rate = round((total_passed / total_tests * 100), 1) if total_tests > 0 else 100.0
        avg_latency = round(sum(r[5] for r in runs) / total_runs, 1)
    else:
        pass_rate = 100.0
        avg_latency = 0.0

    # Format data for Chart.js (chronological order)
    chrono_runs = list(reversed(runs))
    timestamps = [r[1].split()[1] if " " in str(r[1]) else str(r[1]) for r in chrono_runs]
    latencies = [round(r[5], 2) for r in chrono_runs]
    passed_counts = [r[3] for r in chrono_runs]
    failed_counts = [r[4] for r in chrono_runs]

    @app.get("/", response_class=HTMLResponse)
    async def dashboard_view():
        template = jinja2.Template(HTML_TEMPLATE)
        return template.render(
            total_runs=total_runs,
            runs=runs,
            pass_rate=pass_rate,
            avg_latency=avg_latency,
            timestamps_json=json.dumps(timestamps),
            latencies_json=json.dumps(latencies),
            passed_json=json.dumps(passed_counts),
            failed_json=json.dumps(failed_counts)
        )

    print(f"🚀 EvalGate Web Dashboard running at http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")
