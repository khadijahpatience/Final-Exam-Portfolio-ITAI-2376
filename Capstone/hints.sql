CREATE TABLE hints(topic TEXT PRIMARY KEY, body TEXT NOT NULL);
INSERT INTO hints VALUES
('addition', 'Start with the larger number and count up by the smaller number.'),
('subtraction', 'Count up from the smaller number to the larger one. The number of steps is the difference.'),
('multiplication', 'Think of equal groups. Add the same group size once for each group.');
