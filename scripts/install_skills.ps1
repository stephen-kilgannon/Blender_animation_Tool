# Installs project skills to ~/.claude/skills/ so they are invocable via the Skill tool.
# Run from repo root whenever skills are added or updated.

$src = Join-Path $PSScriptRoot "..\. claude\skills"
$src = Resolve-Path (Join-Path $PSScriptRoot "..\.claude\skills")
$dst = "$env:USERPROFILE\.claude\skills"

New-Item -ItemType Directory -Force $dst | Out-Null

Get-ChildItem $src -Directory | ForEach-Object {
    $target = Join-Path $dst $_.Name
    if (Test-Path $target) { Remove-Item -Recurse -Force $target }
    Copy-Item -Recurse $_.FullName $target
    Write-Host "Installed: $($_.Name)"
}

Write-Host "`nDone. $(Get-ChildItem $src -Directory | Measure-Object | Select-Object -ExpandProperty Count) skills installed to $dst"
