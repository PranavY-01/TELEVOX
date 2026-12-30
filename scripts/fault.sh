#!/bin/bash
set -euo pipefail
lab=(docker compose -f runtime/routing/compose.yml)
link() { "${lab[@]}" exec -T r1 ip link set core13 "$1"; }
prefix() {
 "${lab[@]}" exec -T r5 vtysh -c 'configure terminal' -c 'router bgp 65001' -c 'address-family ipv4 unicast' -c "$1network 10.210.105.0/24"
}
probe() { "${lab[@]}" exec -T client01 wget -T 2 -qO- "http://10.210.$1.10:8080/" | grep -x televox-lab-ok; }
via() { "${lab[@]}" exec -T r1 ip route get 10.210.105.10 | grep -F "via $1 "; }
wait_for() {
 for n in {1..20}; do
  if "$@"; then return; fi
  sleep 3
 done
 return 1
}
withdrawn() {
 local table
 table=$("${lab[@]}" exec -T r1 ip route show)
 [[ "$table" == *10.210.106.0/24* && "$table" != *10.210.105.0/24* ]]
}
bash scripts/probe.sh
via 10.210.13.3
trap 'link up' EXIT
link down
wait_for via 10.210.12.3
wait_for probe 105
link up
wait_for via 10.210.13.3
trap 'prefix ""' EXIT
prefix "no "
wait_for withdrawn
if probe 105; then exit 1; fi
probe 106
prefix ""
wait_for via 10.210.13.3
wait_for probe 105
trap - EXIT
bash scripts/probe.sh

