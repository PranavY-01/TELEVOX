#!/bin/bash
set -euo pipefail
mkdir -p runtime/vendor
file=runtime/vendor/w.tar.gz
if [[ ! -f $file ]]; then
 curl -fsSL https://codeload.github.com/wazuh/wazuh-docker/tar.gz/refs/tags/v5.0.0 -o "$file"
fi
echo "57cf57e9ef05bd0a0dbc10b418d2ad3c40a58cc7aa99cc59ba22f452eac9c29c  $file" | sha256sum -c -
tar xf "$file" -C runtime/vendor
docker run --rm --network none postgres:17.10-alpine cat /proc/sys/vm/max_map_count | awk '{print "map count",$1; if ($1<262144) exit 1}'
for service in manager indexer dashboard agent; do
 docker buildx imagetools inspect "wazuh/wazuh-$service:5.0.0" > "runtime/vendor/$service.manifest"
 grep -F 'linux/amd64' "runtime/vendor/$service.manifest"
done
awk '/MemAvailable:/ {print "Available KiB",$2; if ($2<8000000) {print "Insufficient available memory for Wazuh single node"; exit 1}}' /proc/meminfo
echo "Native collection, TLS, isolated ports and custom detectors require validation before startup."
exit 1

