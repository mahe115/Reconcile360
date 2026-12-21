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
Get-ChildItem powerbi/TMDL -Recurse -Filter *.tmdl | ForEach-Object {
    $source = [IO.File]::ReadAllText($_.FullName)
    [IO.File]::WriteAllText($_.FullName, $source.TrimEnd() + "`n")
}
$roundtrip=[Microsoft.AnalysisServices.Tabular.TmdlSerializer]::DeserializeDatabaseFromFolder("$PWD\powerbi\TMDL")
if ($roundtrip.Model.Tables.Count -ne $db.Model.Tables.Count -or $roundtrip.Model.Relationships.Count -ne $db.Model.Relationships.Count) {throw 'round trip failed'}
if ($roundtrip.Model.Roles.Count -ne $db.Model.Roles.Count) {throw 'role count changed'}
foreach ($role in $db.Model.Roles) {
    $other=$roundtrip.Model.Roles.Find($role.Name)
    if (!$other -or $other.ModelPermission -ne $role.ModelPermission -or
        $other.TablePermissions.Count -ne $role.TablePermissions.Count) {throw "Role changed for $($role.Name)"}
    foreach ($rule in $role.TablePermissions) {
        $copy=$other.TablePermissions | Where-Object {$_.Table.Name -eq $rule.Table.Name}
        if ($copy.FilterExpression -cne $rule.FilterExpression) {throw "Filter changed for $($role.Name)"}
    }
}
'Model round trip passed'
