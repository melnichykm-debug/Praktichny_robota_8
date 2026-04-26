$baseUrl = "http://localhost:5000"

Write-Host "1. Login teacher"
Invoke-RestMethod -Method Post -Uri "$baseUrl/login" -ContentType "application/json" -Body '{"username":"teacher","password":"admin"}'

Write-Host "2. Change grade as teacher"
Invoke-RestMethod -Method Put -Uri "$baseUrl/grades/1" -Headers @{ Authorization = "Bearer teacher-token" } -ContentType "application/json" -Body '{"grade":95}'

Write-Host "3. Unauthorized access attempt: student tries to change grade"
try {
    Invoke-RestMethod -Method Put -Uri "$baseUrl/grades/1" -Headers @{ Authorization = "Bearer student-token" } -ContentType "application/json" -Body '{"grade":70}'
} catch {
    Write-Host $_.Exception.Message
}

Write-Host "4. View audit log"
Invoke-RestMethod -Method Get -Uri "$baseUrl/audit-log" -Headers @{ Authorization = "Bearer teacher-token" }
