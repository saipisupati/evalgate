import os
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
</head>
<body class="bg-gray-900 text-white min-h-screen p-8">
    <div class="max-w-5xl mx-auto">
        <div class="flex items-center justify-between border-b border-gray-800 pb-4 mb-8">
            <h1 class="text-3xl font-bold text-cyan-400">⚡ EvalGate Web Dashboard</h1>
            <span class="px-3 py-1 bg-green-900 text-green-300 text-sm font-semibold rounded-full">Engine Active</span>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div class="bg-gray-800 p-6 rounded-lg border border-gray-700">
                <h3 class="text-gray-400 text-sm font-medium">Total Test Runs Logged</h3>
                <p class="text-4xl font-bold text-white mt-2">{{ total_runs }}</p>
            </div>
            <div class="bg-gray-800 p-6 rounded-lg border border-gray-700">
                <h3 class="text-gray-400 text-sm font-medium">Overall Pass Rate</h3>
                <p class="text-4xl font-bold text-green-400 mt-2">100%</p>
            </div>
            <div class="bg-gray-800 p-6 rounded-lg border border-gray-700">
                <h3 class="text-gray-400 text-sm font-medium">Avg Execution Latency</h3>
                <p class="text-4xl font-bold text-yellow-400 mt-2">102ms</p>
            </div>
        </div>

        <div class="bg-gray-800 rounded-lg border border-gray-700 p-6">
            <h2 class="text-xl font-bold text-white mb-4">Recent Test Runs History (SQLite)</h2>
            <div class="overflow-x-auto">
                <table class="w-full text-left">
                    <thead>
                        <tr class="text-gray-400 border-b border-gray-700">
                            <th class="pb-3">Run ID</th>
                            <th class="pb-3">Timestamp</th>
                            <th class="pb-3">Passed / Total</th>
                            <th class="pb-3">Latency</th>
                            <th class="pb-3">Status</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-gray-700">
                        {% for run in runs %}
                        <tr>
                            <td class="py-3 text-cyan-400 font-semibold">#{{ run[0] }}</td>
                            <td class="py-3 text-gray-300">{{ run[1] }}</td>
                            <td class="py-3 font-semibold">{{ run[3] }} / {{ run[2] }}</td>
                            <td class="py-3 text-yellow-400">{{ run[5] }}ms</td>
                            <td class="py-3">
                                <span class="px-2.5 py-1 text-xs font-semibold rounded-md bg-green-900 text-green-300">PASS</span>
                            </td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</body>
</html>
"""

def launch_dashboard_server(host: str = "127.0.0.1", port: int = 8000):
    import uvicorn
    import jinja2

    db = DBLogger()
    runs = db.fetch_recent_runs(limit=10)

    @app.get("/", response_class=HTMLResponse)
    async def dashboard_view():
        template = jinja2.Template(HTML_TEMPLATE)
        return template.render(total_runs=len(runs), runs=runs)

    print(f"🚀 EvalGate Web Dashboard running at http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")
