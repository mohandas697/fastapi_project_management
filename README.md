# FastAPI Project Management System

A complete FastAPI backend with user authentication, role-based authorization, CRUD operations, and CSV upload system for task management.


### 1. Clone Repository

```bash
git clone https://github.com/mohandas697/fastapi_project_management.git
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Setup PostgreSQL

```bash
# Login to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE projectdb;

# Exit
\q
```

### 5. Configure Environment

Create `.env` file in project root:

```env
DATABASE_URL=postgresql+psycopg2://postgres:password@localhost:5432/projectdb
SECRET_KEY=09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
REFRESH_TOKEN_EXPIRE_DAYS=7
```

**Generate a secure SECRET_KEY:**
```bash
openssl rand -hex 32
```

### 6. Initialize Database

```bash
# Initialize Alembic
alembic init alembic

# Create initial migration
alembic revision --autogenerate -m "Initial migration"

# Apply migrations
alembic upgrade head
```

### 7. Create Admin User

```bash
python scripts/create_admin.py
```

**Default Admin Credentials:**
- Email: `admin@example.com`
- Password: `admin123`

### 8. Run Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **Swagger UI:** http://localhost:8000/docs

## Project Structure

```
fastapi-project/
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI application
│   ├── database.py                  # Database connection
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py                  # User model
│   │   ├── project.py               # Project model
│   │   └── task.py                  # Task model
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py                  # User schemas
│   │   ├── project.py               # Project schemas
│   │   ├── task.py                  # Task schemas
│   │   └── token.py                 # Token schemas
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                  # Dependencies
│   │   └── endpoints/
│   │       ├── __init__.py
│   │       ├── auth.py              # Authentication endpoints
│   │       ├── users.py             # User endpoints
│   │       ├── projects.py          # Project endpoints
│   │       └── tasks.py             # Task endpoints
│   ├── core/
│   │   ├── __init__.py
│   │   ├── security.py              # Security utilities
│   │   └── config.py                # Configuration
│   └── utils/
│       ├── __init__.py
│       └── csv_processor.py         # CSV processing
├── alembic/
│   ├── versions/
│   └── env.py
├── scripts/
│   └── create_admin.py              # Admin creation script
├── uploads/                          # Temporary CSV uploads
├── errors/                           # Error CSV files
├── requirements.txt
├── .env
├── alembic.ini
└── README.md
```

## Database Schema

### Users Table
| Column | Type | Constraints |
|--------|------|-------------|
| id | Integer | Primary Key |
| name | String(100) | Not Null |
| email | String(100) | Unique, Not Null |
| password_hash | String(255) | Not Null |
| role | Enum | Admin/User |
| refresh_token | String(500) | Nullable |
| created_at | DateTime | Auto |

### Projects Table
| Column | Type | Constraints |
|--------|------|-------------|
| id | Integer | Primary Key |
| name | String(200) | Not Null |
| description | Text | Nullable |
| created_by | Integer | FK -> Users |
| created_at | DateTime | Auto |
| updated_at | DateTime | Auto |

### Tasks Table
| Column | Type | Constraints |
|--------|------|-------------|
| id | Integer | Primary Key |
| project_id | Integer | FK -> Projects |
| title | String(200) | Not Null |
| description | Text | Nullable |
| status | Enum | pending/in_progress/completed/cancelled |
| assigned_to | Integer | FK -> Users |
| created_at | DateTime | Auto |
| updated_at | DateTime | Auto |

### Project_Users (Many-to-Many)
| Column | Type | Constraints |
|--------|------|-------------|
| project_id | Integer | FK -> Projects |
| user_id | Integer | FK -> Users |

## API Documentation

### Authentication Endpoints

#### Register User
```http
POST /api/auth/register
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com",
  "password": "securepass123",
  "role": "User"
}
```

#### Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "email": "john@example.com",
  "password": "securepass123"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGc...",
  "refresh_token": "eyJhbGc...",
  "token_type": "bearer"
}
```

#### Refresh Token
```http
POST /api/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGc..."
}
```

#### Get Current User
```http
GET /api/auth/me
Authorization: Bearer <access_token>
```

### User Endpoints (Admin Only)

#### List All Users
```http
GET /api/users
Authorization: Bearer <admin_access_token>
```

#### Get User by ID
```http
GET /api/users/{user_id}
Authorization: Bearer <admin_access_token>
```

#### Update User
```http
PUT /api/users/{user_id}
Authorization: Bearer <admin_access_token>
Content-Type: application/json

{
  "name": "Updated Name",
  "role": "Admin"
}
```

#### Delete User
```http
DELETE /api/users/{user_id}
Authorization: Bearer <admin_access_token>
```

### Project Endpoints

#### Create Project (Admin Only)
```http
POST /api/projects
Authorization: Bearer <admin_access_token>
Content-Type: application/json

{
  "name": "New Project",
  "description": "Project description"
}
```

#### List Projects
```http
GET /api/projects
Authorization: Bearer <access_token>
```
- **Admin:** Returns all projects
- **User:** Returns only assigned projects

#### Get Project
```http
GET /api/projects/{project_id}
Authorization: Bearer <access_token>
```

#### Update Project (Admin Only)
```http
PUT /api/projects/{project_id}
Authorization: Bearer <admin_access_token>
Content-Type: application/json

{
  "name": "Updated Project Name",
  "description": "Updated description"
}
```

#### Delete Project (Admin Only)
```http
DELETE /api/projects/{project_id}
Authorization: Bearer <admin_access_token>
```

#### Assign Users to Project (Admin Only)
```http
POST /api/projects/{project_id}/assign
Authorization: Bearer <admin_access_token>
Content-Type: application/json

{
  "user_ids": [1, 2, 3]
}
```

### Task Endpoints

#### Create Task
```http
POST /api/tasks
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "project_id": 1,
  "title": "New Task",
  "description": "Task description",
  "status": "pending",
  "assigned_to": 2
}
```

#### List Tasks
```http
GET /api/tasks
Authorization: Bearer <access_token>
```
- **Admin:** Returns all tasks
- **User:** Returns only assigned tasks

#### Get Task
```http
GET /api/tasks/{task_id}
Authorization: Bearer <access_token>
```

#### Update Task
```http
PUT /api/tasks/{task_id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "title": "Updated Task",
  "status": "in_progress"
}
```

#### Delete Task
```http
DELETE /api/tasks/{task_id}
Authorization: Bearer <access_token>
```

#### Upload CSV (Admin Only)
```http
POST /api/tasks/upload-csv
Authorization: Bearer <admin_access_token>
Content-Type: multipart/form-data

file: tasks.csv
```

**CSV Format:**
```csv
project_id,title,description,status,assigned_to_email
1,Task 1,Description 1,pending,user@example.com
1,Task 2,Description 2,in_progress,admin@example.com
```

**Response:**
```json
{
  "message": "CSV processed successfully",
  "total_rows": 10,
  "successful": 8,
  "failed": 2,
  "error_file": "task_errors_20240107_143022.csv"
}
```

#### Download Error CSV
```http
GET /api/tasks/download-errors/{filename}
Authorization: Bearer <admin_access_token>
```

## CSV Upload Details

### CSV Format Requirements

The CSV must contain these columns:
- `project_id` - Must be a valid project ID
- `title` - Required, max 200 characters
- `description` - Optional
- `status` - Must be: pending, in_progress, completed, or cancelled
- `assigned_to_email` - Must be a valid user email

### Validation Rules

1. **project_id:** Must exist in database
2. **title:** Required, 1-200 characters
3. **status:** Must match allowed values
4. **assigned_to_email:** Must match existing user

### Error Handling

Invalid rows are saved to an error CSV with:
- `row_number` - Line number in original CSV
- `field` - Field that failed validation
- `error_message` - Specific error description
- `raw_value` - Original value from CSV

### Example CSV

```csv
project_id,title,description,status,assigned_to_email
1,Implement login,Create user auth system,pending,dev@example.com
1,Setup database,Configure PostgreSQL,in_progress,admin@example.com
2,Write tests,Unit and integration tests,pending,qa@example.com
```

## Testing with cURL

### 1. Register User
```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test User",
    "email": "test@example.com",
    "password": "password123",
    "role": "User"
  }'
```

### 2. Login
```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "admin123"
  }'
```

Save the `access_token` from response.

### 3. Create Project
```bash
curl -X POST "http://localhost:8000/api/projects" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Project",
    "description": "A test project"
  }'
```

### 4. Upload CSV
```bash
curl -X POST "http://localhost:8000/api/tasks/upload-csv" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "file=@tasks.csv"
```

## Role-Based Access Control

### Admin Permissions
- ✅ Create, read, update, delete all projects
- ✅ Create, read, update, delete all tasks
- ✅ Manage users
- ✅ Assign users to projects
- ✅ Upload CSV files

### User Permissions
- ✅ View assigned projects only
- ✅ View and manage assigned tasks only
- ❌ Cannot create/delete projects
- ❌ Cannot manage other users
- ❌ Cannot upload CSV files

## Development

### Creating New Migrations

```bash
# After model changes
alembic revision --autogenerate -m "Description of changes"

# Apply migration
alembic upgrade head

# Rollback
alembic downgrade -1
```



### Migration Issues
```bash
# Reset database (WARNING: Deletes all data)
alembic downgrade base
alembic upgrade head
```


