#!/usr/bin/env bash
set -euo pipefail
repo=$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)
image=$(docker image inspect --format '{{.Id}}' "${1:-repair-rmf:jazzy}")
out=$(mktemp -d /tmp/l3-request-admission.XXXXXXXX)
printf 'Evidence: %s\n' "$out"
{
    date -u +start=%FT%TZ
    printf 'head=%s\nbranch=%s\nimage=%s\n' "$(git -C "$repo" rev-parse HEAD)" \
        "$(git -C "$repo" branch --show-current)" "$image"
    git -C "$repo" status --short
    uname -srmo
} > "$out/manifest.txt"
docker run -i --rm --network none --pull never --cidfile "$out/container.id" \
    --user "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 \
    -v "$repo:/src:ro" -v "$out:/out" --entrypoint bash "$image" -s <<'CONTAINER'
set -eo pipefail
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=141 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export PYTEST_ADDOPTS='-p no:cacheprovider'
python3 -c 'import platform, sqlite3; print(platform.python_version(), sqlite3.sqlite_version)' >> /out/manifest.txt
colcon --log-base /out/colcon build --base-paths /src/repair_interfaces \
    --build-base /tmp/build --install-base /tmp/install > /out/build.log 2>&1 || {
    tail -n 25 /out/build.log
    exit 1
}
source /tmp/install/setup.bash
cd /src
failed=0
check() {
    local name=$1 code=0
    shift
    "$@" > "/out/$name.log" 2>&1 || code=$?
    printf '%s\t%s\n' "$name" "$code" | tee -a /out/results.tsv
    if (( code )); then failed=1; fi
    tail -n 8 "/out/$name.log"
}
check admission python3 -m pytest -q -vv --junitxml=/out/admission.xml repair_control/test/request_admission_audit.py
check regression bash test.sh
date -u +end=%FT%TZ >> /out/manifest.txt
exit "$failed"
CONTAINER
