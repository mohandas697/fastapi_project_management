from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from typing import List
import os
import shutil
from datetime import datetime
from app.database import get_db
from app.models.user import User, RoleEnum
from app.models.task import Task
from app.models.project import Project
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse, CSVUploadResponse
from app.api.deps import get_current_user, get_current_admin
from app.utils.csv_processor import CSVTaskProcessor
from app.core.config import settings

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])

def process_csv_in_background(file_path: str, db_url: str):
    """
    This function runs in the background AFTER the API returns a response.
    It creates its own database session.
    """
    # Create new database connection for background task
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    
    try:
        print(f"[BACKGROUND] Starting CSV processing: {file_path}")
        
        # Process the CSV
        processor = CSVTaskProcessor(db, file_path)
        result = processor.process()
        
        if result['success']:
            print(f"[BACKGROUND]  Success! Total: {result['total_rows']}, "
                  f"Successful: {result['successful']}, Failed: {result['failed']}")
            if result.get('error_file'):
                print(f"[BACKGROUND] Error file created: {result['error_file']}")
        else:
            print(f"[BACKGROUND]  Processing failed: {result.get('error')}")
        
    except Exception as e:
        print(f"[BACKGROUND]  Exception occurred: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Always close database connection
        db.close()
        
        # Clean up the uploaded file
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"[BACKGROUND]   Cleaned up file: {file_path}")
        except Exception as e:
            print(f"[BACKGROUND]   Could not delete file: {e}")



@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check if project exists
    project = db.query(Project).filter(Project.id == task_data.project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check permissions
    if current_user.role != RoleEnum.ADMIN:
        if project not in current_user.assigned_projects:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to create tasks in this project"
            )
    
    # Check if assigned user exists
    if task_data.assigned_to:
        assigned_user = db.query(User).filter(User.id == task_data.assigned_to).first()
        if not assigned_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assigned user not found"
            )
    
    new_task = Task(
        project_id=task_data.project_id,
        title=task_data.title,
        description=task_data.description,
        status=task_data.status,
        assigned_to=task_data.assigned_to
    )
    
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task


@router.get("", response_model=List[TaskResponse])
def list_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role == RoleEnum.ADMIN:
        tasks = db.query(Task).all()
    else:
        # Users can only see tasks assigned to them or in their projects
        tasks = db.query(Task).filter(Task.assigned_to == current_user.id).all()
    
    return tasks


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permissions
    if current_user.role != RoleEnum.ADMIN:
        if task.assigned_to != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this task"
            )
    
    return task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permissions
    if current_user.role != RoleEnum.ADMIN:
        if task.assigned_to != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this task"
            )
    
    # Update fields
    if task_data.title is not None:
        task.title = task_data.title
    if task_data.description is not None:
        task.description = task_data.description
    if task_data.status is not None:
        task.status = task_data.status
    if task_data.assigned_to is not None:
        # Check if user exists
        user = db.query(User).filter(User.id == task_data.assigned_to).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assigned user not found"
            )
        task.assigned_to = task_data.assigned_to
    
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permissions
    if current_user.role != RoleEnum.ADMIN:
        if task.assigned_to != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to delete this task"
            )
    
    db.delete(task)
    db.commit()
    return None



@router.post("/upload-csv", response_model=CSVUploadResponse)
async def upload_csv(
    background_tasks: BackgroundTasks, 
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_admin)
):
    """
    Upload CSV file for bulk task creation.
    File is processed in the background - response returns immediately.
    """
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV files are allowed"
        )
    
    # Create upload directory if it doesn't exist
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    # Save uploaded file with timestamp to avoid conflicts
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    saved_filename = f'tasks_{timestamp}_{file.filename}'
    file_path = os.path.join(settings.UPLOAD_DIR, saved_filename)
    
    try:
        with open(file_path, 'wb') as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    background_tasks.add_task(
        process_csv_in_background,
        file_path=file_path,
        db_url=settings.DATABASE_URL
    )
    
    return CSVUploadResponse(
        message="CSV uploaded successfully and is being processed in the background",
        total_rows=0,  
        successful=0,  
        failed=0,  
        error_file=None  
    )


@router.get("/download-errors/{filename}")
def download_error_csv(
    filename: str,
    current_user: User = Depends(get_current_admin)
):
    """
    Download error CSV file generated during CSV processing.
    """
    file_path = os.path.join(settings.ERROR_DIR, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Error file not found"
        )
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='text/csv'
    )