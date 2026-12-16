-- Optional sample data for manual demos.
INSERT INTO tasks (title, description, completed, priority, due_date, created_at, updated_at) VALUES
  ('Write status report', 'Weekly report for the team', FALSE, 'HIGH', DATEADD('DAY', 3, CURRENT_DATE), CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
  ('Fix login bug', 'Users locked out after timeout', FALSE, 'HIGH', DATEADD('DAY', -5, CURRENT_DATE), CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
  ('Buy milk', NULL, TRUE, 'LOW', NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
