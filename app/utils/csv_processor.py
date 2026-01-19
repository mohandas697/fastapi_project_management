import csv
import os
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.task import Task, TaskStatusEnum
from app.models.project import Project
from app.models.user import User
from app.core.config import settings


class CSVTaskProcessor:
    def __init__(self, db: Session, file_path: str):
        self.db = db
        self.file_path = file_path
        self.errors = []
        self.successful = 0
        self.failed = 0
        self.error_filename = None
        
    def validate_row(self, row: dict, row_number: int) -> tuple[bool, Task]:
        """Validate a single row and return (is_valid, task_or_none)"""
        errors_in_row = []
        
        # Validate project_id
        try:
            project_id = int(row.get('project_id', '').strip())
            project = self.db.query(Project).filter(Project.id == project_id).first()
            if not project:
                errors_in_row.append({
                    'row_number': row_number,
                    'field': 'project_id',
                    'error_message': 'Project does not exist',
                    'raw_value': row.get('project_id', '')
                })
        except (ValueError, AttributeError):
            errors_in_row.append({
                'row_number': row_number,
                'field': 'project_id',
                'error_message': 'Invalid project_id format',
                'raw_value': row.get('project_id', '')
            })
            project_id = None
        
        # Validate title
        title = row.get('title', '').strip()
        if not title:
            errors_in_row.append({
                'row_number': row_number,
                'field': 'title',
                'error_message': 'Title is required',
                'raw_value': row.get('title', '')
            })
        elif len(title) > 200:
            errors_in_row.append({
                'row_number': row_number,
                'field': 'title',
                'error_message': 'Title exceeds 200 characters',
                'raw_value': title
            })
        
        # Validate status
        status = row.get('status', '').strip().lower()
        valid_statuses = [s.value for s in TaskStatusEnum]
        if status and status not in valid_statuses:
            errors_in_row.append({
                'row_number': row_number,
                'field': 'status',
                'error_message': f'Invalid status. Must be one of: {", ".join(valid_statuses)}',
                'raw_value': row.get('status', '')
            })
            status = TaskStatusEnum.PENDING.value
        elif not status:
            status = TaskStatusEnum.PENDING.value
        
        # Validate assigned_to_email
        assigned_to = None
        assigned_to_email = row.get('assigned_to_email', '').strip()
        if assigned_to_email:
            user = self.db.query(User).filter(User.email == assigned_to_email).first()
            if not user:
                errors_in_row.append({
                    'row_number': row_number,
                    'field': 'assigned_to_email',
                    'error_message': 'User with this email does not exist',
                    'raw_value': assigned_to_email
                })
            else:
                assigned_to = user.id
        
        # Get description
        description = row.get('description', '').strip() or None
        
        # If there are errors, return them
        if errors_in_row:
            self.errors.extend(errors_in_row)
            return False, None
        
        # Create task object
        task = Task(
            project_id=project_id,
            title=title,
            description=description,
            status=TaskStatusEnum(status),
            assigned_to=assigned_to
        )
        
        return True, task
    
    def process(self) -> dict:
        """Process the CSV file and return results"""
        tasks_to_insert = []
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                
                # Check required columns
                required_columns = {'project_id', 'title', 'status', 'assigned_to_email'}
                if not required_columns.issubset(set(reader.fieldnames)):
                    missing = required_columns - set(reader.fieldnames)
                    return {
                        'success': False,
                        'error': f'Missing required columns: {", ".join(missing)}'
                    }
                
                for idx, row in enumerate(reader, start=2):  # Start at 2 (row 1 is header)
                    is_valid, task = self.validate_row(row, idx)
                    if is_valid:
                        tasks_to_insert.append(task)
                        self.successful += 1
                    else:
                        self.failed += 1
            
            # Insert valid tasks
            if tasks_to_insert:
                self.db.bulk_save_objects(tasks_to_insert)
                self.db.commit()
            
            # Create error CSV if there are errors
            error_file = None
            if self.errors:
                error_file = self._create_error_csv()
            
            return {
                'success': True,
                'total_rows': self.successful + self.failed,
                'successful': self.successful,
                'failed': self.failed,
                'error_file': error_file
            }
            
        except Exception as e:
            self.db.rollback()
            return {
                'success': False,
                'error': str(e)
            }
    
    def _create_error_csv(self) -> str:
        """Create CSV file with errors"""
        os.makedirs(settings.ERROR_DIR, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.error_filename = f'task_errors_{timestamp}.csv' 
        error_path = os.path.join(settings.ERROR_DIR, self.error_filename)
        
        with open(error_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['row_number', 'field', 'error_message', 'raw_value']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for error in self.errors:
                writer.writerow(error)
        
        return self.error_filename