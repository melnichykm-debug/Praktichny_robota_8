$ProjectName = "lab8-audit-logging"
$ZipName = "lab8-audit-logging.zip"

if (Test-Path $ZipName) {
    Remove-Item $ZipName -Force
}

Compress-Archive -Path "$ProjectName\*" -DestinationPath $ZipName -Force
Write-Host "Archive created: $ZipName"
