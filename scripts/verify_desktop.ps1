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
    $table=New-Object System.Data.DataTable
    $reader=$cmd.ExecuteReader()
    try { $table.Load($reader) } finally { $reader.Close(); $cmd.Dispose() }
    $table.Rows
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
    $sql.Open()
    $reference=Read-ReportSql @'
SELECT r.batch,
 (SELECT COUNT(*) FROM analytics.Payments p WHERE p.batch=r.batch) attempts,
 (SELECT SUM(amount) FROM analytics.Payments p WHERE p.batch=r.batch) attempted,
 (SELECT SUM(matched) FROM analytics.Payments p WHERE p.batch=r.batch) linked,
 (SELECT COUNT(*) FROM gold.FactReconciliation d WHERE d.batch=r.batch) cases,
 (SELECT COUNT(*) FROM gold.FactReconciliation d WHERE d.batch=r.batch AND outcome='RECONCILED') reconciled,
 (SELECT SUM(ABS(delta)) FROM analytics.SettlementControl b WHERE b.batch=r.batch) bankdelta,
 (SELECT SUM(amount) FROM analytics.Refunds f WHERE f.batch=r.batch) refunds,
 (SELECT SUM(repeats) FROM audit.DataQualityResults q WHERE q.batch=r.batch) duplicates,
 (SELECT SUM(rejected) FROM audit.DataQualityResults q WHERE q.batch=r.batch) rejected,
 COUNT(*) issues, SUM(c.exposure) exposure,SUM(c.unallocated) unallocated,
 SUM(c.loss) loss,SUM(c.recovered) recovered,COUNT(*)-COUNT(c.resolved) unresolved
 FROM audit.PipelineRuns r JOIN gold.ExceptionCases c ON c.batch=r.batch GROUP BY r.batch ORDER BY r.batch
'@
    $actual=@(Read-ReportDax $server @'
EVALUATE SUMMARIZECOLUMNS(Batches[batch],
 "AttemptCount",[Attempts],"AttemptPaise",ROUND([Attempted INR]*100,0),"LinkedCount",[Linked],
 "CaseCount",[Case count],"ReconciledCount",ROUND([Reconciled share]*[Case count],0),
 "DeltaPaise",ROUND([Settlement delta INR]*100,0),"RefundPaise",ROUND([Refund INR]*100,0),
 "DuplicateCount",[Duplicate rows],"RejectedCount",[Rejected rows],"IssueCount",[Issue count],
 "ExposurePaise",ROUND([Exposure INR]*100,0),"UnallocatedPaise",ROUND([Unallocated INR]*100,0),
 "LossPaise",ROUND([Loss INR]*100,0),"RecoveryPaise",ROUND([Recovered INR]*100,0),"OpenCount",[Open issues])
ORDER BY Batches[batch]
'@)
    $map=@{AttemptCount='attempts';AttemptPaise='attempted';LinkedCount='linked';CaseCount='cases';ReconciledCount='reconciled';DeltaPaise='bankdelta';RefundPaise='refunds';DuplicateCount='duplicates';RejectedCount='rejected';IssueCount='issues';ExposurePaise='exposure';UnallocatedPaise='unallocated';LossPaise='loss';RecoveryPaise='recovered';OpenCount='unresolved'}
    if(!$actual.Count -or $actual.Count -ne $reference.Count){throw 'Batch count mismatch'}
    foreach($r in $actual){
        $expected=@($reference | Where-Object batch -eq $r.batch)
        if($expected.Count -ne 1){throw "Unknown batch $($r.batch)"}
        foreach($k in $map.Keys){
            if ($null -eq $r.$k -or [decimal]$r.$k -ne [decimal]$expected[0][$map[$k]]) {throw "Mismatch $($r.batch) $k"}
        }
    }
    $out=[ordered]@{imports=$imports;batches=$actual;checks=$map.Count*$actual.Count}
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
