SELECT rolname FROM pg_roles WHERE rolname NOT LIKE 'pg_%' ORDER BY rolname;

BEGIN;
SET ROLE role_customer;
SELECT current_user;
SELECT * FROM rooms LIMIT 1;
ROLLBACK;
RESET ROLE;

BEGIN;
SET ROLE role_admin;
SELECT current_user;
SELECT * FROM bookings LIMIT 1;
ROLLBACK;
RESET ROLE;