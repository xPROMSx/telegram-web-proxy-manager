#!/usr/bin/env bash
# CI only. Bound network phases before dpkg can change the installed system.
set -euo pipefail
export LC_ALL=C

work=$(mktemp -d "${TMPDIR:-/tmp}/twpm-apt.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
chmod 0755 "$work"
source_dir=${CI_APT_SOURCEPARTS:-/etc/apt/sources.list.d}
if [[ ${1:-} == --image ]]; then
    shift
    mkdir "$work/image-sources"
    cp -r "$source_dir/." "$work/image-sources/"
    source_dir=$work/image-sources
    sed -i 's|^URIs: http://|URIs: https://|' "$source_dir/ubuntu.sources"
    export DEBIAN_FRONTEND=noninteractive
    set -- apt-get -o "Dir::Etc::sourceparts=$source_dir" \
        -o Acquire::https::CaInfo=/run/secrets/system-ca.pem -- --no-install-recommends "$@"
fi

apt=()
while [[ $1 != -- ]]; do
    apt+=("$1")
    shift
done
shift
network=(-o Acquire::Retries=1 -o Acquire::http::Timeout=15 -o Acquire::https::Timeout=15)
log=$work/apt.log

filter_mirrors() {
    local original=$1 filtered=$2 failed_host
    # Require one identifiable failing host from the configured list. APT
    # reports the actual HTTP URI even when the source uses mirror+file.
    failed_host=$(awk -v status="$phase_status" '
        function host(uri) { sub(/^https?:\/\//, "", uri); sub(/\/.*/, "", uri); return uri }
        FNR == NR {
            if ($1 ~ /^https?:\/\//) listed[host($1)] = 1
            next
        }
        /^E: Failed to fetch / || (status == 124 && /^(Get|Ign|Err):/) {
            for (i = 1; i <= NF; i++)
                if ($i ~ /^https?:\/\// && listed[host($i)]) observed[host($i)] = 1
        }
        END {
            for (name in observed) { selected = name; count++ }
            if (count != 1) exit 1
            print selected
        }
    ' "$original" "$log") || return
    awk -v failed="$failed_host" '
        {
            uri = $1
            sub(/^https?:\/\//, "", uri)
            sub(/\/.*/, "", uri)
            if ($1 ~ /^https?:\/\// && uri == failed) next
            if ($1 ~ /^https?:\/\//) remaining = 1
            print
        }
        END { if (!remaining) exit 1 }
    ' "$original" > "$filtered" || return
    printf 'APT reserve excludes mirrorlist host %s\n' "$failed_host" >&2
}

prepare_reserve() {
    local sources=$work/reserve/sources mirror original
    [[ -f $source_dir/ubuntu.sources ]] || return 1
    mkdir -p "$sources" && cp -r "$source_dir/." "$sources/" || return
    mirror=$(awk '/^URIs: mirror\+file:/ { print $2 }' "$source_dir/ubuntu.sources" | sort -u)
    if [[ -n $mirror ]]; then
        original=${mirror#mirror+file:}
        [[ $original == /* && $original != *$'\n'* && -r $original ]] || return 1
        filter_mirrors "$original" "$work/reserve/mirrors.txt" || return
    fi
    # Replace only the URI in the Ubuntu deb822 stanzas. Keep the suites,
    # components and Ubuntu archive keyring, and leave other sources alone.
    awk -v mirror="$mirror" -v filtered="mirror+file:$work/reserve/mirrors.txt" '
        BEGIN { RS=""; ORS="\n\n" }
        !/(^|\n)URIs:/ { print; next }
        {
            if (!match($0, /(^|\n)Suites:[^\n]+/)) exit 2
            suites = substr($0, RSTART, RLENGTH)
            sub(/^\n?Suites:[ \t]+/, "", suites)
            count = split(suites, names, /[ \t]+/)
            for (i = 1; i <= count; i++) {
                suite = names[i]
                if (suite == "") continue
                content = $0
                host = suite ~ /-security$/ ? "security" : "archive"
                uri = "URIs: https://" host ".ubuntu.com/ubuntu/"
                match(content, /(^|\n)URIs:[^\n]+/)
                old = substr(content, RSTART, RLENGTH)
                sub(/^\n/, "", old)
                if (old ~ /^URIs: https?:\/\/ports\.ubuntu\.com\//) uri = old
                else if (old == "URIs: " mirror) uri = "URIs: " filtered
                else if (old ~ /^URIs: mirror/) exit 2
                if (old != uri && old "/" != uri) changed = 1
                sub(/(^|\n)URIs:[^\n]+/, "\n" uri, content)
                sub(/(^|\n)Suites:[^\n]+/, "\nSuites: " suite, content)
                sub(/^\n/, "", content)
                # Bound signed index age even when upstream omits Valid-Until.
                max = host == "security" ? 172800 : (suite ~ /-updates$/ ? 259200 : 0)
                if (max) {
                    if (match(content, /\nValid-Until-Max:[ \t]*[0-9]+/)) {
                        limit = substr(content, RSTART, RLENGTH)
                        sub(/^[^:]+:[ \t]*/, "", limit)
                        if (limit > 0 && limit < max) max = limit
                        sub(/\nValid-Until-Max:[^\n]+/, "", content)
                    }
                    sub(/\nCheck-Valid-Until:[^\n]+/, "", content)
                    content = content "\nCheck-Valid-Until: yes\nValid-Until-Max: " max
                }
                print content
            }
        }
        END { if (!changed) exit 1 }
    ' "$source_dir/ubuntu.sources" > "$sources/ubuntu.sources"
}

can_switch() {
    # Accept only recognized transport errors, or our own deadline without an
    # APT error. Authentication, integrity and unclassified failures stop.
    awk -v status="$1" '
        function network(s) {
            return s ~ /Connection (timed out|failed|refused|reset)|Could not connect|Unable to connect|Could not resolve|Temporary failure resolving|Network is unreachable|Connection reset by peer/
        }
        /^Err:/ { pending = 1; next }
        pending {
            if (network($0)) seen = 1
            else bad = 1
            pending = 0
        }
        /^E: (Some index files failed to download|Unable to fetch some archives)/ { next }
        /^[EW]: / {
            if ($0 ~ /^[EW]: Failed to fetch / && network($0)) seen = 1
            else bad = 1
        }
        END { exit !( !bad && !pending && (status == 124 || (status == 100 && seen)) ) }
    ' "$log"
}

timed_apt() {
    local budget=$1
    shift
    local -a statuses
    time timeout -k 5s "$budget" "${apt[@]}" "${cache[@]}" "${network[@]}" "$@" 2>&1 | tee "$log"
    statuses=("${PIPESTATUS[@]}")
    (( statuses[1] == 0 )) || return 1
    return "${statuses[0]}"
}

phase=''
fetch() {
    local origin=$1
    shift
    mkdir -p "$work/$origin/"{lists,archives} || return
    cache=(-o "Dir::State::lists=$work/$origin/lists" -o "Dir::Cache::archives=$work/$origin/archives")
    if [[ $origin == reserve ]]; then
        cache+=(-o "Dir::Etc::sourceparts=$work/reserve/sources")
    fi
    phase='index update'
    TIMEFORMAT="APT $phase ($origin): %R s"
    timed_apt 3m -o APT::Update::Error-Mode=any update || return
    phase='package download'
    TIMEFORMAT="APT $phase ($origin): %R s"
    timed_apt 5m --download-only install -y "$@"
}

if fetch primary "$@"; then
    :
else
    phase_status=$?
    printf 'APT primary %s failed (exit %s)\n' "$phase" "$phase_status" >&2
    can_switch "$phase_status" || exit "$phase_status"
    if ! prepare_reserve; then
        printf 'APT has no confirmed distinct reserve for %s/ubuntu.sources\n' "$source_dir" >&2
        exit "$phase_status"
    fi
    printf 'APT switching to reserve after primary %s failure (exit %s)\n' "$phase" "$phase_status" >&2
    if fetch reserve "$@"; then
        :
    else
        phase_status=$?
        printf 'APT reserve %s failed (exit %s)\n' "$phase" "$phase_status" >&2
        exit "$phase_status"
    fi
fi

TIMEFORMAT='APT local install: %R s'
time "${apt[@]}" "${cache[@]}" --no-download install -y "$@"
