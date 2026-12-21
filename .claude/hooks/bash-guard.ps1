# PreToolUse hook for Bash and PowerShell. Windows PowerShell 5.1 compatible. Fails closed.
# Keep this file ASCII (PowerShell 5.1 reads it as ANSI).
#  - No -Role (settings.json, every call):
#      * Publishing (git push, git remote add, gh pr create) is allowed ONLY for the repository in
#        .claude/publish.json, only after the active run has the 'final' gate approved and publish_authorized
#        true in state.json, never with force/delete/--all/tags, and never chained with other commands.
#      * Git config writes and reading .env* files are blocked.
#  - -Role review (sdlc-code-review): allow only read-only git inspection commands.
#  - -Role verify (sdlc-verification): block commands that modify files, Git state, or dependencies (best effort).
#  - -Role nopublish (sdlc-implementation, sdlc-pr): no publishing commands at all.
param([string]$Role = '')

function Deny([string]$reason) {
    $out = @{
        hookSpecificOutput = @{
            hookEventName            = 'PreToolUse'
            permissionDecision       = 'deny'
            permissionDecisionReason = $reason
        }
    }
    Write-Output ($out | ConvertTo-Json -Depth 5 -Compress)
    exit 0
}

# "git" followed by optional global options (-c k=v, -C dir, --flag) and a space.
$git = '(?i)\bgit(\s+(-[cC]\s+\S+|--[\w-]+(=\S+)?))*\s+'

function Normalize-Url([string]$u) {
    return (($u.Trim().TrimEnd('/')) -replace '\.git$', '').ToLowerInvariant()
}

function Get-GitExe {
    $c = Get-Command git -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    foreach ($p in @("$env:ProgramFiles\Git\cmd\git.exe", "${env:ProgramFiles(x86)}\Git\cmd\git.exe")) {
        if (Test-Path -LiteralPath $p) { return $p }
    }
    return $null
}

# Returns a problem description, or $null when the active run may publish. $script:Story gets the story id.
function Get-PublishGateProblem([string]$root) {
    $active = Join-Path $root 'workflow-runs\.active'
    if (-not (Test-Path -LiteralPath $active)) { return 'no active SDLC run' }
    $runId = (Get-Content -LiteralPath $active -Raw).Trim()
    if ($runId -notmatch '^[A-Za-z0-9_-]+$') { return 'invalid run id' }
    $sp = Join-Path $root "workflow-runs\$runId\state.json"
    if (-not (Test-Path -LiteralPath $sp)) { return 'missing state.json' }
    $st = Get-Content -LiteralPath $sp -Raw | ConvertFrom-Json
    if ($st.approvals.final -ne $true) { return "gate 'final' is not approved" }
    if ($st.publish_authorized -ne $true) { return 'publishing was not authorized at the final gate' }
    $script:Story = ([string]$st.story_id).ToLowerInvariant()
    return $null
}

try {
    $in = [Console]::In.ReadToEnd() | ConvertFrom-Json
    if ($in.tool_name -ne 'Bash' -and $in.tool_name -ne 'PowerShell') { exit 0 }
    $cmd = [string]$in.tool_input.command
    $root = $env:CLAUDE_PROJECT_DIR
    if (-not $root) { $root = $in.cwd }

    # ---- Publishing rules ---------------------------------------------------
    $isPush   = $cmd -match ($git + 'push\b')
    $isRemote = $cmd -match ($git + 'remote\s+(add|set-url|set-head|rename|remove|rm|prune|update)\b')
    # Looking gh up (which gh, Get-Command gh) is not running it.
    $ghCmd    = $cmd -replace '(?i)\b(which|where(\.exe)?|type|command\s+-v|Get-Command(\s+-Name)?)\s+gh(\.exe)?(?=\s|$|[;&|)])', ''
    $isGh     = $ghCmd -match '(?i)(^|[;&|(\s])gh(\.exe)?(\s|$)'

    if ($isPush -or $isRemote -or $isGh) {
        if ($Role -ne '') {
            Deny "Blocked for this agent: publishing commands (git push, git remote changes, gh) are run only by the orchestrator."
        }
        $readOnlyGh = $cmd -match '(?i)^\s*gh(\.exe)?\s+(--version|auth\s+status|pr\s+(view|list|status|checks)\b[^;&|`$<>]*)\s*$'
        if (-not $readOnlyGh) {
            $cfgPath = Join-Path $root '.claude\publish.json'
            if (-not (Test-Path -LiteralPath $cfgPath)) {
                Deny "Blocked: publishing is not configured (.claude/publish.json is missing)."
            }
            $cfg = Get-Content -LiteralPath $cfgPath -Raw | ConvertFrom-Json
            $problem = Get-PublishGateProblem $root
            if ($problem) {
                Deny "Blocked: publishing needs the user's approval at the final gate in an active run ($problem)."
            }
            if ($cmd -match '[;&|`]' -or $cmd -match '\$\(') {
                Deny "Blocked: run each publishing command on its own, without chaining, pipes, or substitutions."
            }
            $slug = [regex]::Escape([string]$cfg.repo_slug)
            $base = [regex]::Escape([string]$cfg.base_branch)

            if ($isPush) {
                $re = '^\s*git\s+push(\s+(-u|--set-upstream))?\s+origin\s+story/' + [regex]::Escape($script:Story) + '-[a-z0-9._/-]+\s*$'
                if ($cmd -cnotmatch $re) {
                    Deny "Blocked: only 'git push [-u] origin story/$($script:Story)-<slug>' is allowed. Force, delete, --all, tags, refspecs, the base branch and other remotes are not."
                }
                $gx = Get-GitExe
                if (-not $gx) { Deny "Blocked: cannot find git to verify the origin remote." }
                $origin = [string](& $gx -C $root remote get-url origin 2>$null)
                if (-not $origin -or (Normalize-Url $origin) -ne (Normalize-Url ([string]$cfg.repo_url))) {
                    Deny "Blocked: remote 'origin' is missing or does not point at $($cfg.repo_slug)."
                }
            }
            elseif ($isRemote) {
                if ($cmd -notmatch '^\s*git\s+remote\s+add\s+origin\s+(\S+)\s*$' -or (Normalize-Url $Matches[1]) -ne (Normalize-Url ([string]$cfg.repo_url))) {
                    Deny "Blocked: only 'git remote add origin $($cfg.repo_url)' is allowed."
                }
            }
            else {
                $isCreate = ($cmd -match '(?i)^\s*gh(\.exe)?\s+pr\s+create\b') -and
                            ($cmd -match ('(?i)--repo\s+' + $slug + '(\s|$)')) -and
                            ($cmd -cmatch ('--base\s+' + $base + '(\s|$)'))
                if (-not $isCreate) {
                    Deny "Blocked: gh is limited to 'gh auth status', 'gh pr view|list|status|checks' and 'gh pr create --repo $($cfg.repo_slug) --base $($cfg.base_branch) ...'."
                }
            }
        }
    }

    # ---- Other global rules -------------------------------------------------
    if ($cmd -match ($git + 'config\b(?<args>[^;&|]*)')) {
        $tokens = @($Matches['args'] -split '\s+' | Where-Object { $_ })
        $writeFlag = @($tokens | Where-Object { $_ -match '^(--(global|system|local|worktree|file|add|unset|unset-all|replace-all|edit|rename-section|remove-section)|-e|-f)$' }).Count -gt 0
        $positional = @($tokens | Where-Object { $_ -notmatch '^-' }).Count
        if ($writeFlag -or $positional -ge 2) {
            Deny "Blocked: Git config must not be changed. Reading values (git config user.name) is allowed."
        }
    }
    if ($cmd -match '(?i)(^|[\s/\\"''=<])\.env(\.[\w.-]+)?(?=$|[\s"'';|&>])') {
        Deny "Blocked: .env* files may contain secrets and must not be accessed."
    }

    # ---- Role: sdlc-code-review ---------------------------------------------
    if ($Role -eq 'review') {
        if ($cmd -match '[;&|<>`]' -or $cmd -match '\$\(' -or $cmd -match '--output') {
            Deny "Blocked for code review: use a single read-only git command without pipes, redirects, or chaining. Use Read and Grep for files."
        }
        if ($cmd -notmatch '(?i)^\s*git(\s+--no-pager)?\s+(status|diff|log|show|ls-files|rev-parse|blame|diff-tree|cat-file|describe|shortlog|branch\s+(--show-current|--list|-v|-vv|-a))(\s|$)') {
            Deny "Blocked for code review: only read-only git inspection (status, diff, log, show, ls-files, rev-parse, blame) is allowed."
        }
    }

    # ---- Role: sdlc-verification --------------------------------------------
    if ($Role -eq 'verify') {
        $clean = $cmd -replace '2>&1', '' -replace '&>\s*/dev/null', '' -replace '2?>\s*/dev/null', '' -replace '2?>\s*NUL\b', ''
        if ($clean -match '>') {
            Deny "Blocked for verification: output redirection to files is not allowed."
        }
        $mutating = @(
            @{ N = 'file delete/move/copy/create'; P = '(?i)(^|[;&|(\s])(rm|rmdir|del|erase|mv|move|cp|copy|touch|mkdir|ln|tee|truncate|chmod|chown|dd)(\.exe)?(\s|$)' },
            @{ N = 'in-place edit';                P = '(?i)\bsed\s+(-\w*i|--in-place)' },
            @{ N = 'Git state change';             P = ($git + '(add|commit|checkout|switch|reset|restore|clean|stash|merge|rebase|cherry-pick|revert|apply|am|mv|rm|tag|init|clone|pull|fetch|worktree|submodule|gc|prune|branch\s+-[dDmMcC])\b') },
            @{ N = 'dependency install';           P = '(?i)\b(npm|yarn|pnpm|bun)\s+(install|i|add|ci|update|upgrade|uninstall|remove|link)\b|\bpip3?\s+(install|uninstall)\b|\b(winget|choco|scoop|apt|apt-get|brew)\s' },
            @{ N = 'file cmdlet';                  P = '(?i)\b(Set|Add|Clear)-Content\b|\b(Out-File|Remove-Item|Move-Item|Copy-Item|New-Item|Rename-Item)\b' }
        )
        foreach ($m in $mutating) {
            if ($cmd -match $m.P) {
                Deny "Blocked for verification (read-only role): $($m.N). Run checks only; do not modify files, Git state, or dependencies."
            }
        }
        # Downloads are blocked, except calling the app on localhost. A nested shell is allowed only to run
        # the project scripts (scripts/build.ps1, run.ps1, test-e2e.ps1), mvnw, or a call to localhost.
        $localCall = $false
        if ($cmd -match '(?i)(^|[;&|(\s])(curl|wget|iwr|irm)(\.exe)?(\s|$)|Invoke-(WebRequest|RestMethod)') {
            $urls = @([regex]::Matches($cmd, '(?i)https?://[^\s"''<>]+') | ForEach-Object { $_.Value })
            $remote = @($urls | Where-Object { $_ -notmatch '(?i)^https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?(/|$)' })
            if ($urls.Count -eq 0 -or $remote.Count -gt 0) {
                Deny "Blocked for verification: downloads are not allowed. Calling the app on localhost is."
            }
            $localCall = $true
        }
        $nested = $cmd -match '(?i)(^|[;&|(\s])(powershell|pwsh|cmd)(\.exe)?(\s|$)'
        $projectRun = $cmd -match '(?i)scripts[/\\](build|run|test-e2e)\.ps1|\bmvnw(\.cmd)?\b'
        if ($nested -and -not ($projectRun -or $localCall)) {
            Deny "Blocked for verification: a nested shell is allowed only to run the project scripts (scripts/build.ps1, run.ps1, test-e2e.ps1), mvnw, or a call to the app on localhost."
        }
    }
    exit 0
}
catch {
    Deny "bash-guard error (failing closed): $($_.Exception.Message)"
}
