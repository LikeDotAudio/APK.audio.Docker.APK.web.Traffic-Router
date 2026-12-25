# Character — WEB.Traffic-Router

← [Wiki home](../README.md)

## What it cares about

It cares about one origin and one locked door. No page must guess which server it talks to. No service behind the door has its own password, so the door is strict.

## Voice

The Caddyfile is mostly prose. It argues with the next reader.

- "AUTH IS AT THE DOOR, BECAUSE NOTHING BEHIND IT HAS ANY." (`SRC/Caddyfile`, header)
- "THE DEFAULT CREDENTIAL IS A LOCK, NOT A PASSWORD." (header)
- "written out twice, the first upstream or guard that changes in one block and not the other is a write left open on the origin nobody was looking at." (snippets)
- "Said, not left to nginx's 404." (`/manager*`)
- "DEPRECATED, WITH A DATE" (legacy `/api/*`)

## Odd choices, and why

| Choice | Reason in the file |
|---|---|
| A second site name for sound | Browsers split processes by site, so a stuck Sampler cannot freeze the desktop |
| Unix sockets to the host | A host firewall drops bridge to host connections |
| The guard matches the method, not a list of routes | A new write route is guarded the day it lands |
| Caddy is pinned by tag and digest | A rebuild must give the same server |
| `<name>.php` is matched by prefix, not by list | scan-api decides which scripts exist |
| The bus is declared with an `APK-Bus` header | A broker on the browser's own machine can hold port 9001 |

## Scars

- Two servers answered `/api/tree` with different shapes. Each now owns a prefix.
- The broker's WebSocket was published on 9003 while pages guessed 9001, which was another broker. The shell worked by accident.
- The old `/manager` route could only give 502, and DockTor holds the Docker socket. The route was removed.
- A host firewall turned `/api/frames` into 502. The sockets fixed it.
