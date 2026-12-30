# Optional Windows-only independent check. Requires Python 3.10+ and Microsoft Excel.
# Generates the cases locally. Opens only the twelve matching example hashes in a new hidden instance.
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$targets = @('filtered','manual','cropped','archive','notes','stale','formula','replaced','hidden-approved','duplicate','unapplied','split-quantity')
$proof = Get-Content -LiteralPath (Join-Path $root 'proof\results.json') -Encoding UTF8 -Raw | ConvertFrom-Json
$lab = Join-Path $root ('.excel-check-' + [Guid]::NewGuid().ToString('N'))
$py = if ($env:PYTHON) { $env:PYTHON } else { 'python' }
& $py -E -s -B (Join-Path $root 'samples.py') $lab
if ($LASTEXITCODE -ne 0) {throw 'Fixture generation failed'}
foreach ($case in $targets) {
    $path = Join-Path $lab ($case + '.xlsx')
    $sha = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($sha -cne $proof.$case.record.workbook_sha256) { throw "Unexpected fixture $case" }
}
$excel = New-Object -ComObject Excel.Application
if ($excel.Visible -or $excel.Workbooks.Count -ne 0) { throw 'Expected a new, isolated Excel instance' }
try {
    $excel.DisplayAlerts = $false
    $excel.AutomationSecurity = 3
    $excel.EnableEvents = $false
    $excel.AskToUpdateLinks = $false
    $books = $excel.Workbooks
    Write-Output ("Excel " + $excel.Version)
    foreach ($case in $targets) {
        $path = Join-Path $lab ($case + '.xlsx')
        $book = $books.Open($path,0,$true)
        try {
            if (-not $book.ReadOnly -or $book.HasVBProject) {throw "Unexpected workbook $case"}
            $ws = $book.Worksheets.Item('Dispatch')
            $maxRow = $ws.UsedRange.Rows.Count
            $seen = @()
            $hidden = 0
            $units = 0
            for ($i=2; $i -le $maxRow; $i++) {
                $row = $ws.Rows.Item($i)
                $units += [int]$ws.Cells.Item($i,3).Value2
                if ($row.Hidden) { $hidden++ }
                else {
                    $seen += ('{0}/{1}/{2}' -f $ws.Cells.Item($i,1).Value2,$ws.Cells.Item($i,2).Value2,$ws.Cells.Item($i,3).Value2)
                }
            }
            $expect = $proof.$case.record.result
            if ($maxRow -ne 1+$expect.stored -or $hidden -ne $expect.hidden) {throw "Row mismatch $case"}
            if ($case -in @('filtered','manual','cropped','archive','notes','formula','duplicate')) {
                if (($seen -join ',') -cne 'P-0012/EAST/8,P-0041/EAST/5') {throw "Different visible rows $case"}
            }
            if ($case -in @('filtered','manual') -and $units -ne 44) {throw 'Different stored sum'}
            if ($case -eq 'filtered' -and -not $ws.FilterMode) {throw 'Filter missing'}
            if ($case -eq 'manual' -and $ws.AutoFilterMode) {throw 'Unexpected sheet filter'}
            if ($case -eq 'notes' -and -not $ws.Columns.Item(4).Hidden) {throw 'Column flag missing'}
            if ($case -eq 'formula' -and -not $ws.Range('C3').HasFormula) {throw 'Formula missing'}
            if ($case -eq 'archive' -and $book.Worksheets.Item('Prior').Visible -eq -1) {throw 'Archive visible'}
            Write-Output ("{0,-17} {1} stored / {2} hidden / {3} units" -f $case,($maxRow-1),$hidden,$units)
        } finally { $book.Close($false) }
    }
    Write-Output 'All fixture checks passed.'
} finally {
    $excel.Quit()
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($excel)
}
# Keep fixtures for manual review. No source or other workbook is saved by Excel.
Write-Output ('Generated fixture folder: ' + [IO.Path]::GetFileName($lab))
