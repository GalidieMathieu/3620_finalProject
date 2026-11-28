# Docker storage inventory — November 15, 2026

No cleanup was performed. The latest safety-audit request supersedes the earlier
request to remove unrelated Docker resources: preserve all existing resources,
list candidates first and obtain specific approval. No pruning, volume removal,
factory reset, compaction or unrelated-project change was performed.

| Category | Docker reported usage | Docker reported reclaimable | Interpretation |
| --- | --- | --- | --- |
| Images, 61 | 7.016 GB | 6.378 GB (90%) | Shared layers; individual image sizes cannot be added |
| Build cache, 488 records | 16.69 GB | 16.69 GB | Largest category; mixed project ownership |
| Volumes, 16 | 15.79 GB | 1.394 GB (8%) | Reclaimable means unreferenced, **not unimportant** |
| Existing container, stopped | 63 B writable layer | 63 B | Database bytes are in its volume, not this layer |

Docker units above are decimal GB/MB. Windows VHD values below use binary GiB.
Docker categories can overlap through shared image/cache layers; do not add
reclaimable totals as guaranteed host savings.

The Docker data VHDX at
`C:\Users\galid\AppData\Local\Docker\wsl\data\ext4.vhdx` has both file
length and allocated Windows storage of **52,917,436,416 bytes (49.28 GiB)**,
measured with GetCompressedFileSizeW. The distro VHDX occupies another
133,169,152 bytes (~127 MiB). Neither is 100 GB at this audit snapshot.
The saved Desktop diskSizeMiB=65536 field is not actual allocated usage.
Inside WSL, the data filesystem reports 1,055,762,868 KiB total virtual capacity,
44,022,028 KiB used (~42.0 GiB), and 958,037,368 KiB available. Its virtual
capacity is roughly 1 TB; Windows C: has only ~35.9 GiB free. The guest cannot
consume all of its advertised capacity on this host.

The difference between live filesystem usage and expanded VHD allocation may
include already freed blocks, filesystem metadata and retained allocation after
the interrupted import. Logical deletion does not guarantee immediate VHD
shrinkage or Windows free-space recovery. No safe capacity estimate assumes
automatic compaction. VHD relocation, expansion and shrinking are outside this
approved project optimization.

The 14.4 GB test database volume includes PostgreSQL data/index/WAL/temp/recovery
state from the failed import. It is **not** proof that 14.4 GB of canonical
records committed. No live pg_database_size query or WAL/temp attribution was
performed because that database remains stopped. No main Northstar volume is
currently listed. Unique originals and canonical handoff remain host files
outside Docker images; they were not regenerated or removed.

| Volume identifier | Project label | Reported bytes | Container links | Decision |
| --- | --- | --- | --- | --- |
| bank_application_mysql_data | bank_application | 219.2MB | 0 | Preserve; high data-loss risk |
| wordassociation_wordassociation_mysql_data | wordassociation | 197.7MB | 0 | Preserve; high data-loss risk |
| northstar-foundation-test_database_test_data | northstar-foundation-test | 14.4GB | 1 | Preserve; high data-loss risk |
| scripts | Unknown | 0B | 0 | Preserve; high data-loss risk |
| back_end_mysql_data | back_end | 205.1MB | 0 | Preserve; high data-loss risk |
| bookwebsite_media_data | bookwebsite | 40.41kB | 0 | Preserve; high data-loss risk |
| bookwebsite_postgres_data | bookwebsite | 48.9MB | 0 | Preserve; high data-loss risk |
| cdb7d04b8292c6a6a09f774aed740eed51c7c7e76daacefdf1b2ae387e5163bb | Unknown | 66.61MB | 0 | Preserve; high data-loss risk |
| cs3750-express-ejs-mysql_mysql-data | cs3750-express-ejs-mysql | 218.6MB | 0 | Preserve; high data-loss risk |
| final_project_prep_housing_data | final_project_prep | 48.5MB | 0 | Preserve; high data-loss risk |
| cs-3620-challenge-5_mysql_data | cs-3620-challenge-5 | 206.6MB | 0 | Preserve; high data-loss risk |
| cs3620_bookapi_media_data | cs3620_bookapi | 0B | 0 | Preserve; high data-loss risk |
| cs3620_bookapi_postgres_data | cs3620_bookapi | 48.86MB | 0 | Preserve; high data-loss risk |
| de1ba2a0f7c84b2225e36264a492ad16e0969d9757a37765c0d86e015cbd24ad | Unknown | 66.61MB | 0 | Preserve; high data-loss risk |
| e9ed8c4c567fba56d626d72694529e9626d4db8dbd7506d15597744d7d46fc96 | Unknown | 66.61MB | 0 | Preserve; high data-loss risk |
| northstar-foundation-test_database_test_artifacts | northstar-foundation-test | 358.7kB | 0 | Preserve; high data-loss risk |

Images include 365 MB `northstar-foundation-backend:local`, 717 MB pinned
PostGIS, older ~184 MB Northstar backend tags, a 250 MB Northstar frontend,
540 MB pgAdmin, unrelated coursework images and dangling historical images.
Several old Northstar backend tags have **0 B unique size**; removing their tags
would not recover their apparent 184 MB each. Keep the shared pinned runtime,
current backend/test image and required build bases available for offline work.

The complete per-resource approval list is
[DOCKER_CLEANUP_CANDIDATES.csv](DOCKER_CLEANUP_CANDIDATES.csv): 16 volumes,
61 images, 488 cache records and the one stopped container. Every entry has its
identifier, type, project attribution (unknown where unprovable), current use,
recreation conditions, recoverable-space caveat and deletion risk. Sizes are
Docker's rounded physical-layer accounting, not independently unique allocations.
Anonymous volumes and unlabelled caches cannot be reliably assigned to projects.

Recommended decision now: preserve all volumes and the stopped test container.
The cache is the largest potential logical saving, but its project ownership is
mixed and the request prohibits builder prune and deletion of unrelated project
resources. No cleanup command has been proposed for automatic execution. Any
later request must identify approved resources and explicitly resolve those
restrictions. Image/cache removal may require network or original build sources
to recover; current availability was not tested by rebuilding.

Container logs are not comprehensively counted by system df. The existing
stopped container was not deleted or restarted; no log pruning was attempted.
New Compose containers rotate json-file logs at 10 MB x 3. Future imports can
consume substantial staging, index and WAL storage even with small Python
buffers. Keep the host preflight and monitor Windows free disk, not just guest df.
