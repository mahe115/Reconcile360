$ErrorActionPreference='Stop'
$dir=(Resolve-Path artifacts/tom/lib/net472).Path
foreach ($file in 'Microsoft.AnalysisServices.Core','Microsoft.AnalysisServices.Tabular.Json','Microsoft.AnalysisServices.Tabular') {
    [void][Reflection.Assembly]::LoadFrom((Join-Path $dir "$file.dll"))
}
$json=Get-Content -Raw -Encoding UTF8 powerbi/Reconcile360.SemanticModel/model.bim
$db=[Microsoft.AnalysisServices.Tabular.JsonSerializer]::DeserializeDatabase($json)
$db.Model.Tables.Count
$db.Model.Relationships.Count
[Microsoft.AnalysisServices.Tabular.TmdlSerializer]::SerializeDatabaseToFolder($db,"$PWD\powerbi\TMDL")
$roundtrip=[Microsoft.AnalysisServices.Tabular.TmdlSerializer]::DeserializeDatabaseFromFolder("$PWD\powerbi\TMDL")
if ($roundtrip.Model.Tables.Count -ne $db.Model.Tables.Count -or $roundtrip.Model.Relationships.Count -ne $db.Model.Relationships.Count) {throw 'round trip failed'}
'Model round trip passed'
