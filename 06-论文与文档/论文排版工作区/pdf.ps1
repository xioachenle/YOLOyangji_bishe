param([string]$name="trial")
$ErrorActionPreference="Stop"
$src=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot ($name+".docx"))).Path
$out=[IO.Path]::ChangeExtension($src,"pdf")
$wps=New-Object -ComObject KWPS.Application
$own=($wps.Documents.Count -eq 0)
try {
 if($own){$wps.Visible=$false; $wps.DisplayAlerts=0}
 $doc=$wps.Documents.Open($src,$false,$true)
 try {
 $doc.Repaginate()
 $doc.ExportAsFixedFormat($out,17)
 Get-Item $out |Select-Object Name,Length
 } finally {$doc.Close(0)}
} finally {if($own -and $wps.Documents.Count -eq 0){$wps.Quit()}}
