[CmdletBinding()]
param(
    [string] $WorkspaceRoot = (Join-Path $PSScriptRoot '..\..')
)

$ErrorActionPreference = 'Stop'
$runner = Join-Path $PSScriptRoot 'tools\windows\Run-Dot4Guest.ps1'
& $runner -Project $PSScriptRoot -WorkspaceRoot $WorkspaceRoot -Suite regression
