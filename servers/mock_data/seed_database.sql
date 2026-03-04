-- AgentDesk Demo Database
-- A fictional company's project management data

-- Departments
CREATE TABLE IF NOT EXISTS departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    head VARCHAR(100),
    budget DECIMAL(12,2),
    created_at TIMESTAMP DEFAULT NOW()
);

INSERT INTO departments (name, head, budget) VALUES
('Engineering', 'Priya Sharma', 500000.00),
('Product', 'Sarah Chen', 200000.00),
('Design', 'Mike Torres', 150000.00),
('Data Science', 'Rachel Kim', 300000.00),
('Operations', 'David Park', 250000.00);

-- Employees
CREATE TABLE IF NOT EXISTS employees (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    department_id INTEGER REFERENCES departments(id),
    role VARCHAR(100),
    hire_date DATE,
    is_active BOOLEAN DEFAULT true
);

INSERT INTO employees (name, email, department_id, role, hire_date) VALUES
('Aswitha Bukka', 'aswitha@company.com', 1, 'Senior Software Engineer', '2024-06-15'),
('Sarah Chen', 'sarah.chen@company.com', 2, 'Product Manager', '2023-03-01'),
('John Lee', 'john.lee@company.com', 1, 'Backend Engineer', '2024-01-10'),
('Mike Torres', 'mike.torres@company.com', 3, 'Senior Designer', '2023-08-20'),
('Priya Sharma', 'priya.sharma@company.com', 1, 'Engineering Manager', '2022-11-01'),
('Rachel Kim', 'rachel.kim@company.com', 4, 'Security Engineer', '2024-04-05'),
('Alex Rivera', 'alex.rivera@company.com', 1, 'Frontend Engineer', '2024-09-01'),
('Lisa Wang', 'lisa.wang@company.com', 4, 'Data Analyst', '2024-07-15'),
('David Park', 'david.park@company.com', 5, 'Operations Lead', '2023-01-20'),
('Emma Johnson', 'emma.johnson@company.com', 2, 'Associate PM', '2025-01-05');

-- Projects
CREATE TABLE IF NOT EXISTS projects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    department_id INTEGER REFERENCES departments(id),
    lead_id INTEGER REFERENCES employees(id),
    status VARCHAR(50) DEFAULT 'active',
    priority VARCHAR(20) DEFAULT 'medium',
    start_date DATE,
    target_end_date DATE,
    created_at TIMESTAMP DEFAULT NOW()
);

INSERT INTO projects (name, description, department_id, lead_id, status, priority, start_date, target_end_date) VALUES
('Feature X', 'New batch processing API with real-time data pipeline', 1, 1, 'active', 'high', '2026-02-01', '2026-04-15'),
('API Gateway', 'Centralized API gateway with rate limiting and auth', 1, 3, 'active', 'high', '2026-02-15', '2026-05-01'),
('Dashboard v2', 'Redesigned analytics dashboard with real-time charts', 3, 4, 'active', 'medium', '2026-01-15', '2026-03-30'),
('Auth Refactor', 'Modernize authentication system — OAuth 2.0 + PKCE', 1, 1, 'completed', 'high', '2026-01-01', '2026-02-28'),
('Mobile App', 'React Native mobile app for core product features', 1, 7, 'planning', 'medium', '2026-04-01', '2026-07-30'),
('Data Pipeline v2', 'Migrate ETL pipeline to streaming architecture', 4, 8, 'active', 'medium', '2026-02-01', '2026-05-15'),
('Security Audit', 'Comprehensive security audit of all public endpoints', 4, 6, 'active', 'high', '2026-02-15', '2026-03-15');

-- Tasks
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    title VARCHAR(300) NOT NULL,
    description TEXT,
    project_id INTEGER REFERENCES projects(id),
    assignee_id INTEGER REFERENCES employees(id),
    status VARCHAR(50) DEFAULT 'todo',
    priority VARCHAR(20) DEFAULT 'medium',
    story_points INTEGER,
    sprint VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP
);

INSERT INTO tasks (title, project_id, assignee_id, status, priority, story_points, sprint, completed_at) VALUES
-- Sprint 13 completed tasks
('Implement OAuth 2.0 PKCE flow', 4, 1, 'completed', 'high', 5, 'Sprint 13', '2026-02-25 10:00:00'),
('Add refresh token rotation', 4, 1, 'completed', 'high', 3, 'Sprint 13', '2026-02-26 14:00:00'),
('Search API v2 — full-text search', 1, 3, 'completed', 'high', 5, 'Sprint 13', '2026-02-27 11:00:00'),
('Dashboard performance optimization', 3, 7, 'completed', 'medium', 3, 'Sprint 13', '2026-02-27 16:00:00'),
('Fix pagination bug in user list', 1, 3, 'completed', 'low', 1, 'Sprint 13', '2026-02-24 09:00:00'),
('Update error codes documentation', 1, 1, 'completed', 'low', 1, 'Sprint 13', '2026-02-25 15:00:00'),
-- Sprint 13 carried over
('Notification system — email templates', 1, 7, 'in_progress', 'medium', 3, 'Sprint 13', NULL),
('Mobile nav responsive fix', 3, 4, 'todo', 'low', 1, 'Sprint 13', NULL),
-- Sprint 14 tasks (current)
('Feature X — batch API endpoint', 1, 1, 'in_progress', 'high', 5, 'Sprint 14', NULL),
('Feature X — data validation layer', 1, 1, 'todo', 'high', 3, 'Sprint 14', NULL),
('Feature X — rate limiting', 1, 3, 'todo', 'high', 3, 'Sprint 14', NULL),
('API Gateway — auth middleware', 2, 3, 'in_progress', 'high', 5, 'Sprint 14', NULL),
('API Gateway — rate limiter design', 2, 3, 'todo', 'high', 3, 'Sprint 14', NULL),
('Dashboard v2 — real-time charts', 3, 4, 'in_progress', 'medium', 5, 'Sprint 14', NULL),
('Security audit — XSS fix (profile)', 7, 6, 'in_progress', 'high', 2, 'Sprint 14', NULL),
('Security audit — CSRF fix (settings)', 7, 6, 'todo', 'high', 2, 'Sprint 14', NULL),
-- Completed in February
('Set up CI/CD pipeline', 1, 1, 'completed', 'high', 3, 'Sprint 11', '2026-02-05 10:00:00'),
('Database schema migration', 1, 3, 'completed', 'high', 5, 'Sprint 11', '2026-02-07 14:00:00'),
('User profile API', 1, 7, 'completed', 'medium', 3, 'Sprint 12', '2026-02-14 11:00:00'),
('Onboarding flow redesign', 3, 4, 'completed', 'medium', 5, 'Sprint 12', '2026-02-17 16:00:00'),
('Data pipeline monitoring', 6, 8, 'completed', 'medium', 3, 'Sprint 12', '2026-02-18 09:00:00'),
('Add structured logging', 1, 1, 'completed', 'medium', 2, 'Sprint 12', '2026-02-13 15:00:00'),
('Load testing framework', 1, 6, 'completed', 'medium', 3, 'Sprint 12', '2026-02-19 11:00:00');

-- Meetings (for cross-referencing with calendar)
CREATE TABLE IF NOT EXISTS meetings (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    meeting_date DATE NOT NULL,
    duration_minutes INTEGER,
    organizer_id INTEGER REFERENCES employees(id),
    attendee_count INTEGER,
    meeting_type VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Seed with February meeting data for analytics
INSERT INTO meetings (title, meeting_date, duration_minutes, organizer_id, attendee_count, meeting_type) VALUES
-- Week 1
('Daily Standup', '2026-02-02', 15, 1, 6, 'standup'),
('Sprint Planning', '2026-02-02', 90, 1, 8, 'planning'),
('Daily Standup', '2026-02-03', 15, 1, 6, 'standup'),
('1:1 Priya/Aswitha', '2026-02-03', 30, 5, 2, 'one_on_one'),
('Daily Standup', '2026-02-04', 15, 1, 6, 'standup'),
('Design Review', '2026-02-04', 60, 4, 5, 'review'),
('Daily Standup', '2026-02-05', 15, 1, 6, 'standup'),
('Daily Standup', '2026-02-06', 15, 1, 6, 'standup'),
('Team Retro', '2026-02-06', 60, 5, 8, 'retrospective'),
-- Week 2
('Daily Standup', '2026-02-09', 15, 1, 6, 'standup'),
('Daily Standup', '2026-02-10', 15, 1, 6, 'standup'),
('1:1 Priya/Aswitha', '2026-02-10', 30, 5, 2, 'one_on_one'),
('Architecture Review', '2026-02-10', 90, 3, 5, 'review'),
('Daily Standup', '2026-02-11', 15, 1, 6, 'standup'),
('Stakeholder Update', '2026-02-11', 60, 2, 10, 'presentation'),
('Daily Standup', '2026-02-12', 15, 1, 6, 'standup'),
('Daily Standup', '2026-02-13', 15, 1, 6, 'standup'),
-- Week 3
('Daily Standup', '2026-02-16', 15, 1, 6, 'standup'),
('Sprint Planning', '2026-02-16', 90, 1, 8, 'planning'),
('Daily Standup', '2026-02-17', 15, 1, 6, 'standup'),
('1:1 Priya/Aswitha', '2026-02-17', 30, 5, 2, 'one_on_one'),
('Daily Standup', '2026-02-18', 15, 1, 6, 'standup'),
('Cross-Team Sync', '2026-02-18', 60, 5, 12, 'sync'),
('Daily Standup', '2026-02-19', 15, 1, 6, 'standup'),
('Daily Standup', '2026-02-20', 15, 1, 6, 'standup'),
('Sprint Demo', '2026-02-20', 60, 1, 10, 'demo'),
-- Week 4
('Daily Standup', '2026-02-23', 15, 1, 6, 'standup'),
('Daily Standup', '2026-02-24', 15, 1, 6, 'standup'),
('1:1 Priya/Aswitha', '2026-02-24', 30, 5, 2, 'one_on_one'),
('Security Review', '2026-02-24', 60, 6, 4, 'review'),
('Daily Standup', '2026-02-25', 15, 1, 6, 'standup'),
('All Hands', '2026-02-25', 60, 5, 45, 'all_hands'),
('Daily Standup', '2026-02-26', 15, 1, 6, 'standup'),
('Daily Standup', '2026-02-27', 15, 1, 6, 'standup'),
('Sprint Retro', '2026-02-27', 60, 5, 8, 'retrospective');

-- Create a read-only user for the MCP server
-- (In production, the database server would connect as this user)
-- DO NOT GRANT INSERT/UPDATE/DELETE privileges
