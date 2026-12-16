param([Parameter(Mandatory=$true)][int]$FirstSupervisorPid,[Parameter(Mandatory=$true)][int]$WarmPid)
$ErrorActionPreference='Stop'
$first='annotation_work/hybrid_hydrogen50_bge'
$second='annotation_work/hybrid_hydrogen50_bge_wave2'
$pooled='annotation_work/hybrid_bge100'
if (Get-Process -Id $FirstSupervisorPid -ErrorAction SilentlyContinue) { Wait-Process -Id $FirstSupervisorPid }
python experiments/hybrid_hydrogen50/workflow.py export --out $first
if ($LASTEXITCODE -ne 0) { throw 'First export failed' }
$checkpoint=Get-Content (Join-Path $first 'checkpoint.json') -Raw | ConvertFrom-Json
if ($checkpoint.status -ne 'PROVISIONAL_COMPLETE') { throw 'First wave incomplete; preserve checkpoint and resolve before wave two annotation' }
if (Get-Process -Id $WarmPid -ErrorAction SilentlyContinue) { Wait-Process -Id $WarmPid }
python experiments/hybrid_hydrogen50/workflow.py predict --out $second
if ($LASTEXITCODE -ne 0) { throw 'Second routing failed' }
python experiments/hybrid_hydrogen50/workflow.py export --out $second
if ($LASTEXITCODE -ne 0) { throw 'Second export failed' }
python experiments/hybrid_hydrogen50/supervise.py --out $second --execute --max-batches 500
$annotationExitCode=$LASTEXITCODE
python experiments/hybrid_hydrogen50/workflow.py export --out $second
if ($LASTEXITCODE -ne 0) { throw 'Second export failed after annotation' }
python experiments/hybrid_hydrogen50/statistics_run.py --out $second
if ($LASTEXITCODE -ne 0) { throw 'Second statistics failed' }
python experiments/hybrid_hydrogen50/extend_run.py merge --parent $first --second $second --out $pooled
if ($LASTEXITCODE -ne 0) { throw 'Pooled merge failed' }
python experiments/hybrid_hydrogen50/statistics_run.py --out $pooled
if ($LASTEXITCODE -ne 0) { throw 'Pooled annotation statistics failed' }
python experiments/hybrid_hydrogen50/represent_run.py --source $pooled --out (Join-Path $pooled 'representations') --shuffles 20
if ($LASTEXITCODE -ne 0) { throw 'Representations failed' }
Copy-Item -LiteralPath (Join-Path $pooled 'experiment_report.md') -Destination 'reports/StudentBench_Hybrid100_annotation_report.md'
Copy-Item -LiteralPath (Join-Path $pooled 'representations/report.md') -Destination 'reports/StudentBench_Hybrid100_R1_R2_R3_report.md'
if ($annotationExitCode -ne 0) { Write-Warning 'PARTIAL annotation; statistical and representation outputs explicitly record incomplete sessions' }
