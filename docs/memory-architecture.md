# Client memory

Each client gets an opaque random bank. Strict project tags constrain requests. A returned fact must map to a retained document for the same workspace, client and project. Verified resolutions are checked in PostgreSQL. Generated reflection is advisory and requires source matches. A separate organization bank holds explicitly approved engineering lessons. No client records are shared automatically.

The database tracks source UUIDs, category, text, metadata and delivery state. Stable document IDs permit independent retention retries via sync (up to ten documents). The explorer lists the local provenance ledger. The recall button performs an actual provider query. Disabled policies deny recall and new writes. Records outside the retention window are excluded from decisions. Administrative deletion removes the provider document before deleting its ledger row. The original feedback and run audit remain separate records.

Use MEMORY_PROVIDER=hindsight for the competition. Local mode is an explicitly labeled lexical test path. It cannot reflect and does not prove a Hindsight result.

## Which evidence counts

Triage excludes the current message and applies a strict cutoff at its submission time. A resolution also needs a verification time earlier than the message. The explorer searches current knowledge without this cutoff. Current ticket status, available developers and open commitments are live operational data. Replaying an old message does not recreate every past state.

The workflow retains client reports, pending commitments and verified outcomes. A preference, requirement or decision must contain a verbatim source quote. An admin can review and replace that category for the message. Automatic quotes only insert missing records. The editor stages changes for Sync. Manually entered promises keep their own entry times even when memory is disabled. Extracted commitments inherit the report time. Older run evidence is a snapshot.

To share a general engineering lesson, an admin must review a separate note on a verified resolution. Omit names, identifiers, addresses and URLs. Simple screening cannot guarantee anonymity. Only the approved text, opaque document ID, timestamp, category and organization scope go to the shared bank. Search it explicitly in Memory explorer. It cannot contribute to automatic triage or reflection. Disabling memory blocks retrieval for the source client. Delete expired documents in the explorer to remove them from Hindsight.

## Sync and deletion

| Action | Eligible documents |
| --- | --- |
| Analyze or compare with memory on | The active run's feedback, automatic quotes and promises for that feedback. The worker checks the run owner and memory mode. |
| Verify a resolution | Only the fix just verified, identified by its resolution ID. |
| Admin selects **Sync pending** | Up to ten eligible documents for the client, including reviewed quotes, shared lessons and retries. |

Reviewing a note stages it. Only an administrator using **Sync pending** can deliver a shared lesson to the organization bank. The same selection rules apply to local memory and Hindsight.

The upgrade marks all existing documents as possibly remote, including pending and local entries. Deleting an old entry requires access to the original Hindsight project even if you now use local mode. There is no need to sync it first. New local-only entries still support offline deletion.

A Hindsight sync first commits a possible-delivery flag for up to ten eligible documents. A separate transaction rechecks the same scope, client policy, delivery status and selected IDs before sending. A sync holds a shared lock on the client policy while sending. Disabling waits for in-flight sends to finish and stops subsequent sends, including a batch that has only been flagged. Verification commits its outcome and any eligible staged fix before attempting delivery.

The flag survives crashes, edits and retries. It can also remain if a worker stopped before sending. A missing remote document counts as deleted. An unavailable provider leaves the ledger intact so an administrator can retry. Local search may read a retained record without changing its delivery status.

## Reading a search result

[Hindsight reflection](https://docs.hindsight.ai/api-reference/reflect/) requests only world and experience facts with source references. Mental models are excluded. A response citing a directive or mental model cannot be reconciled with the local document ledger, so the app withholds that explanation. Reflection is shown only if every returned fact maps to a valid, visible, retained source within the result limit. Malformed or missing references suppress the generated answer. Valid source documents remain available. Changing the project, question, search mode or retention policy clears earlier results.

A promise quoted during extraction takes its time from the original message. A commitment entered by hand takes the time of entry and includes the operator-supplied deadline, if any. Sync pending delivers the record. Completing the promise excludes it from future decisions. When the assignee belongs to the team but their profile is private, the tracker displays “Assigned to a teammate” and hides the claim action.
