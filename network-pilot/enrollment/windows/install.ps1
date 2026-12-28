<#
.SYNOPSIS
  Enrolamiento de un nodo Windows en la red privada Axis–ComercIA como
  "headless client device" del Cloudflare One Client (service token + mdm.xml).

.DESCRIPTION
  Ejecutar en PowerShell como administrador, en una consola interactiva.
  La frase de seis palabras la pide client\axis_enroll.py con entrada oculta;
  nunca va en parámetros, variables, archivos ni salida.

  Códigos de salida: 0 OK, 2 uso, 3 broker, 4 local, 10 BLOCKED (falta dependencia externa).

.EXAMPLE
  .\install.ps1 -EnvFile ..\enrollment.env -BrokerUrl https://<broker> -PeerMeshIp <IP-del-otro-nodo>
#>
[CmdletBinding()]
param(
  [string]$EnvFile,
  [string]$EnrollmentId,
  [string]$BrokerUrl,
  [string]$Team,
  [string]$Alias,
  [string]$Role,
  [ValidateRange(0, 1440)][int]$AutoConnect = 1,
  [ValidateRange(1, 65535)][int]$HealthPort = 8000,
  # Instalador oficial descargado de la página de descargas de Cloudflare One.
  # Sin él se usa winget (Cloudflare.Warp).
  [string]$MsiPath,
  # Mesh IP del otro nodo piloto: solo para la regla de firewall local. No se reporta.
  [string]$PeerMeshIp,
  # Contrato v2: archivo numerado 1:valor … 6:valor con ACL solo de Administradores
  # y SYSTEM. Se borra al consumir el enrolamiento salvo -KeepPhraseFile.
  [string]$PhraseFile,
  # CA privada que firmó el certificado del broker (PEM).
  [string]$BrokerCa,
  # Llave de Cloudflare Access de la URL del broker (archivo con ACL de administrador).
  [string]$AccessFile,
  [switch]$KeepPhraseFile,
  [switch]$SkipInstall
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ClientPy  = Join-Path (Split-Path -Parent $ScriptDir) 'client\axis_enroll.py'
$Requirements = Join-Path (Split-Path -Parent $ScriptDir) 'client\requirements.txt'
$MdmPath   = 'C:\ProgramData\Cloudflare\mdm.xml'
$WorkDir   = 'C:\ProgramData\AxisEnroll'
$StageDir  = "$WorkDir\stage"
$Venv      = "$WorkDir\venv"
$VenvPy    = "$Venv\Scripts\python.exe"
$WarpCli   = 'C:\Program Files\Cloudflare\Cloudflare WARP\warp-cli.exe'
$FwRule    = 'AxisHealthFromPeer'
$script:CredentialsWritten = $false

function Write-EnrollLog([string]$Message) { [Console]::Error.WriteLine("[axis-enroll] $Message") }
function Exit-Enroll([int]$Code, [string]$Message) { Write-EnrollLog "ERROR: $Message"; exit $Code }

function Read-EnvFile([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) { Exit-Enroll 2 "no existe $Path" }
  foreach ($line in Get-Content -LiteralPath $Path) {
    if ($line -match '^\s*(#|$)') { continue }
    $key, $value = $line -split '=', 2
    $value = "$value".Trim('"')
    switch ($key) {
      'AXIS_ENROLLMENT_ID' { if (-not $script:EnrollmentId) { $script:EnrollmentId = $value } }
      'AXIS_BROKER_URL'    { if (-not $script:BrokerUrl)    { $script:BrokerUrl = $value } }
      'AXIS_TEAM'          { if (-not $script:Team)         { $script:Team = $value } }
      'AXIS_NODE_ALIAS'    { if (-not $script:Alias)        { $script:Alias = $value } }
      'AXIS_NODE_ROLE'     { if (-not $script:Role)         { $script:Role = $value } }
      'AXIS_AUTO_CONNECT'  { $script:AutoConnect = [int]$value }
      'AXIS_HEALTH_PORT'   { $script:HealthPort = [int]$value }
      'AXIS_BROKER_CA'     { if (-not $script:BrokerCa) { $script:BrokerCa = $value } }
      'AXIS_ACCESS_FILE'   { if (-not $script:AccessFile) { $script:AccessFile = $value } }
      default { Exit-Enroll 2 "clave no admitida en ${Path}: $key (el archivo no lleva secretos)" }
    }
  }
}

function Protect-Path([string]$Path) {
  # Solo Administradores (S-1-5-32-544) y SYSTEM (S-1-5-18), sin herencia.
  & icacls.exe $Path /inheritance:r /grant:r '*S-1-5-32-544:(OI)(CI)F' '*S-1-5-18:(OI)(CI)F' | Out-Null
  if ($LASTEXITCODE -ne 0) { Exit-Enroll 4 "no se pudo proteger $Path" }
}

function Test-PhraseFileAcl([string]$Path) {
  # Rechaza el archivo si alguien fuera de Administradores, SYSTEM o el dueño puede leerlo.
  $open = @('S-1-1-0', 'S-1-5-11', 'S-1-5-32-545')   # Everyone, Authenticated Users, Users
  foreach ($rule in (Get-Acl -LiteralPath $Path).Access) {
    $sid = try { $rule.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value } catch { '' }
    if ($rule.AccessControlType -eq 'Allow' -and $open -contains $sid) { return $false }
  }
  return $true
}

function Invoke-Helper([string[]]$HelperArgs) {
  & $VenvPy -I $ClientPy @HelperArgs | Out-Null
  return $LASTEXITCODE
}

function Invoke-CredentialStrip {
  $code = Invoke-Helper @('strip-credentials', '--mdm-path', $MdmPath, '--team', $Team,
                          '--auto-connect', "$AutoConnect", '--tmp-dir', $StageDir)
  if ($code -ne 0) { Exit-Enroll 4 'no se pudieron retirar las credenciales del mdm.xml' }
  $script:CredentialsWritten = $false
}

function Install-Client {
  if ($SkipInstall) { Write-EnrollLog 'se omite la instalación del cliente'; return }
  if ($MsiPath) {
    $sig = Get-AuthenticodeSignature -LiteralPath $MsiPath
    if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Cloudflare') {
      Exit-Enroll 4 'el MSI no tiene una firma válida de Cloudflare'
    }
    $p = Start-Process msiexec.exe -Wait -PassThru -ArgumentList @('/i', "`"$MsiPath`"", '/qn', "ORGANIZATION=$Team")
    if ($p.ExitCode -ne 0) { Exit-Enroll 4 "msiexec terminó con $($p.ExitCode)" }
  } else {
    & winget.exe install --id Cloudflare.Warp -e --silent --accept-package-agreements --accept-source-agreements | Out-Null
    if ($LASTEXITCODE -ne 0 -and -not (Test-Path -LiteralPath $WarpCli)) { Exit-Enroll 4 'winget no pudo instalar Cloudflare.Warp' }
  }
}

function Install-Helper {
  New-Item -ItemType Directory -Force -Path $StageDir | Out-Null
  Protect-Path $WorkDir
  if (-not (Test-Path -LiteralPath $VenvPy)) {
    & py.exe -3 -m venv $Venv
    if ($LASTEXITCODE -ne 0) { Exit-Enroll 4 'falta Python 3 (py.exe) para crear el entorno' }
  }
  & $VenvPy -m pip install -q --disable-pip-version-check --require-hashes -r $Requirements
  if ($LASTEXITCODE -ne 0) { Exit-Enroll 4 'pip no pudo instalar client\requirements.txt' }
}

function Test-Connected {
  for ($i = 0; $i -lt 30; $i++) {
    $status = (& $WarpCli --accept-tos status 2>$null) -join "`n"
    & $WarpCli --accept-tos registration show 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0 -and $status -match 'Connected') { return $true }
    Start-Sleep -Seconds 2
  }
  return $false
}

function Get-MeshIp {
  # Solo para uso local. Nunca se imprime ni se reporta.
  foreach ($a in Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue) {
    $b = [System.Net.IPAddress]::Parse($a.IPAddress).GetAddressBytes()
    if ($b[0] -eq 100 -and ($b[1] -band 0xF0) -eq 0x60) { return $a.IPAddress }
  }
  return $null
}

function Get-Check([string]$Ip, [string]$Path) {
  try {
    $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 -Uri "http://${Ip}:$HealthPort$Path"
    $code = [int]$r.StatusCode; $body = [string]$r.Content
  } catch {
    $code = 0; $body = ''
  }
  $sha = [System.Security.Cryptography.SHA256]::Create()
  $hex = -join ($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($body)) | ForEach-Object { $_.ToString('x2') })
  return [ordered]@{ path = $Path; http = "$code"; payload_sha256 = $hex }
}

# --- principal ---------------------------------------------------------------
if ($EnvFile) { Read-EnvFile $EnvFile }
if (-not $EnrollmentId) { Exit-Enroll 2 'falta -EnrollmentId' }
if (-not ($Team -and $Alias -and $Role)) { Exit-Enroll 2 'faltan -Team, -Alias o -Role' }
if (-not $BrokerUrl) { Exit-Enroll 10 'BLOCKED: no hay URL del broker Axis Enrollment (servicio pendiente; no se inventa)' }
$principal = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { Exit-Enroll 4 'ejecuta PowerShell como administrador' }
if ($PhraseFile) {
  if (-not (Test-Path -LiteralPath $PhraseFile -PathType Leaf)) { Exit-Enroll 2 'no existe el archivo de la frase' }
  if (-not (Test-PhraseFileAcl $PhraseFile)) {
    Exit-Enroll 2 'el archivo de la frase es legible por Everyone/Users: muévelo fuera del escritorio y aplica icacls (ver README)'
  }
} elseif ([Console]::IsInputRedirected) { Exit-Enroll 2 'se necesita una consola interactiva para la frase' }

try {
  Write-EnrollLog '1/7 cliente Cloudflare One'; Install-Client
  Write-EnrollLog '2/7 cliente de enrolamiento'; Install-Helper

  Write-EnrollLog '3/7 reto con el broker y mdm.xml temporal'
  $script:CredentialsWritten = $true
  $phraseArgs = @()
  if ($PhraseFile) { $phraseArgs = @('--phrase-file', $PhraseFile) }
  if ($BrokerCa) { $phraseArgs += @('--ca-file', $BrokerCa) }
  if ($AccessFile) {
    if (-not (Test-PhraseFileAcl $AccessFile)) { Exit-Enroll 2 'el archivo de Access es legible por Everyone/Users: aplica icacls (ver README)' }
    $phraseArgs += @('--access-file', $AccessFile)
  }
  & $VenvPy -I $ClientPy enroll --mdm-path $MdmPath --team $Team --auto-connect "$AutoConnect" `
      --enrollment-id $EnrollmentId --broker-url $BrokerUrl --tmp-dir $StageDir @phraseArgs | Out-Null
  $code = $LASTEXITCODE
  if ($code -ne 0) { Exit-Enroll $code 'el enrolamiento con el broker falló' }
  # La frase ya quedó consumida en el broker: el archivo no sirve más.
  if ($PhraseFile -and -not $KeepPhraseFile) {
    Remove-Item -LiteralPath $PhraseFile -Force
    Write-EnrollLog 'archivo de la frase borrado (consumida)'
  }
  Protect-Path $MdmPath

  Write-EnrollLog '4/7 registro y conexión'
  Restart-Service -Name CloudflareWARP
  if (-not (Test-Connected)) { Exit-Enroll 4 'el cliente no quedó registrado y conectado en 60 s' }

  Write-EnrollLog '5/7 se retiran las credenciales temporales'
  Invoke-CredentialStrip
  Protect-Path $MdmPath
  Start-Sleep -Seconds 10
  if (-not (Test-Connected)) { Exit-Enroll 10 'BLOCKED: el registro se perdió al quitar las credenciales (ver README, R1)' }

  Write-EnrollLog '6/7 firewall: TCP del piloto solo desde el otro nodo'
  Get-NetFirewallRule -Name $FwRule -ErrorAction SilentlyContinue | Remove-NetFirewallRule
  if ($PeerMeshIp) {
    New-NetFirewallRule -Name $FwRule -DisplayName "Axis health $HealthPort desde el par" -Direction Inbound `
      -Protocol TCP -LocalPort $HealthPort -RemoteAddress $PeerMeshIp -Action Allow -Profile Any | Out-Null
  } else {
    Write-EnrollLog 'sin -PeerMeshIp: no se crea la regla de entrada (el otro nodo no podrá consultar /peer/health)'
  }

  Write-EnrollLog '7/7 health del piloto'
  $ip = Get-MeshIp
  $state = 'ENROLLED'
  if ($ip) {
    $checks = @((Get-Check $ip '/health/ready'), (Get-Check $ip '/peer/health'))
  } else {
    $state = 'ENROLLED_NO_MESH_IP'; $checks = @()
  }
  [ordered]@{
    schema = 'axis-comercia.enrollment-report/v1'; enrollment_id = $EnrollmentId
    node_id = $Alias; role = $Role; state = $state; checks = $checks
  } | ConvertTo-Json -Compress -Depth 4
}
finally {
  # Si algo falló después de escribir las credenciales, se quitan igual.
  if ($script:CredentialsWritten -and (Test-Path -LiteralPath $MdmPath) -and
      (Select-String -LiteralPath $MdmPath -Pattern 'auth_client_secret' -Quiet)) {
    Invoke-Helper @('strip-credentials', '--mdm-path', $MdmPath, '--team', $Team,
                    '--auto-connect', "$AutoConnect", '--tmp-dir', $StageDir) | Out-Null
    Write-EnrollLog 'credenciales temporales retiradas del mdm.xml'
  }
}
