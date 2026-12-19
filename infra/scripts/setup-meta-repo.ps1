<#
.SYNOPSIS
  Turns the workspace root into a meta-repo that tracks each project as a git submodule.

.DESCRIPTION
  1. Commits pending work in every nested repo (apps/api, apps/web, apps/mobile, services/playout-agent).
  2. Registers each of them as a submodule of the root repo, using the repo's own remote when it has one
     and a local relative URL otherwise (change it later with `git submodule set-url`).
  3. Commits the root (docs, infra, packages, apps/desktop and the submodule pointers).

  Nothing is pushed. Run it AFTER fixing folder ownership (see docs/PLANO_IMPLEMENTACAO.md, 0.E):
    takeown /f "<root>" /r /d s
    icacls "<root>" /grant "$env:USERNAME:(OI)(CI)F" /t /q
  Without that, git fails with "unable to write new index file".

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File infra\scripts\setup-meta-repo.ps1
#>
[CmdletBinding()]
param(
    [string]$Message = "chore: Fase 0 (contencao de seguranca) + trabalho pendente"
)

$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
Set-Location $root

$projects = @('apps/api', 'apps/web', 'apps/mobile', 'services/playout-agent')

function Invoke-Git {
    param([string]$Dir, [Parameter(ValueFromRemainingArguments)][string[]]$GitArgs)
    $out = & git -C $Dir @GitArgs
    if ($LASTEXITCODE -ne 0) { throw "git $($GitArgs -join ' ') failed in $Dir (exit $LASTEXITCODE)" }
    $out
}

# Author identity: reuse the one already used in each repo, without touching global config.
$name  = (& git -C 'apps/api' log -1 --format='%an')
$email = (& git -C 'apps/api' log -1 --format='%ae')
$id = @('-c', "user.name=$name", '-c', "user.email=$email")

foreach ($p in $projects) {
    if (-not (Test-Path (Join-Path $p '.git'))) { Write-Warning "$p is not a git repo, skipped"; continue }
    Invoke-Git $p add -A | Out-Null
    if (& git -C $p status --porcelain) {
        & git -C $p @id commit -q -m $Message
        if ($LASTEXITCODE -ne 0) { throw "commit failed in $p" }
        Write-Host "[$p] committed: $(& git -C $p log -1 --format='%h')"
    } else {
        Write-Host "[$p] nothing to commit"
    }
}

foreach ($p in $projects) {
    if (-not (Test-Path (Join-Path $p '.git'))) { continue }
    $already = & git config -f .gitmodules --get "submodule.$p.path" 2>$null
    if ($already) { Write-Host "[$p] already a submodule"; continue }
    $url = & git -C $p remote get-url origin 2>$null
    if (-not $url) { $url = "./$p" }
    & git @id submodule add --force $url $p
    if ($LASTEXITCODE -ne 0) { throw "submodule add failed for $p" }
    Write-Host "[$p] submodule -> $url"
}

& git add -A
& git @id commit -q -m "chore: meta-repo com submodulos (api, web, mobile, playout-agent)"
if ($LASTEXITCODE -ne 0) { throw "root commit failed" }
& git submodule status
Write-Host "`nPronto. Nada foi enviado (push). Ao criar os remotes privados:"
Write-Host "  git -C <projeto> remote add origin <url>; git submodule set-url <projeto> <url>"
