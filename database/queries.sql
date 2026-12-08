-- Example queries the backend needs (see SRS FR-24 to FR-30 search/filter, 4.5 admin).

-- Search open reports by keyword, type and category, newest first, 10 per page
SELECT * FROM v_open_reports
WHERE (title ILIKE '%wallet%' OR description ILIKE '%wallet%' OR location ILIKE '%wallet%')
  AND type = 'found'
  AND category = 'Cards & Wallets'
ORDER BY created_at DESC
LIMIT 10 OFFSET 0;

-- A user's own reports
SELECT * FROM reports WHERE owner_id = 2 ORDER BY created_at DESC;

-- A user's claims with item titles
SELECT c.id, r.title, c.status, c.created_at
FROM claims c JOIN reports r ON r.id = c.report_id
WHERE c.claimant_id = 2 ORDER BY c.created_at DESC;

-- Admin: claims waiting for review
SELECT * FROM v_pending_claims ORDER BY created_at;

-- Admin: approve a claim and mark the item claimed (run both in one transaction)
BEGIN;
UPDATE claims  SET status = 'approved', reviewed_by = 1, decided_at = now(), decision_note = '' WHERE id = 1;
UPDATE reports SET status = 'claimed' WHERE id = (SELECT report_id FROM claims WHERE id = 1);
INSERT INTO audit_logs (actor_id, action, detail) VALUES (1, 'claim_approved', 'Claim 1');
COMMIT;

-- Unread notifications for a user
SELECT * FROM notifications WHERE user_id = 2 AND is_read = FALSE ORDER BY created_at DESC;

-- Dashboard numbers
SELECT * FROM v_dashboard_stats;
