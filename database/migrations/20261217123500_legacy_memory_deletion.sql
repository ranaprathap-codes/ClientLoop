set local search_path to clientloop, pg_catalog;

-- Early workers could stop after provider acceptance but before recording it.
-- Even a local or pending row may have been delivered before an edit or retry.
-- Preserve that deletion obligation once, leaving the default for new rows alone.
update memories set may_be_remote=true where not may_be_remote;
