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
security_age=172800
updates_age=259200

filter_mirrors() {
    local original=$1 filtered=$2 failed_host candidates
    # Require one identifiable failing host from the configured list. APT
    # reports the actual HTTP URI even when the source uses mirror+file.
    candidates=$(awk -v status="$phase_status" '
        function host(uri) { sub(/^https?:\/\//, "", uri); sub(/\/.*/, "", uri); return uri }
        FNR == NR {
            if ($1 ~ /^https?:\/\//) listed[host($1)] = 1
            next
        }
        /^(E|Error): Failed to fetch / || (status == 124 && /^(Get|Ign|Err):/) {
            for (i = 1; i <= NF; i++)
                if ($i ~ /^https?:\/\// && listed[host($i)] &&
                    host($i) ~ /^[a-zA-Z0-9.-]+(:[0-9]+)?$/) observed[host($i)] = 1
        }
        END { for (name in observed) print name }
    ' "$original" "$log" | sort) || return
    case "$candidates" in
        '') printf 'APT found no mirrorlist host in the failed phase\n' >&2; return 1 ;;
        *$'\n'*)
            printf 'APT ambiguous mirrorlist hosts: %s\n' "${candidates//$'\n'/, }" >&2
            return 1 ;;
        *) failed_host=$candidates ;;
    esac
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

copy_main_sources() {
    local main=$1 mirror=$2
    if [[ ! -e $main ]]; then
        : > "$work/reserve/sources.list" || return
        return 3
    fi
    awk -v mirror="$mirror" -v filtered="mirror+file:$work/reserve/mirrors.txt" \
        -v security_age="$security_age" -v updates_age="$updates_age" '
        function set_option(options, key, value, re) {
            re = "(^|[ \t]+)" key "=[^ \t]+"
            if (options ~ re) gsub(re, " " key "=" value, options)
            else options = options " " key "=" value
            sub(/^[ \t]+/, "", options)
            return options
        }
        /^[[:space:]]*deb(-src)?[[:space:]]/ {
            match($0, /^[[:space:]]*deb(-src)?[[:space:]]+(\[[^]]*\][[:space:]]+)?/)
            prefix = substr($0, 1, RLENGTH)
            rest = substr($0, RLENGTH + 1)
            split(rest, fields, /[[:space:]]+/)
            uri = fields[1]
            if (mirror != "" && uri == mirror) uri = filtered
            else if (uri ~ /^https?:\/\/([a-z0-9-]+\.)+archive\.ubuntu\.com\/ubuntu\/?$/) {
                host = fields[2] ~ /-security$/ ? "security" : "archive"
                uri = "https://" host ".ubuntu.com/ubuntu/"
            } else if (uri !~ /^https?:\/\/(archive|security)\.ubuntu\.com\/ubuntu\/?$/) {
                print
                next
            }
            if (uri != fields[1]) changed = 1

            max = fields[2] ~ /-security$/ ? security_age : (fields[2] ~ /-updates$/ ? updates_age : 0)
            if (max) {
                options = ""
                if (match(prefix, /\[[^]]*\]/)) {
                    options = substr(prefix, RSTART + 1, RLENGTH - 2)
                    prefix = substr(prefix, 1, RSTART - 1)
                }
                count = split(options, tokens, /[ \t]+/)
                for (i = 1; i <= count; i++) {
                    if (tokens[i] !~ /^valid-until-max=/) continue
                    limit = substr(tokens[i], length("valid-until-max=") + 1)
                    if (limit !~ /^[0-9]+$/) { invalid = 1; exit }
                    if (limit + 0 > 0 && limit + 0 < max) max = limit + 0
                }
                if (options ~ /(^|[ \t]+)check-date=/) options = set_option(options, "check-date", "yes")
                if (options ~ /(^|[ \t]+)valid-until-min=/) options = set_option(options, "valid-until-min", 0)
                options = set_option(options, "check-valid-until", "yes")
                options = set_option(options, "valid-until-max", max)
                prefix = prefix "[" options "] "
            }
            $0 = prefix uri substr(rest, length(fields[1]) + 1)
        }
        { print }
        END { if (invalid) exit 2; if (!changed) exit 3 }
    ' "$main" > "$work/reserve/sources.list"
}

prepare_reserve() {
    local sources=$work/reserve/sources mirror original main config status=0 main_status=0
    [[ -f $source_dir/ubuntu.sources ]] || return 1
    mkdir -p "$sources" && cp -r "$source_dir/." "$sources/" || return
    config=$(apt-config "${apt[@]:1}" shell main Dir::Etc::sourcelist/f) || return
    [[ $config == "main='"*"'" ]] || return 1
    main=${config#"main='"}
    main=${main%"'"}
    mirror=$(awk '/^URIs: mirror\+file:/ { print $2 }' "$source_dir/ubuntu.sources" | sort -u)
    if [[ -n $mirror ]]; then
        original=${mirror#mirror+file:}
        [[ $original == /* && $original != *$'\n'* && -r $original ]] || return 1
        filter_mirrors "$original" "$work/reserve/mirrors.txt" || return
    fi
    copy_main_sources "$main" "$mirror" || main_status=$?
    (( main_status == 0 || main_status == 3 )) || return "$main_status"
    # Replace only the URI in the Ubuntu deb822 stanzas. Keep the suites,
    # components and Ubuntu archive keyring, and leave other sources alone.
    awk -v mirror="$mirror" -v filtered="mirror+file:$work/reserve/mirrors.txt" \
        -v security_age="$security_age" -v updates_age="$updates_age" '
        BEGIN { RS=""; ORS="\n\n" }
        !/(^|\n)URIs:/ { print; next }
        {
            match($0, /(^|\n)URIs:[^\n]+/)
            old = substr($0, RSTART, RLENGTH)
            sub(/^\n/, "", old)
            if (old != "URIs: " mirror &&
                old !~ /^URIs: https?:\/\/(([a-z0-9-]+\.)*archive|security)\.ubuntu\.com\/ubuntu\/?$/) {
                print
                next
            }
            if (!match($0, /(^|\n)Suites:[^\n]+/)) { invalid = 1; exit }
            suites = substr($0, RSTART, RLENGTH)
            sub(/^\n?Suites:[ \t]+/, "", suites)
            count = split(suites, names, /[ \t]+/)
            for (i = 1; i <= count; i++) {
                suite = names[i]
                if (suite == "") continue
                content = $0
                host = suite ~ /-security$/ ? "security" : "archive"
                uri = "URIs: https://" host ".ubuntu.com/ubuntu/"
                if (old == "URIs: " mirror) uri = "URIs: " filtered
                if (old != uri && old "/" != uri) changed = 1
                sub(/(^|\n)URIs:[^\n]+/, "\n" uri, content)
                sub(/(^|\n)Suites:[^\n]+/, "\nSuites: " suite, content)
                sub(/^\n/, "", content)
                # Bound signed index age even when upstream omits Valid-Until.
                max = host == "security" ? security_age : (suite ~ /-updates$/ ? updates_age : 0)
                if (max) {
                    if (match(content, /\nValid-Until-Max:[ \t]*[0-9]+/)) {
                        limit = substr(content, RSTART, RLENGTH)
                        sub(/^[^:]+:[ \t]*/, "", limit)
                        if (limit + 0 > 0 && limit + 0 < max) max = limit + 0
                        sub(/\nValid-Until-Max:[^\n]+/, "", content)
                    }
                    sub(/\nCheck-Valid-Until:[^\n]+/, "", content)
                    content = content "\nCheck-Valid-Until: yes\nValid-Until-Max: " max
                }
                print content
            }
        }
        END { if (invalid) exit 2; if (!changed) exit 3 }
    ' "$source_dir/ubuntu.sources" > "$sources/ubuntu.sources" || status=$?
    if (( status == 3 )); then
        (( main_status == 0 ))
    else
        return "$status"
    fi
}

can_switch() {
    # Accept only recognized transport errors, or our own deadline without an
    # APT error. Authentication, integrity and unclassified failures stop.
    awk -v status="$1" '
        function network(s) {
            sub(/^[EW]: Failed to fetch [^ \t]+[ \t]+/, "", s)
            sub(/^[ \t]+/, "", s)
            return s ~ /^(Connection (timed out|failed|refused|reset)|Could not connect|Unable to connect|Could not resolve|Temporary failure resolving|Cannot initiate the connection|Network is unreachable)/
        }
        { sub(/^Error: /, "E: "); sub(/^Warning: /, "W: ") }
        /^Err:/ { if (pending) bad = 1; pending = 1; next }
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
        cache+=(-o "Dir::Etc::sourceparts=$work/reserve/sources"
                -o "Dir::Etc::sourcelist=$work/reserve/sources.list")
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
