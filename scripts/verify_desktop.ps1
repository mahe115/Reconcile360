# Read-only comparison of the open Reconcile360 Desktop model with its warehouse.
param([ValidateRange(1,65535)][int]$Port, [switch]$MetadataOnly, [switch]$RequireSqlSource)
$ErrorActionPreference='Stop'
if (!$Port) {
    $windows = @(Get-Process PBIDesktop | Where-Object MainWindowTitle -Like 'Reconcile360*')
    if ($windows.Count -ne 1) { throw 'Open one Reconcile360 report or supply -Port.' }
    $desktopId = $windows[0].Id
    $engine = Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe' AND ParentProcessId=$desktopId"
    if (!$engine) { throw 'No report model is running.' }
    $ports = @(Get-NetTCPConnection -State Listen -OwningProcess $engine.ProcessId |
        Where-Object LocalAddress -In '127.0.0.1','::1' | Select-Object -ExpandProperty LocalPort -Unique)
    if ($ports.Count -ne 1) { throw 'Supply the local model port with -Port.' }
    $Port = $ports[0]
}
$dir=(Resolve-Path artifacts/tom/lib/net472).Path
foreach ($file in 'Microsoft.AnalysisServices.Core','Microsoft.AnalysisServices.Tabular.Json','Microsoft.AnalysisServices.Tabular') {
    [void][Reflection.Assembly]::LoadFrom((Join-Path $dir "$file.dll"))
}
function Read-ReportDax($server,[string]$query) {
    $results=$null
    $statement=[Security.SecurityElement]::Escape($query)
    # Viewer sessions can query the model without being allowed to enumerate catalogs.
    $reader=$server.ExecuteReader(('<Statement xmlns="urn:schemas-microsoft-com:xml-analysis">'+$statement+'</Statement>'),[ref]$results,@{Catalog=$catalog},$true)
    if (!$reader) { throw (($results | ForEach-Object {$_.Messages.Description}) -join ' ') }
    try {
        while ($reader.Read()) {
            $row=[ordered]@{}
            for ($i=0;$i -lt $reader.FieldCount;$i++) {
                $key=$reader.GetName($i) -replace '^.*\[|\]$',''
                $row[$key]=if($reader.IsDBNull($i)){$null}else{$reader.GetValue($i)}
            }
            [pscustomobject]$row
        }
    } finally { $reader.Close() }
}
function Read-ReportSql([string]$query) {
    $cmd=$sql.CreateCommand()
    $cmd.CommandTimeout=120
    $cmd.CommandText=$query
    if ($query.Contains('@snapshot')) {
        # Deadlines are UTC ISO strings. Compare with import time, not the later test time.
        $cmd.Parameters.Add('@snapshot',[System.Data.SqlDbType]::VarChar,23).Value =
            $model.Tables.Find('Issues').Partitions[0].RefreshedTime.ToString('yyyy-MM-ddTHH:mm:ss.fff')
    }
    $table=New-Object System.Data.DataTable
    $reader=$cmd.ExecuteReader()
    try { $table.Load($reader) } finally { $reader.Close(); $cmd.Dispose() }
    $table.Rows
}
function Assert-ReportValues($rows, $reference, $key, $metrics, $ratios) {
    if ($rows.Count -ne $reference.Count) {throw "Row count mismatch for $key"}
    $seen=@{}
    foreach ($row in $rows) {
        if ($null -eq $row.$key -or $seen.ContainsKey($row.$key)) {throw "Missing or duplicate $key"}
        $seen[$row.$key]=$true
        $matchesByKey=@($reference | Where-Object {$_[$key] -eq $row.$key})
        if ($matchesByKey.Count -ne 1) {throw "Unknown $key $($row.$key)"}
        $expected=$matchesByKey[0]
        foreach ($metric in $metrics) {
            if (!$row.psobject.Properties[$metric]) {throw "Missing measure $metric"}
            $value=$row.$metric
            $target=$expected[$metric]
            $message="Mismatch for $($row.$key) $metric (Desktop $value, SQL $target)"
            if ($target -is [DBNull]) {
                if ($null -ne $value) {throw $message}
                continue
            }
            if ($null -eq $value) {throw $message}
            if ($metric -in $ratios) {
                if ([Math]::Abs([double]$value - [double]$target) -gt 1e-10) {throw $message}
            } elseif ([decimal]$value -ne [decimal]$target) {throw $message}
        }
    }
}
$server=New-Object Microsoft.AnalysisServices.Tabular.Server
$sql=New-Object System.Data.SqlClient.SqlConnection 'Server=(localdb)\Reconcile360;Database=Reconcile360DW;Integrated Security=True;Connect Timeout=15'
$connection="Data Source=localhost:$Port"
try {
    $server.Connect($connection)
    $catalog=$server.Databases[0].Name
    $model=$server.Databases[0].Model
    if($model.Tables.Count -ne 8 -or $model.Roles.Count -ne 6 -or !$model.Tables.Find('Issues')) {throw 'Expected the Reconcile360 model with six operations roles'}
    $spec=(Get-Content powerbi/Reconcile360.SemanticModel/model.bim -Raw -Encoding UTF8 | ConvertFrom-Json).model
    $imports=@(foreach ($table in $spec.tables) {
        $partitions=$model.Tables.Find($table.name).Partitions
        if ($partitions.Count -ne 1) {throw "Unexpected partition count for $($table.name)"}
        $partition=$partitions[0]
        $expected=$table.partitions[0].source.expression.Trim().Replace("`r","")
        $actual=$partition.Source.Expression.Trim().Replace("`r","")
        $matchesSql=$actual -ceq $expected -and $actual.Contains('Sql.Database("(localdb)\Reconcile360", "Reconcile360DW")')
        if ($RequireSqlSource -and !$matchesSql) {throw "Expected the project SQL query for $($table.name)"}
        [ordered]@{table=$table.name;matchesSql=$matchesSql;refreshed=$partition.RefreshedTime.ToString('o')}
    })
    if ($RequireSqlSource) {Write-Output "Matched $($imports.Count) SQL imports to the project definition"}
    foreach ($link in $spec.relationships) {
        $live=$model.Relationships.Find($link.name)
        if (!$live.IsActive -or $live.FromTable.Name -ne $link.fromTable -or
            $live.ToTable.Name -ne $link.toTable -or $live.FromColumn.Name -ne $link.fromColumn -or
            $live.ToColumn.Name -ne $link.toColumn) {throw "Relationship changed for $($link.fromTable)"}
    }
    $columns=@(foreach ($table in $spec.tables) {
        foreach ($metric in $table.measures) {
            $measure=$model.Tables.Find($table.name).Measures.Find($metric.name)
            if (!$measure -or $measure.State -ne 'Ready') {throw "Measure unavailable $($metric.name)"}
            '"'+$metric.name+'",['+$metric.name+']'
        }
    })
    $sample=Read-ReportDax $server ('EVALUATE ROW('+($columns -join ',')+')')
    if (!$sample -or @($sample.psobject.Properties).Count -ne $columns.Count) {throw 'Incomplete DAX result'}
    Write-Output "Verified $($spec.relationships.Count) relationships and evaluated $($columns.Count) measures"
    if ($MetadataOnly) {Write-Output 'Skipped refresh state, SQL totals and row visibility checks'; return}
    foreach($t in $model.Tables){
        if ($t.Partitions[0].State -ne 'Ready') { throw "Refresh required for $($t.Name)" }
    }
    try { $sql.Open() } catch [System.Data.SqlClient.SqlException] {
        # Store Desktop may own the running LocalDB process while the CLI reports Stopped.
        $instance=Join-Path $env:LOCALAPPDATA 'Microsoft\Microsoft SQL Server Local DB\Instances\Reconcile360'
        $match=Select-String -LiteralPath (Join-Path $instance 'error.log') -Pattern 'LOCALDB#[0-9A-Fa-f]+\\tsql\\query(?=\s)' | Select-Object -First 1
        if (!$match) {throw}
        $pipe=$match.Matches[0].Value
        $sql.ConnectionString="Server=np:\\.\pipe\$pipe;Database=Reconcile360DW;Integrated Security=True;Connect Timeout=8"
        $sql.Open()
        $master=Read-ReportSql 'SELECT physical_name FROM sys.master_files WHERE database_id=1 AND file_id=1'
        if ($master.physical_name -ne (Join-Path $instance 'master.mdf')) {throw 'Unexpected LocalDB instance'}
    }
    # Aggregate each source at batch grain before joining. Keep successful loads with no issues.
    $reference=@(Read-ReportSql @'
WITH payments AS (
 SELECT batch, COUNT(*) AttemptCount, SUM(amount) AttemptPaise, SUM(matched) LinkedCount,
        SUM(1-matched) UnlinkedCount,
        AVG(CAST(matched AS float)) LinkRate,
        AVG(CASE WHEN status IN ('CAPTURED','PROCESSED') THEN 1e0 ELSE 0e0 END) SuccessRate
 FROM analytics.Payments GROUP BY batch
), decisions AS (
 SELECT batch, COUNT(*) CaseCount,
        AVG(CASE WHEN outcome='RECONCILED' THEN 1e0 ELSE 0e0 END) ReconciledShare
 FROM gold.FactReconciliation GROUP BY batch
), issues AS (
 SELECT batch, COUNT(*) IssueCount, SUM(exposure) ExposurePaise, SUM(unallocated) UnallocatedPaise,
        SUM(CASE WHEN resolved IS NULL AND deadline<@snapshot THEN 1 ELSE 0 END) Overdue,
        SUM(CASE WHEN resolved IS NULL AND deadline<@snapshot THEN exposure ELSE 0 END) OverduePaise,
        SUM(loss) LossPaise, SUM(recovered) RecoveryPaise, COUNT(*)-COUNT(resolved) OpenCount,
        COUNT(resolved) ResolvedCount, SUM(CASE WHEN category='EXCESS_REFUND' THEN 1 ELSE 0 END) RefundFlags,
        CAST(SUM(recovered) AS float)/NULLIF(SUM(loss),0) RecoveryRate
 FROM analytics.Operations GROUP BY batch
), quality AS (
 SELECT batch, SUM(repeats) DuplicateCount, SUM(rejected) RejectedCount,
        SUM(received) ReceivedRows,SUM(accepted) AcceptedRows,
        CAST(SUM(repeats) AS float)/NULLIF(SUM(received),0) RepeatRate,
        CAST(SUM(accepted) AS float)/NULLIF(SUM(received),0) AcceptedRate
 FROM audit.DataQualityResults GROUP BY batch
), failures AS (
 SELECT batch, COUNT(*) FailedLoads FROM audit.FailedLoads GROUP BY batch
)
SELECT r.batch, p.AttemptCount,p.AttemptPaise,p.LinkedCount,p.UnlinkedCount,p.SuccessRate,p.LinkRate,
 q.ReceivedRows,q.AcceptedRows,q.RepeatRate,COALESCE(i.Overdue,0) Overdue,
 COALESCE(i.OverduePaise,0) OverduePaise,CAST(i.Overdue AS float)/NULLIF(i.OpenCount,0) OverdueShare,
 d.CaseCount,d.ReconciledShare,b.DeltaPaise,f.RefundPaise,q.DuplicateCount,q.RejectedCount,q.AcceptedRate,
 COALESCE(i.IssueCount,0) IssueCount, i.ExposurePaise,i.UnallocatedPaise,i.LossPaise,i.RecoveryPaise,
 COALESCE(i.OpenCount,0) OpenCount,COALESCE(i.ResolvedCount,0) ResolvedCount,
 COALESCE(i.RefundFlags,0) RefundFlags,i.RecoveryRate,r.elapsed_ms LoadMs,
 COALESCE(a.FailedLoads,0) FailedLoads,1e0/(1+COALESCE(a.FailedLoads,0)) PipelineSuccess
FROM audit.PipelineRuns r
LEFT JOIN payments p ON p.batch=r.batch
LEFT JOIN decisions d ON d.batch=r.batch
LEFT JOIN issues i ON i.batch=r.batch
LEFT JOIN quality q ON q.batch=r.batch
LEFT JOIN failures a ON a.batch=r.batch
LEFT JOIN (SELECT batch,SUM(ABS(delta)) DeltaPaise FROM analytics.SettlementControl GROUP BY batch) b ON b.batch=r.batch
LEFT JOIN (SELECT batch,SUM(amount) RefundPaise FROM analytics.Refunds GROUP BY batch) f ON f.batch=r.batch
ORDER BY r.batch
'@
    )
    $actual=@(Read-ReportDax $server @'
EVALUATE SUMMARIZECOLUMNS(Batches[batch],
 "AttemptCount",[Attempts],"AttemptPaise",ROUND([Attempted INR]*100,0),"LinkedCount",[Linked],
 "UnlinkedCount",[Unlinked],"SuccessRate",COALESCE([Success rate],0),
 "LinkRate",[Link rate],"ReceivedRows",[Received rows],"AcceptedRows",[Accepted rows],
 "RepeatRate",[Repeat rate],"Overdue",[Open overdue],"OverdueShare",[Overdue share],
 "OverduePaise",ROUND([Open overdue INR]*100,0),
 "CaseCount",[Case count],"ReconciledShare",COALESCE([Reconciled share],0),
 "DeltaPaise",ROUND([Settlement delta INR]*100,0),"RefundPaise",ROUND([Refund INR]*100,0),
 "DuplicateCount",[Duplicate rows],"RejectedCount",[Rejected rows],"IssueCount",COALESCE([Issue count],0),
 "ExposurePaise",ROUND([Exposure INR]*100,0),"UnallocatedPaise",ROUND([Unallocated INR]*100,0),
 "LossPaise",ROUND([Loss INR]*100,0),"RecoveryPaise",ROUND([Recovered INR]*100,0),
 "OpenCount",COALESCE([Open issues],0),"ResolvedCount",COALESCE([Resolution count],0),
 "RefundFlags",COALESCE([Refund flags],0),"RecoveryRate",[Recovery rate],"AcceptedRate",[Accepted rate],
 "LoadMs",[Load ms],"FailedLoads",[Failed loads],"PipelineSuccess",[Pipeline success])
ORDER BY Batches[batch]
'@)
    if (!$reference.Count) {throw 'No loaded SQL batches to verify'}
    $metrics=@($reference[0].Table.Columns.ColumnName | Where-Object {$_ -ne 'batch'})
    $ratios='SuccessRate','ReconciledShare','RecoveryRate','AcceptedRate','PipelineSuccess','LinkRate','RepeatRate','OverdueShare'
    Assert-ReportValues $actual $reference 'batch' $metrics $ratios
    # Failed attempts may exist without a corresponding successful batch.
    $loads=@(Read-ReportSql @'
SELECT 'all' LoadScope, SuccessfulLoads, FailedLoads,
       CAST(SuccessfulLoads AS float)/NULLIF(SuccessfulLoads+FailedLoads,0) PipelineSuccess
FROM (SELECT COUNT(*) SuccessfulLoads FROM audit.PipelineRuns) committed
CROSS JOIN (SELECT COUNT(*) FailedLoads FROM audit.FailedLoads) failed
'@)
    $pipeline=@(Read-ReportDax $server @'
EVALUATE ROW("LoadScope","all","SuccessfulLoads",[Successful loads],
             "FailedLoads",[Failed loads],"PipelineSuccess",[Pipeline success])
'@)
    $loadMetrics='SuccessfulLoads','FailedLoads','PipelineSuccess'
    Assert-ReportValues $pipeline $loads 'LoadScope' $loadMetrics @('PipelineSuccess')
    # RANGE includes every tied reason in the cumulative numerator, just like the report.
    $reasons=@(Read-ReportSql @'
WITH causes AS (
 SELECT COALESCE(NULLIF(cause,''),REPLACE(category,'_',' ')) reason_group,SUM(exposure) amount
 FROM analytics.Operations GROUP BY COALESCE(NULLIF(cause,''),REPLACE(category,'_',' '))
)
SELECT reason_group,amount ExposurePaise,
 CAST(SUM(amount) OVER(ORDER BY amount DESC RANGE UNBOUNDED PRECEDING) AS float)
 /NULLIF(SUM(amount) OVER(),0) ParetoShare FROM causes
'@)
    $ranked=@(Read-ReportDax $server @'
EVALUATE SUMMARIZECOLUMNS(Issues[reason_group],
 "ExposurePaise",ROUND([Exposure INR]*100,0),"ParetoShare",[Pareto share])
ORDER BY [ExposurePaise] DESC
'@)
    Assert-ReportValues $ranked $reasons 'reason_group' @('ExposurePaise','ParetoShare') @('ParetoShare')
    $out=[ordered]@{
        imports=$imports; batches=$actual; reasons=$ranked; pipeline=$pipeline[0]
        checks=$metrics.Count*$actual.Count+2*$ranked.Count+$loadMetrics.Count
    }
    Write-Output "SQL and DAX agree on $($out.checks) values"
    $totals=Read-ReportSql 'SELECT department, COUNT(*) total, SUM(exposure) exposure FROM gold.ExceptionCases GROUP BY department'
    $out.roles=@()
    foreach ($role in $model.Roles) {
        if($role.Name -notmatch '^Operations - ([A-Za-z]+)$'){ throw 'Unexpected role' }
        $dept=$Matches[1]
        $session=New-Object Microsoft.AnalysisServices.Tabular.Server
        try {
            $session.Connect("$connection;Initial Catalog=$($server.Databases[0].Name);Roles=$($role.Name)")
            $row=Read-ReportDax $session @'
EVALUATE ROW("Team", SELECTEDVALUE(Issues[department]),"Visible",[Issue count],
"Paise",ROUND([Exposure INR]*100,0),"OtherRows",COALESCE(COUNTROWS(Payments)+COUNTROWS('Cases')+
COUNTROWS(BankControl)+COUNTROWS(Refunds)+COUNTROWS(Quality)+COUNTROWS(Failures),0))
'@
            $expected=$totals | Where-Object department -eq $dept
            if ($row.Team -ne $dept -or $row.Visible -ne $expected.total -or $row.Paise -ne $expected.exposure -or $row.OtherRows -ne 0){throw "Role mismatch for $dept"}
            $out.roles+=$row
            Write-Output "$dept verified for $($row.Visible) cases"
        } finally { $session.Disconnect() }
    }
    $out | ConvertTo-Json -Depth 5 | Set-Content artifacts/desktop-checks.json -Encoding UTF8
} finally {
    $sql.Dispose()
    $server.Disconnect()
}
