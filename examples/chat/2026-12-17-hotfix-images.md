---
title: "Hotfix images: what changed?"
source: chat
status: todo
created: 2026-12-17
owner: me
from: Sam (customer) · team chat · 17 Dec 11:03
ask: Check what the "-hotfix" tag of two service images contains and whether the change is in the main repository.
why: Every running version must be rebuildable from source.
reply: Explain the hotfix and give Sam a date for the check.
---
Two more images have a commit that I found, but their tag ends with "hotfix":
- ingest-service:a59ddbde-hotfix
- ingest-housekeeping:a59ddbde-hotfix

Could you please tell me what the hotfix changes, and if this change is in the repository?
I see no impact on the service today, but we need the source of every running version,
so that each image can be built again. Could you tell me by when this can be checked?
