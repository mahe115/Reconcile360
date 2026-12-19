# Enrich a freshly generated workbook. Only replace it after a verified save.
$ErrorActionPreference='Stop'
$path=(Resolve-Path excel/Reconcile360_MIS.xlsx).Path
$temp=Join-Path (Split-Path $path) ("MIS-"+[guid]::NewGuid().ToString('N')+".xlsx")
$excel=New-Object -ComObject Excel.Application
try {
    $excel.Visible=$false
    $excel.DisplayAlerts=$false
    $excel.AutomationSecurity=3
    $book=$excel.Workbooks.Open($path,0,$true)
    $sheet=$book.Worksheets.Item('Department SLA Analysis')
    if ($sheet.PivotTables().Count -gt 0) {throw 'Generate a fresh workbook first'}
    $cache=$book.PivotCaches().Create(1,'Exceptions')
    $pivot=$cache.CreatePivotTable($sheet.Range('H4'),'ExposureByCategory')
    $pivot.PivotFields('department').Orientation=1
    $pivot.PivotFields('category').Orientation=1
    $pivot.PivotFields('severity').Orientation=3
    [void]$pivot.AddDataField($pivot.PivotFields('exposure_paise'),'Exposure (paise)',-4157)
    [void]$pivot.RefreshTable()
    $sheet.Columns.Item(8).ColumnWidth=42
    $sheet.Columns.Item(9).ColumnWidth=24
    $total=$pivot.GetPivotData('Exposure (paise)').Value2
    $ref=$book.Worksheets.Item(1).Range('B6').Value2
    if ([math]::Abs($total-100*$ref) -gt 0.01) {throw 'Pivot total mismatch'}
    $book.SaveCopyAs($temp)
    Write-Output "Pivot total $total paise"
} finally {
    if($book){$book.Close($false)}
    $excel.Quit()
    [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($excel)
}
[IO.File]::Replace($temp,$path,($temp+'.original'))
Move-Item -LiteralPath ($temp+'.original') -Destination artifacts/
