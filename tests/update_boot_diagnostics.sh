#!/usr/bin/env bash
# Only fixed messages leave the runner-private preparation logs.
boot_log_context() {
    local log=$1
    if [[ ! -f $log || ! -r $log ]]; then
        printf 'Boot prep context: log unavailable\n'
    elif [[ ! -s $log ]]; then
        printf 'Boot prep context: log empty\n'
    elif ! { tail -c 16384 -- "$log" | tail -n 80 | LC_ALL=C awk '
        function report(message) {
            if (!seen[message]++ && count++ < 24) print "Boot prep context: " message
        }
        match($0, /APT (index update|package download|local install) \((primary|reserve)\):/) {
            report(substr($0, RSTART, RLENGTH - 1))
        }
        # Publish only the source-controlled phase names and bounded exit codes.
        match($0, /APT (primary|reserve) (index update|package download|local install) failed \(exit [0-9][0-9]?[0-9]?\)/) {
            report(substr($0, RSTART, RLENGTH))
        }
        /APT found no mirrorlist host/ { report("APT found no mirrorlist host") }
        /APT ambiguous mirrorlist hosts/ { report("APT found multiple failing mirrorlist hosts") }
        /APT has no confirmed distinct reserve/ { report("APT has no confirmed distinct reserve") }
        /APT (runner|image) mirrorlist rejected/ { report("APT runner mirrorlist rejected") }
        /APT (runner|image) regional mirrorlist unavailable/ { report("APT regional mirrorlist unavailable") }
        /APT image uses the runner regional mirrorlist/ { report("APT image uses regional mirrorlist") }
        /APT switching to reserve/ { report("APT switched to the reserve") }
        /failed to solve/ {
            report("Docker build failed to solve")
            if ($0 ~ /did not complete successfully: exit code: [0-9][0-9]?[0-9]?$/ && match($0, /[0-9]+$/))
                report("Docker build command exit " substr($0, RSTART))
        }
        /[EW]: Failed to fetch|Error: Failed to fetch|Warning: Failed to fetch/ {
            report("APT failed to fetch")
            if (match($0, /403 Forbidden|404 Not Found|429 Too Many Requests|50[024] (Bad Gateway|Gateway Timeout|Internal Server Error)|503 Service Unavailable/))
                report("APT mirror returned HTTP " substr($0, RSTART, RLENGTH))
        }
        /Cannot connect to the Docker daemon/ { report("Docker daemon unavailable") }
        /toomanyrequests|Too Many Requests/ { report("Registry rate limit") }
        /Could not resolve|[Tt]emporary failure resolving|no such host/ { report("DNS resolution failed") }
        /[Cc]onnection (timed out|refused|reset)|i\/o timeout|context deadline exceeded/ { report("Connection failed or timed out") }
        /[Cc]ertificate verification failed|x509:|TLS handshake/ { report("TLS verification or handshake failed") }
        /not signed|invalid signature|NO_PUBKEY|Hash Sum mismatch/ { report("Package signature or checksum failed") }
        /[Nn]o space left on device/ { report("No space left on device") }
        /[Pp]ermission denied|[Oo]peration not permitted/ { report("Permission denied") }
        /[Nn]o such file or directory|cannot stat|not found/ { report("File or command missing") }
        /[Ii]nput\/output error/ { report("Input/output error") }
        /[Uu]nexpected EOF/ { report("Unexpected end of file") }
        /update-initramfs: failed|mkinitramfs failure/ { report("Initramfs generation failed") }
        /dpkg: error|dpkg returned an error code/ { report("Package installation failed") }
        /[Kk]illed|out of memory|OOMKilled/ { report("Process killed or out of memory") }
        END { if (!length(seen)) report("no allowlisted messages in log tail") }
    '; } 2>/dev/null; then
        printf 'Boot prep context: log unavailable\n'
    fi
}

boot_stage() (
    # shellcheck disable=SC2154 # Directory is set by the calling script.
    local stage=$1 description=$2 log=$boot_logs/$1.log status
    shift 2
    printf 'Boot prep start: %s (%s)\n' "$stage" "$description" >&3
    # Invoke unconditionally so Bash errexit also applies inside grouped stages.
    trap 'status=$?; trap - ERR
        printf "Boot prep failed: %s (exit %s)\n" "$stage" "$status" >&3
        boot_log_context "$log" >&3 || :
        exit "$status"' ERR
    "$@" 2>/dev/null >"$log" 2>&1
)
