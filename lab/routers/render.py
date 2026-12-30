"""Render only the isolated production plane. Run from repository root."""

from pathlib import Path
import yaml
import subprocess
import ipaddress
import json

image = "quay.io/frrouting/frr:10.6.1@sha256:813497af103e972600f6161012b3bf2a2a1c5ea10d09cd1eacd74f1dc510a57b"
out = Path("runtime/routing")
out.mkdir(parents=True, exist_ok=True)
plan = yaml.safe_load(Path("infrastructure/networks/production.yml").read_text())
networks = {}
services = {}
addresses = {}
for name, (subnet, hosts) in plan.items():
    block = ipaddress.ip_network(subnet)
    if not block.subnet_of(ipaddress.ip_network("10.210.0.0/16")) or any(
        block.overlaps(ipaddress.ip_network(s)) for s in addresses
    ):
        raise ValueError("bad network plan")
    addresses[subnet] = name
    networks[name] = {
        "driver_opts": {
            "com.docker.network.bridge.inhibit_ipv4": "true",
            "com.docker.network.bridge.enable_ip_masquerade": "false",
        },
        "ipam": {"config": [{"subnet": subnet, "gateway": str(block[1])}]},
    }
    if len(set(hosts.values())) != len(hosts):
        raise ValueError("duplicate address")
    for host, num in hosts.items():
        if not 1 < num < block.num_addresses - 1:
            raise ValueError("reserved")
        service = services.setdefault(
            host,
            {
                "hostname": host,
                "image": image,
                "networks": {},
                "cap_add": ["NET_ADMIN"],
                "mem_limit": "180m",
                "logging": {"options": {"max-size": "2m", "max-file": "2"}},
            },
        )
        service["networks"][name] = {
            "ipv4_address": str(block[num]),
            "interface_name": name,
        }
routes = json.loads(subprocess.check_output(["ip", "-j", "route"]))
for route in routes:
    if route.get("dst", "default") != "default" and any(
        ipaddress.ip_network(route["dst"], strict=False).overlaps(
            ipaddress.ip_network(s)
        )
        for s in addresses
    ):
        raise ValueError("host route overlap")
ids = subprocess.check_output(["docker", "network", "ls", "-q"], text=True).split()
for net in json.loads(subprocess.check_output(["docker", "network", "inspect", *ids])):
    if (net.get("Labels") or {}).get("com.docker.compose.project") == "televox-routing":
        continue
    for cfg in net["IPAM"]["Config"] or []:
        if "Subnet" in cfg and any(
            ipaddress.ip_network(cfg["Subnet"]).overlaps(ipaddress.ip_network(s))
            for s in addresses
        ):
            raise ValueError("docker network overlap")
daemons = subprocess.check_output(
    [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--entrypoint",
        "cat",
        image,
        "/etc/frr/daemons",
    ],
    text=True,
)
for i in range(1, 7):
    name = f"r{i}"
    srv = services[name]
    srv["entrypoint"] = [
        "/bin/sh",
        "-ec",
        "ip route del default || true; ! ip route show | grep -q '^default ' || exit 1; exec /usr/lib/frr/docker-start",
    ]
    srv["cap_add"].append("SYS_ADMIN")  # FRR 10.6.1 required by zebra, mgmtd and ospfd
    srv["ulimits"] = {"nofile": {"soft": 65536, "hard": 65536}}
    srv["sysctls"] = {"net.ipv4.ip_forward": "1", "net.ipv6.conf.all.forwarding": "0"}

    rid = f"10.210.255.{i}"
    config = [
        f"hostname {name}",
        "log stdout",
        "interface lo",
        f" ip address {rid}/32",
        "exit",
    ]
    flags = daemons
    if i <= 4:
        flags = flags.replace("ospfd=no", "ospfd=yes")
        for link in srv["networks"]:
            if link.startswith("core"):
                config.extend(
                    [
                        f"interface {link}",
                        " ip ospf network non-broadcast",
                        " ip ospf hello-interval 2",
                        " ip ospf dead-interval 8",
                        " no ip ospf passive",
                        " ip ospf cost 10",
                        "exit",
                    ]
                )
        config.extend(
            [
                "router ospf",
                f" ospf router-id {rid}",
                " passive-interface default",
                f" network {rid}/32 area 0",
            ]
        )
        for link in srv["networks"]:
            if link.startswith("core") or link == "customer":
                config.append(f" network {plan[link][0]} area 0")
                if link != "customer":
                    other = next(k for k in plan[link][1] if k != name)
                    remote = services[other]["networks"][link]["ipv4_address"]
                    config.append(f" neighbor {remote} poll-interval 3")
        if i >= 3:
            config.append(" redistribute bgp route-map IMPORT")
        config.append("exit")
    if i >= 3:
        flags = flags.replace("bgpd=no", "bgpd=yes")
        edge = i <= 4
        peer = {3: 5, 4: 6, 5: 3, 6: 4}[i]
        link = "edge35" if i % 2 else "edge46"
        remote = services[f"r{peer}"]["networks"][link]["ipv4_address"]
        customer = plan["customer"][0]
        service = plan["service-a" if i % 2 else "service-b"][0]
        local, foreign = (customer, service) if edge else (service, customer)

        def asn(n):
            return 65000 + max(0, n - 4)

        config.extend(
            [
                f"ip prefix-list RECEIVED seq 10 permit {foreign}",
                f"ip prefix-list SENT seq 10 permit {local}",
                "route-map IMPORT permit 10",
                " match ip address prefix-list RECEIVED",
                "exit",
                f"router bgp {asn(i)}",
                f" bgp router-id {rid}",
                f" neighbor {remote} remote-as {asn(peer)}",
                " address-family ipv4 unicast",
                f"  network {local}",
                f"  neighbor {remote} prefix-list RECEIVED in",
                f"  neighbor {remote} prefix-list SENT out",
                " exit-address-family",
                "exit",
            ]
        )
    (out / f"{name}.conf").write_text("\n".join(config) + "\n")
    (out / f"{name}.daemons").write_text(flags)
    (out / "vtysh.conf").write_text("service integrated-vtysh-config\n")
    srv["volumes"] = [
        "./vtysh.conf:/etc/frr/vtysh.conf:ro",
        f"./{name}.conf:/etc/frr/frr.conf:ro",
        f"./{name}.daemons:/etc/frr/daemons:ro",
    ]
for host in ["client01", "control01", "svc-a", "svc-b"]:
    srv = services[host]
    net = next(iter(srv["networks"]))
    gw = ipaddress.ip_network(plan[net][0])[2]
    targets = ["service-a", "service-b"] if net == "customer" else ["customer"]
    commands = [f"ip route replace {plan[t][0]} via {gw}" for t in targets]
    srv["sysctls"] = {"net.ipv4.ip_forward": "0", "net.ipv6.conf.all.forwarding": "0"}
    commands.insert(
        0,
        "ip route del default || true; ! ip route show | grep -q '^default ' || exit 1",
    )
    commands.append(
        "exec sleep 86400"
        if net == "customer"
        else "exec busybox httpd -f -p 8080 -h /www"
    )
    srv.update(
        image="busybox:1.37.0", entrypoint=["/bin/sh", "-ec", "\n".join(commands)]
    )
    if net != "customer":
        srv["volumes"] = ["./www:/www:ro"]
(out / "www").mkdir(exist_ok=True)
(out / "www/index.html").write_text("televox-lab-ok\n")
(out / "compose.yml").write_text(
    yaml.safe_dump(dict(name="televox-routing", services=services, networks=networks))
)
