# Test long password registration and login

$baseUrl = "http://localhost:8000"

# Long password (>72 characters)
$longPassword = "ThisIsAVeryLongPasswordThatExceedsSeventyTwoBytesAndShouldStillWorkWithBcryptSha256Implementation"

Write-Host "Testing Registration with Long Password (>72 characters)" -ForegroundColor Cyan
Write-Host "Password length: $($longPassword.Length) characters" -ForegroundColor Yellow

# Test Registration
$registerBody = @{
    first_name = "TestUser"
    last_name = "LongPassword"
    email = "testlong@example.com"
    password = $longPassword
    phone = "+1234567890"
} | ConvertTo-Json

Write-Host "`n1. Testing Registration..." -ForegroundColor Green
try {
    $registerResponse = Invoke-RestMethod -Uri "$baseUrl/auth/register" -Method Post -Body $registerBody -ContentType "application/json"
    Write-Host "✓ Registration successful!" -ForegroundColor Green
    Write-Host "Response: $($registerResponse | ConvertTo-Json)" -ForegroundColor White
} catch {
    Write-Host "✗ Registration failed!" -ForegroundColor Red
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.ErrorDetails.Message) {
        Write-Host "Details: $($_.ErrorDetails.Message)" -ForegroundColor Red
    }
    exit 1
}

# Test Login
$loginBody = @{
    email = "testlong@example.com"
    password = $longPassword
} | ConvertTo-Json

Write-Host "`n2. Testing Login with Long Password..." -ForegroundColor Green
try {
    $loginResponse = Invoke-RestMethod -Uri "$baseUrl/auth/login" -Method Post -Body $loginBody -ContentType "application/json"
    Write-Host "✓ Login successful!" -ForegroundColor Green
    Write-Host "Access Token: $($loginResponse.access_token.Substring(0,50))..." -ForegroundColor White
    Write-Host "Token Type: $($loginResponse.token_type)" -ForegroundColor White
    
    # Test /auth/me with the token
    Write-Host "`n3. Testing /auth/me with Token..." -ForegroundColor Green
    $headers = @{
        "Authorization" = "Bearer $($loginResponse.access_token)"
    }
    $meResponse = Invoke-RestMethod -Uri "$baseUrl/auth/me" -Method Get -Headers $headers
    Write-Host "✓ Token validation successful!" -ForegroundColor Green
    Write-Host "User: $($meResponse.first_name) $($meResponse.last_name) ($($meResponse.email))" -ForegroundColor White
    
} catch {
    Write-Host "✗ Login failed!" -ForegroundColor Red
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.ErrorDetails.Message) {
        Write-Host "Details: $($_.ErrorDetails.Message)" -ForegroundColor Red
    }
    exit 1
}

Write-Host "`n✓ All tests passed! Long passwords (>72 chars) are now supported." -ForegroundColor Green
