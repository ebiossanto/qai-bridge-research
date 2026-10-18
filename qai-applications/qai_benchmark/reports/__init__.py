"""
Geração de relatórios de benchmark (HTML, JSON, CSV).
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional
from dataclasses import asdict
import json
import csv
import time
from pathlib import Path
from collections import defaultdict

from qai_benchmark.core import (
    BenchmarkResult, BenchmarkSuite, ProblemInstance, SolverConfig,
    ProblemType, SolverType
)


# ============================================================
# RELATÓRIO JSON
# ============================================================

def export_json(results: List[BenchmarkResult], filepath: str, 
                metadata: Optional[Dict] = None) -> None:
    """Exporta resultados para JSON."""
    data = {
        "metadata": metadata or {},
        "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_runs": len(results),
        "results": [r.to_dict() for r in results]
    }
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def export_suite_json(suite: BenchmarkSuite, filepath: str) -> None:
    """Exporta suíte completa para JSON."""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(suite.to_dict(), f, indent=2, ensure_ascii=False)


# ============================================================
# RELATÓRIO CSV
# ============================================================

def export_csv(results: List[BenchmarkResult], filepath: str) -> None:
    """Exporta resultados para CSV."""
    if not results:
        return
    
    # Achatar estrutura para CSV
    rows = []
    for r in results:
        row = {
            "run_id": r.run_id,
            "timestamp": r.timestamp,
            "problem_type": r.problem.problem_type.value,
            "problem_size": r.problem.size,
            "problem_seed": r.problem.seed,
            "solver_type": r.solver.solver_type.value,
            "backend": r.solver.backend.value,
            "solution_value": r.solution_value,
            "optimal_gap": r.optimal_gap,
            "time_seconds": r.time_seconds,
            "iterations": r.iterations,
            "function_evaluations": r.function_evaluations,
            "converged": r.converged,
            "cpu_time_seconds": r.cpu_time_seconds,
            "qpu_time_seconds": r.qpu_time_seconds,
            "qpu_shots": r.qpu_shots,
            "peak_memory_mb": r.peak_memory_mb,
            "fidelity": r.fidelity,
            "error_rate": r.error_rate,
            "constraint_violations": r.constraint_violations,
            "cost_usd": r.cost_usd,
            "carbon_footprint_kg_co2": r.carbon_footprint_kg_co2,
            "hostname": r.hostname,
            "git_commit": r.git_commit,
            "error_message": r.error_message or ""
        }
        rows.append(row)
    
    fieldnames = list(rows[0].keys())
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


# ============================================================
# RELATÓRIO HTML
# ============================================================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QAI Benchmark Report - {suite_name}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
               margin: 0; padding: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{ background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%); 
                   color: white; padding: 30px; border-radius: 12px; margin-bottom: 30px; }}
        .header h1 {{ margin: 0; font-size: 2.5rem; }}
        .header p {{ margin: 10px 0 0; opacity: 0.9; }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); 
                       gap: 20px; margin-bottom: 30px; }}
        .stat-card {{ background: white; padding: 20px; border-radius: 12px; 
                      box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        .stat-value {{ font-size: 2rem; font-weight: bold; color: #1e3a8a; }}
        .stat-label {{ color: #6b7280; font-size: 0.9rem; margin-top: 4px; }}
        .section {{ background: white; border-radius: 12px; padding: 25px; 
                    margin-bottom: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        .section h2 {{ margin-top: 0; color: #1f2937; border-bottom: 2px solid #e5e7eb; 
                       padding-bottom: 10px; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #e5e7eb; }}
        th {{ background: #f9fafb; font-weight: 600; color: #374151; }}
        tr:hover {{ background: #f9fafb; }}
        .gap-good {{ color: #059669; font-weight: 600; }}
        .gap-medium {{ color: #d97706; font-weight: 600; }}
        .gap-bad {{ color: #dc2626; font-weight: 600; }}
        .chart-container {{ height: 400px; margin: 20px 0; }}
        .footer {{ text-align: center; color: #9ca3af; margin-top: 40px; font-size: 0.85rem; }}
        .badge {{ display: inline-block; padding: 4px 10px; border-radius: 9999px; 
                  font-size: 0.75rem; font-weight: 600; }}
        .badge-success {{ background: #dcfce7; color: #166534; }}
        .badge-warning {{ background: #fef3c7; color: #92400e; }}
        .badge-error {{ background: #fee2e2; color: #991b1b; }}
        .badge-info {{ background: #dbeafe; color: #1e40af; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 QAI Benchmark Report</h1>
            <p>{suite_name}</p>
            <p style="margin-top: 10px; font-size: 1rem; opacity: 0.8;">
                Gerado em: {timestamp} | Total de execuções: {total_runs}
            </p>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value">{total_runs}</div>
                <div class="stat-label">Total de Execuções</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{num_problems}</div>
                <div class="stat-label">Problemas Testados</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{num_solvers}</div>
                <div class="stat-label">Solvers Comparados</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{avg_gap:.2%}</div>
                <div class="stat-label">Gap Médio vs Ótimo</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{total_time:.1f}s</div>
                <div class="stat-label">Tempo Total</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">${total_cost:.4f}</div>
                <div class="stat-label">Custo Estimado</div>
            </div>
        </div>
        
        <div class="section">
            <h2>📈 Comparação de Solvers</h2>
            <div class="chart-container">
                <canvas id="solverComparisonChart"></canvas>
            </div>
        </div>
        
        <div class="section">
            <h2>📊 Gap vs Ótimo por Tamanho do Problema</h2>
            <div class="chart-container">
                <canvas id="gapBySizeChart"></canvas>
            </div>
        </div>
        
        <div class="section">
            <h2>⏱️ Tempo de Execução por Solver</h2>
            <div class="chart-container">
                <canvas id="timeChart"></canvas>
            </div>
        </div>
        
        <div class="section">
            <h2>💰 Custo por Solver</h2>
            <div class="chart-container">
                <canvas id="costChart"></canvas>
            </div>
        </div>
        
        <div class="section">
            <h2>📋 Tabela Detalhada de Resultados</h2>
            <div style="overflow-x: auto;">
                {results_table}
            </div>
        </div>
        
        <div class="footer">
            QAI Benchmark Framework | Gerado automaticamente em {timestamp}
        </div>
    </div>
    
    <script>
        // Dados para gráficos
        const solverData = {solver_data_json};
        const gapBySizeData = {gap_by_size_json};
        const timeData = {time_data_json};
        const costData = {cost_data_json};
        
        // Cores
        const colors = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16'];
        
        // Gráfico 1: Comparação de Solvers (Gap médio)
        new Chart(document.getElementById('solverComparisonChart'), {{
            type: 'bar',
            data: {{
                labels: solverData.labels,
                datasets: [{{
                    label: 'Gap Médio vs Ótimo (%)',
                    data: solverData.gaps,
                    backgroundColor: colors.slice(0, solverData.labels.length),
                    borderColor: colors.slice(0, solverData.labels.length).map(c => c.replace(')', ', 1)').replace('rgb', 'rgba')),
                    borderWidth: 1
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{ y: {{ beginAtZero: true, title: {{ display: true, text: 'Gap (%)' }} }} }}
            }}
        }});
        
        // Gráfico 2: Gap por Tamanho
        new Chart(document.getElementById('gapBySizeChart'), {{
            type: 'line',
            data: {{
                labels: gapBySizeData.sizes,
                datasets: gapBySizeData.datasets.map((d, i) => ({{
                    label: d.label,
                    data: d.gaps,
                    borderColor: colors[i % colors.length],
                    backgroundColor: colors[i % colors.length].replace(')', ', 0.1)').replace('rgb', 'rgba'),
                    fill: false,
                    tension: 0.2
                }}))
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                scales: {{ y: {{ beginAtZero: true, title: {{ display: true, text: 'Gap (%)' }} }},
                          x: {{ title: {{ display: true, text: 'Tamanho do Problema (n)' }} }} }}
            }}
        }});
        
        // Gráfico 3: Tempo por Solver
        new Chart(document.getElementById('timeChart'), {{
            type: 'bar',
            data: {{
                labels: timeData.labels,
                datasets: [{{
                    label: 'Tempo Médio (s)',
                    data: timeData.times,
                    backgroundColor: colors.slice(0, timeData.labels.length),
                    borderWidth: 1
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{ y: {{ beginAtZero: true, type: 'logarithmic', title: {{ display: true, text: 'Tempo (s) - Log Scale' }} }} }}
            }}
        }});
        
        // Gráfico 4: Custo por Solver
        new Chart(document.getElementById('costChart'), {{
            type: 'bar',
            data: {{
                labels: costData.labels,
                datasets: [{{
                    label: 'Custo Estimado (USD)',
                    data: costData.costs,
                    backgroundColor: colors.slice(0, costData.labels.length),
                    borderWidth: 1
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{ y: {{ beginAtZero: true, title: {{ display: true, text: 'Custo (USD)' }} }} }}
            }}
        }});
    </script>
</body>
</html>
"""


def export_html(results: List[BenchmarkResult], filepath: str, 
                suite_name: str = "QAI Benchmark Results") -> None:
    """Exporta resultados para HTML interativo com gráficos."""
    
    if not results:
        return
    
    # Agregar dados para gráficos
    solver_stats = defaultdict(lambda: {
        "gaps": [], "times": [], "costs": [], "sizes": defaultdict(list)
    })
    
    for r in results:
        solver_name = r.solver.solver_type.value
        gap_pct = r.optimal_gap * 100 if r.optimal_gap != float("inf") else 100
        solver_stats[solver_name]["gaps"].append(gap_pct)
        solver_stats[solver_name]["times"].append(r.time_seconds)
        solver_stats[solver_name]["costs"].append(r.cost_usd)
        solver_stats[solver_name]["sizes"][r.problem.size].append(gap_pct)
    
    # Preparar dados JSON para template
    solver_labels = list(solver_stats.keys())
    solver_gaps = [sum(solver_stats[s]["gaps"]) / max(len(solver_stats[s]["gaps"]), 1) for s in solver_labels]
    solver_times = [sum(solver_stats[s]["times"]) / max(len(solver_stats[s]["times"]), 1) for s in solver_labels]
    solver_costs = [sum(solver_stats[s]["costs"]) / max(len(solver_stats[s]["costs"]), 1) for s in solver_labels]
    
    # Gap por tamanho
    all_sizes = sorted(set(r.problem.size for r in results))
    gap_by_size_datasets = []
    for solver_name in solver_labels:
        gaps_by_size = []
        for size in all_sizes:
            vals = solver_stats[solver_name]["sizes"].get(size, [])
            avg_gap = sum(vals) / len(vals) if vals else 0
            gaps_by_size.append(avg_gap)
        gap_by_size_datasets.append({"label": solver_name, "gaps": gaps_by_size})
    
    # Tabela de resultados
    rows = []
    for r in results:
        gap_class = "gap-good" if r.optimal_gap < 0.05 else ("gap-medium" if r.optimal_gap < 0.2 else "gap-bad")
        gap_display = f"{r.optimal_gap:.2%}" if r.optimal_gap != float("inf") else "N/A"
        converged_badge = "badge-success" if r.converged else "badge-error"
        
        rows.append(f"""
        <tr>
            <td>{r.run_id}</td>
            <td>{r.problem.problem_type.value}</td>
            <td>{r.problem.size}</td>
            <td>{r.solver.solver_type.value}</td>
            <td>{r.solution_value:.4f}</td>
            <td class="{gap_class}">{gap_display}</td>
            <td>{r.time_seconds:.3f}s</td>
            <td>{r.iterations}</td>
            <td><span class="badge {converged_badge}">{'Sim' if r.converged else 'Não'}</span></td>
            <td>${r.cost_usd:.6f}</td>
        </tr>
        """)
    
    results_table = f"""
    <table>
        <thead>
            <tr>
                <th>Run ID</th><th>Problema</th><th>Tamanho</th><th>Solver</th>
                <th>Valor</th><th>Gap</th><th>Tempo</th><th>Iters</th><th>Conv.</th><th>Custo</th>
            </tr>
        </thead>
        <tbody>
            {''.join(rows)}
        </tbody>
    </table>
    """
    
    # Calcular estatísticas globais
    total_runs = len(results)
    num_problems = len(set((r.problem.problem_type.value, r.problem.size) for r in results))
    num_solvers = len(set(r.solver.solver_type.value for r in results))
    avg_gap = sum(r.optimal_gap for r in results if r.optimal_gap != float("inf")) / max(1, sum(1 for r in results if r.optimal_gap != float("inf")))
    total_time = sum(r.time_seconds for r in results)
    total_cost = sum(r.cost_usd for r in results)
    
    # JSON para JavaScript
    import json
    solver_data_json = json.dumps({"labels": solver_labels, "gaps": solver_gaps})
    gap_by_size_json = json.dumps({"sizes": all_sizes, "datasets": gap_by_size_datasets})
    time_data_json = json.dumps({"labels": solver_labels, "times": solver_times})
    cost_data_json = json.dumps({"labels": solver_labels, "costs": solver_costs})
    
    html = HTML_TEMPLATE.format(
        suite_name=suite_name,
        timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
        total_runs=total_runs,
        num_problems=num_problems,
        num_solvers=num_solvers,
        avg_gap=avg_gap,
        total_time=total_time,
        total_cost=total_cost,
        results_table=results_table,
        solver_data_json=solver_data_json,
        gap_by_size_json=gap_by_size_json,
        time_data_json=time_data_json,
        cost_data_json=cost_data_json
    )
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html)


# ============================================================
# RELATÓRIO MARKDOWN
# ============================================================

def export_markdown(results: List[BenchmarkResult], filepath: str,
                    suite_name: str = "QAI Benchmark Results") -> None:
    """Exporta resultados para Markdown."""
    
    if not results:
        return
    
    lines = [
        f"# {suite_name}",
        f"",
        f"**Gerado em:** {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Total de execuções:** {len(results)}",
        f"",
        "---",
        "## Resumo Estatístico",
        ""
    ]
    
    # Agregar por solver
    solver_stats = defaultdict(lambda: {"gaps": [], "times": [], "costs": [], "count": 0})
    
    for r in results:
        solver_name = r.solver.solver_type.value
        solver_stats[solver_name]["gaps"].append(r.optimal_gap)
        solver_stats[solver_name]["times"].append(r.time_seconds)
        solver_stats[solver_name]["costs"].append(r.cost_usd)
        solver_stats[solver_name]["count"] += 1
    
    lines.extend([
        "| Solver | Execuções | Gap Médio | Tempo Médio (s) | Custo Médio (USD) |",
        "|--------|-----------|-----------|-----------------|-------------------|"
    ])
    
    for solver_name, stats in sorted(solver_stats.items()):
        avg_gap = sum(stats["gaps"]) / stats["count"] if stats["count"] > 0 else 0
        avg_time = sum(stats["times"]) / stats["count"] if stats["count"] > 0 else 0
        avg_cost = sum(stats["costs"]) / stats["count"] if stats["count"] > 0 else 0
        
        lines.append(f"| {solver_name} | {stats['count']} | {avg_gap:.2%} | {avg_time:.3f} | ${avg_cost:.6f} |")
    
    lines.extend(["", "---", "## Resultados Detalhados", ""])
    
    # Tabela detalhada
    lines.extend([
        "| Run ID | Problema | Tamanho | Solver | Valor | Gap | Tempo (s) | Conv. | Custo (USD) |",
        "|--------|----------|---------|--------|-------|-----|-----------|-------|-------------|"
    ])
    
    for r in results:
        gap_display = f"{r.optimal_gap:.2%}" if r.optimal_gap != float("inf") else "N/A"
        converged = "✅" if r.converged else "❌"
        
        lines.append(f"| {r.run_id} | {r.problem.problem_type.value} | {r.problem.size} | "
                     f"{r.solver.solver_type.value} | {r.solution_value:.4f} | {gap_display} | "
                     f"{r.time_seconds:.3f} | {converged} | ${r.cost_usd:.6f} |")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("\n".join(lines))


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "export_json", "export_csv", "export_html", "export_markdown",
    "export_suite_json"
]