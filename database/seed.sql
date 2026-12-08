-- Sample data for development. Run after schema.sql.
-- Password hashes are PLACEHOLDERS: real accounts are created through the API (POST /auth/register).

BEGIN;

INSERT INTO users (full_name, email, registration_number, password_hash, role) VALUES
 ('Admin User',     'admin@example.com',    NULL,         'PLACEHOLDER_HASH', 'admin'),
 ('Sample Student', 'student1@example.com', 'SAMPLE-001', 'PLACEHOLDER_HASH', 'student'),
 ('Second Student', 'student2@example.com', 'SAMPLE-002', 'PLACEHOLDER_HASH', 'student');

INSERT INTO reports (owner_id, type, title, description, category, location, date_event, status) VALUES
 (2, 'lost',  'Blue water bottle',       'Dark blue steel bottle with a dent near the base.',          'Other',           'Main Library',          '2026-12-03', 'open'),
 (3, 'found', 'Student ID card',         'University ID card in a clear plastic holder.',               'Cards & Wallets', 'CS Department corridor','2026-12-05', 'open'),
 (3, 'found', 'Black backpack',          'Black backpack with a grey zip and a keychain.',              'Bags',            'Cafeteria',             '2026-12-06', 'open'),
 (2, 'lost',  'Scientific calculator',   'Black calculator with initials scratched on the back.',       'Electronics',     'Lecture Hall 4',        '2026-12-04', 'open'),
 (3, 'found', 'Keys with red tag',       'Three keys on a ring with a red fabric tag.',                 'Keys',            'Parking area',          '2026-12-02', 'open'),
 (2, 'lost',  'Data Structures textbook','Hardcover with handwritten notes inside the front cover.',     'Books',           'Main Library',          '2026-12-01', 'open');

INSERT INTO claims (report_id, claimant_id, proof_text, status) VALUES
 (3, 2, 'It has a laptop sleeve, a blue notebook and a pencil case with a broken zip.', 'pending');

INSERT INTO notifications (user_id, message) VALUES
 (2, 'Your claim for "Black backpack" is waiting for admin review.'),
 (1, 'New claim submitted for "Black backpack".');

INSERT INTO audit_logs (actor_id, action, detail) VALUES
 (2, 'claim_created', 'Claim on report 3');

COMMIT;
