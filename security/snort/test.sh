#!/bin/bash
set -euo pipefail
image=ciscotalos/snort3@sha256:f15f714fd61ade114b1039687dd43352cae26cd6401b89f2b03404e0d21e322f
dc=(docker compose -f runtime/routing/compose.yml)
router=$("${dc[@]}" ps -q r3)
test -n "$router"
"${dc[@]}" exec -T r3 ip -4 addr show edge35 | grep '10.210.35.2/29'
dir=$(mktemp -d "$PWD/runtime/snort.XXXXXX")
touch "$dir/alert_json.txt"
config=/home/snorty/snort3/etc/snort/snort.lua
sensor=$(docker run --init -dt --network "container:$router" --cap-drop ALL --cap-add NET_RAW --cap-add DAC_OVERRIDE --read-only --tmpfs /tmp --security-opt no-new-privileges --memory 384m --user 0:0 --entrypoint /home/snorty/snort3/bin/snort -e LUA_PATH="/home/snorty/snort3/include/snort/lua/?.lua;;" -e SNORT_LUA_PATH=/home/snorty/snort3/etc/snort -v "$dir:/events" -v "$PWD/security/snort:/rules:ro" "$image" -c "$config" -R /rules/marker.rules -A alert_json --lua "$(tail -1 security/snort/passive.lua)" -l /events --daq pcap -k none -i edge35)
trap 'docker stop -s SIGTERM "$sensor" >/dev/null 2>&1 || true; docker logs "$sensor" >"$dir/final.log" 2>&1; docker container rm "$sensor" >/dev/null' EXIT
for i in {1..20}; do
 docker logs "$sensor" >"$dir/start.log" 2>&1 || break
 if grep -q FATAL "$dir/start.log"; then break; fi
 if grep -q 'pcap DAQ configured to passive' "$dir/start.log"; then break; fi
 sleep 1
done
if ! grep -q 'pcap DAQ configured to passive' "$dir/start.log"; then tail -12 "$dir/start.log"; exit 1; fi
sleep 2
docker inspect --format '{{.State.Running}}' "$sensor" | grep -x true
request() {
 "${dc[@]}" exec -T client01 wget -T 4 -qO- --header="X-Televox: $2" "http://10.210.$1.10:8080/" | grep -x televox-lab-ok
}
request 105 lab-pulse-0
request 106 lab-pulse-1
sleep 1
docker logs "$sensor" 2>&1 | grep "^{" >"$dir/alert_json.txt" || true
test ! -s "$dir/alert_json.txt"
request 105 lab-pulse-1
sleep 2
docker kill --signal=TERM "$sensor" >/dev/null
sleep 1
request 105 lab-pulse-0
timeout 8 docker wait "$sensor" | grep -x 0
docker logs "$sensor" >"$dir/final.log" 2>&1
docker container rm "$sensor" >/dev/null
trap - EXIT
grep "^{" "$dir/final.log" >"$dir/alert_json.txt" || true
jq -es 'length==1 and all(.[]; .rule=="1:1000001:1" and (.src_ap|startswith("10.210.101.10:")) and .dst_ap=="10.210.105.10:8080")' "$dir/alert_json.txt"
echo "Sensor evidence runtime/${dir##*/}"

