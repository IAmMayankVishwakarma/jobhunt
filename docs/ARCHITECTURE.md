# SYSTEM ARCHITECTURE

## Application Flow

1. app.py starts the application.
2. Database initializes.
3. Job sources fetch job listings.
4. Source modules normalize job data.
5. job_matcher.py calculates relevance scores.
6. get_match_category() classifies jobs.
7. Jobs passing the configured threshold are stored in SQLite.
8. Dashboard reads stored jobs and displays them.

## Module Responsibilities

### app.py
Main application entry point. Coordinates fetching, matching, filtering and saving.

### config.py
Central configuration for cities, roles, skills, thresholds and database paths.

### engine/job_matcher.py
Responsible for:
- Title classification
- Skill normalization
- Alias matching
- Relevance scoring
- Match categories

### sources/
Contains individual integrations for job-search platforms.

### database/db.py
Responsible for:
- SQLite connection
- Schema initialization
- Database migrations
- Job insertion and updates
- Job retrieval

### dashboard/
Responsible for displaying jobs and their application information.

## Data Flow

Job API → Source Normalization → Job Matcher → Score Filter → SQLite → Dashboard

## Database
Database: SQLite  
Path: database/jobs.db

Current jobs table fields:
- id
- external_id
- title
- company
- location
- description
- skills
- job_url
- source
- experience_required
- employment_type
- salary
- salary_min
- salary_max
- is_remote
- match_score
- match_category
- status
- created_at

Verify the actual schema before making database changes.