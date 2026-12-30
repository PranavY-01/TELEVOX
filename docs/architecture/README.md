# Evidence and trust boundaries

The local replay runs in one transaction. The seed process validates eight observations, orders by occurrence time, checks duplicate IDs, correlates and persists findings with references to their constituent records. It uses migration privileges for initial data. Only the local developer runs it. The synchronous API uses analyst_app. Users authenticate with Argon2id and receive opaque HttpOnly SameSite cookies. Session idle and absolute limits are 30 minutes and eight hours. Login throttling is process-local. A decision requires an analyst session, matching origin, CSRF header, unique request ID and current revision. An audit insert shares its transaction. Resolved cases cannot change in this implementation.

```text
operators 1 --- * sessions
events * --- * incidents   via evidence
               incidents 1 --- * audit
               incidents 1 --- 1 inbox
```

Only redacted fictional inputs belong here. Source IDs are unique within one replay. UTC occurrence and ingestion time differ. The replay schema is narrower than the proposed provider schema. No Wazuh detection time is inferred. Dashboard URLs and service secrets never pass through the browser.

## Lab policy 1

* Five distinct failures in an inclusive 120-second window on the same host, source and service qualify. Further qualifying failures emit further windows. Success must be strictly later and within 300 seconds of a qualifying window, with an account from that window. No inferred user identity.
* Accepted sudo outside operator or an admin membership addition triggers review. Denial and command failure are separate observations. Successful login or accepted privilege alone cannot prove malicious intent.
* T15 compares one prefiltered candidate with actor, target, category, scope, approval time and a half-open change window. Late approval conflicts with contemporaneous authority. Missing or conflicting records require investigation. A matched critical change remains an operational escalation when the independent service test fails. This function has no ticket provider or persistent reassessment history yet.
* In the isolated routing timer, three missed 15-second polls make evidence stale. Deviations become persistent at 60 seconds of observed duration. These timers are independent of FRR protocol timers.

## Routed paths

Unlike a Packet Tracer simulation, FRR processes exchange packets on Linux interfaces and install routes into kernel tables. Each segment has a separate bridge. R1 leads to R3 then R5 for service A and to R4 then R6 for B. R2 provides internal alternatives. R6 cannot replace R5. The customer subnet is advertised passively. BGP uses exact prefix lists in both directions. Only the corresponding service prefix is redistributed into OSPF. HTTP probes target production addresses on TCP 8080. Router stdout is local to Docker. It has no working Wazuh relay yet. The passive sensor shares R3's namespace and observes edge35. A marker there only establishes visibility on that path. No claims of inline prevention.

The database has a dedicated internal bridge and a separate loopback publication bridge. The routing project has no database membership. No Docker socket is mounted. PostgreSQL roles restrict application updates and audit deletion. Database administrators remain trusted. Full verification of isolation, TLS, identity lifecycle and audit coverage is pending.


## Routing implementation decision

Docker internal networks allowed adjacent peers but dropped the forwarded HTTP exchange in this environment. The replacement uses separate bridges with inhibit_ipv4 and masquerading disabled, reserves .1, and removes default routes before starting each process. These bridges lack the Docker internal flag. This differs from the initial design. The lab has no published ports. Avoid connecting other workloads. External DNS and the complete negative connectivity matrix remain unverified. Static OSPF neighbors on non-broadcast interfaces replaced unsuccessful multicast discovery. Hello and dead timers are 2 and 8 seconds. The reconnect test measures eventual reachability only.
