INSERT INTO users (username, password_hash, role)
VALUES
    ('teacher', '8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918', 'teacher'),
    ('student', '2bb80d537b1da3e38bd30361aa855686bde0ba98a3e1dc6d6f3789d4f20b8', 'student'),
    ('admin', '8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918', 'admin')
ON CONFLICT (username) DO NOTHING;

INSERT INTO grades (student_id, subject, grade)
SELECT id, 'Databases', 85
FROM users
WHERE username = 'student'
AND NOT EXISTS (
    SELECT 1 FROM grades WHERE subject = 'Databases'
);
