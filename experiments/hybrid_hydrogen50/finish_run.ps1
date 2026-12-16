param([Parameter(Mandatory=$true)][int]$SupervisorPid,[string]$OutputPath='annotation_work/hybrid_hydrogen50_bge')
$ErrorActionPreference = 'Stop'
if (Get-Process -Id $SupervisorPid -ErrorAction SilentlyContinue) { Wait-Process -Id $SupervisorPid }
python experiments/hybrid_hydrogen50/workflow.py export --out $OutputPath
if ($LASTEXITCODE -ne 0) { throw 'Export failed' }
python experiments/hybrid_hydrogen50/statistics_run.py --out $OutputPath --replicates 2000
if ($LASTEXITCODE -ne 0) { throw 'Statistics failed' }
Copy-Item -LiteralPath (Join-Path $OutputPath 'experiment_report.md') -Destination 'reports/StudentBench_Hybrid50_BGE_report.md'
