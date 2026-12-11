# ADR 0004. Local research data installation

Housing Explorer can queue an installation for the local account selected by
the host operator. The API reads status and creates a request marker. A
separate host process downloads the fixed archive, verifies and stages its
contents, then invokes the existing canonical importer. It can check Windows
drive space and report progress without giving Django access to Docker.

The portable archive contains the sealed tables, original evidence, relocation
index, and release attestations. The operator supplies a Drive file ID, byte
size, and checksum in the local environment. The worker verifies the complete
archive before extracting listed members, publishes the manifest last, and
preserves existing files. PostgreSQL uses its existing table transactions and
reconciliation on retry. Installation does not change the eligibility or
publication controls used by Housing Explorer.
