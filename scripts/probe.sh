#!/bin/bash
set -euo pipefail
lab=(docker compose -f runtime/routing/compose.yml)
show() { "${lab[@]}" exec -T "$1" vtysh -c "$2"; }
checkpaths() {
 for source in client01 control01; do
  for target in 10.210.105.10 10.210.106.10; do
   "${lab[@]}" exec -T "$source" wget -T 3 -qO- "http://$target:8080/" | grep -x televox-lab-ok
  done
 done
}
for i in {1..12}; do
 if show r1 'show ip route ospf' | grep -q '10.210.105.0/24' && show r1 'show ip route ospf' | grep -q '10.210.106.0/24'; then break; fi
 sleep 5
done
for r in r1 r2 r3 r4; do
 show "$r" 'show ip ospf neighbor' | tee "runtime/$r.ospf"
 expected=2
 if [[ $r == r1 || $r == r2 ]]; then expected=3; fi
 test "$(grep -c Full "runtime/$r.ospf")" = "$expected"
done
for r in r3 r4 r5 r6; do
 show "$r" 'show bgp ipv4 unicast summary json' | tee "runtime/$r.bgp" | jq -e '[.peers[]|select(.state=="Established" and .pfxRcd==1)]|length==1'
done
show r1 'show ip route ospf'
checkpaths

