$ErrorActionPreference='Stop'
$bookPath=(Resolve-Path 'excel/Reconcile360_MIS.xlsx').Path
$excel=New-Object -ComObject Excel.Application
try {
    $excel.Visible=$false
    $excel.DisplayAlerts=$false
    $excel.AutomationSecurity=3
    $book=$excel.Workbooks.Open($bookPath,0,$true)
    $excel.CalculateFullRebuild()
    $sheet=$book.Worksheets.Item(1)
    $values=@(4,5,6,7,8,9,13,14 | ForEach-Object {$sheet.Cells.Item($_,2).Value2})
    $values | ConvertTo-Json | Set-Content artifacts/excel-recalc.json
    $values
    $metrics=(Get-Content docs/warehouse_results.json -Raw | ConvertFrom-Json).metrics
    $target=@(($metrics.attempt_paise/100),($metrics.reconciled/$metrics.cases),($metrics.exposure/100),($metrics.unallocated/100),($metrics.loss/100),($metrics.recovered/100))
    for($i=0;$i -lt 6;$i++){if([math]::Abs($values[$i]-$target[$i]) -gt 0.00001){throw 'KPI mismatch'}}
    $team=$book.Worksheets.Item('Department SLA Analysis')
    $sheet.Range('B12').Value2=$team.Range('A5').Value2
    $excel.CalculateFull()
    if([math]::Abs($sheet.Range('B13').Value2-($team.Range('D5').Value2/100)) -gt 0.0001 -or $sheet.Range('B14').Value2 -ne $team.Range('C5').Value2){throw 'Selector mismatch'}
    'Desktop verification passed'
} finally {
    if($book){$book.Close($false)}
    $excel.Quit()
    [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($excel)
}
