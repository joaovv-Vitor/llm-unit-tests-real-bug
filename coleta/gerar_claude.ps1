# Gera as 12 suítes do Claude (6 casos x 2 tentativas) com o Claude Code em modo não interativo.
# Uso, dentro desta pasta:  powershell -ExecutionPolicy Bypass -File .\gerar_claude.ps1
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $raiz
# Garante o uso da assinatura (sem chave de API).
Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue

$hashes = @{
  "02" = "17dde20431507cd8da535c2c80a83f1bdc373c4ab8fcff5e8d4770c0cf22abad"
  "03" = "8b046afef2a320fb1dec1d1841b471853febfd6c6d30e74d8760e20e78e78532"
  "05" = "a4e4f88c0c426919c76317d8546d0fe6f419a24ea216e6938750f1f321329dff"
  "07" = "2e5b866b73f61cca277ade4ca7f0ff1907d5e4065dcedc29d3bfaa3c8b732564"
  "08" = "79f89a0324b7945da3b32a02accdd526654d43c753a4a6de04d7fa355440a091"
  "09" = "9b621db54e04edca964295c2e2e47594ac5eeeb2fa58441d7ab17bddfb93b9f1"
}
$argumentos = '-p --model claude-sonnet-5-5 --effort low --tools "" --strict-mcp-config ' +
              '--setting-sources project --disable-slash-commands --no-session-persistence ' +
              '--output-format stream-json --verbose'

& claude --version | Out-File -Encoding utf8 (Join-Path $raiz "versao_claude_code.txt")

foreach ($caso in ($hashes.Keys | Sort-Object)) {
  $prompt = Join-Path $raiz "prompts\$caso.txt"
  $sha = (Get-FileHash -Algorithm SHA256 $prompt).Hash.ToLower()
  if ($sha -ne $hashes[$caso]) { throw "Prompt alterado: $caso" }
  foreach ($tentativa in 1, 2) {
    $pasta = Join-Path $raiz "execucoes\$caso\anthropic\$tentativa"
    $saida = Join-Path $pasta "eventos.jsonl"
    if (Test-Path $saida) { Write-Host "Já existe: $caso/$tentativa"; continue }
    $sessao = Join-Path $env:TEMP ("claude-tqdm-" + [guid]::NewGuid())
    New-Item -ItemType Directory -Force -Path $pasta, $sessao | Out-Null
    $inicio = (Get-Date).ToUniversalTime().ToString("o")
    Write-Host "Gerando caso $caso, tentativa $tentativa..."
    $proc = Start-Process -FilePath "claude" -ArgumentList $argumentos -WorkingDirectory $sessao `
      -RedirectStandardInput $prompt -RedirectStandardOutput $saida `
      -RedirectStandardError (Join-Path $pasta "stderr.txt") -NoNewWindow -Wait -PassThru
    @{ inicio_utc = $inicio; codigo_saida = $proc.ExitCode; prompt_sha256 = $sha } |
      ConvertTo-Json | Out-File -Encoding utf8 (Join-Path $pasta "meta.json")
    Remove-Item -Recurse -Force $sessao -ErrorAction SilentlyContinue
    Write-Host "  código de saída: $($proc.ExitCode)"
  }
}
Write-Host "Concluído. Avise no chat."
