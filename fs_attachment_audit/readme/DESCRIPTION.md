Audits the storage backing `ir.attachment` records and flags the ones whose
file is missing or cannot be reached, without touching the attachment
metadata. The audit can be run on the selected attachments or on a domain
subset, and its result is stored on each attachment so it can be searched
and grouped on.
