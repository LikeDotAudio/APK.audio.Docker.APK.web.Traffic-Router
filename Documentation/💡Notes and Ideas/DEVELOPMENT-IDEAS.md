# Development ideas — WEB.Traffic-Router

← [Wiki home](../README.md)

These are design ideas that the code shows. They are not a plan. Roadmap items live only in the monorepo `roadmap.htm`.

- **Routes by prefix, so new things need no edit.** Plugin pages, scan endpoints and writable softapp folders all work this way.
- **A route table as a test.** `routes.tsv` is the contract, and the test runs on a throwaway network.
- **Read-only windows into the node.** `/agents`, `/status` and `/library` expose reads and refuse changes (ROAD-3478, ROAD-3578).
- **An immutable model archive.** IFC and BCF versions are only added (ROAD-3583).
- **Deprecate with a date and a caller log.** The legacy shim names its own end.
- **Overlays change addresses, not routes.** Each upstream is a variable.
