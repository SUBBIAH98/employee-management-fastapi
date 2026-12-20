from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate, EmployeePage, EmployeeUpdate

def create_employee(db: Session, employee: EmployeeCreate) -> Employee:
    employee = Employee(**employee.model_dump())
    db.add(employee)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee with this email already exists.",
        ) from e
    db.refresh(employee)
    return employee

def list_employees(
    db: Session,
    search: str | None = None,
    department: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 10,
) -> EmployeePage:
    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Employee.full_name.ilike(pattern),
                Employee.email.ilike(pattern),
                Employee.role_title.ilike(pattern)
            )
        )
    if department:
        filters.append(Employee.department.ilike(department.strip()))
    if is_active is not None:
        filters.append(Employee.is_active == is_active)

    count_stmt = select(func.count()).select_from(Employee).where(*filters)
    total = db.scalar(count_stmt) or 0

    item_stmt = (
        select(Employee)
        .where(*filters)
        .order_by(Employee.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(db.scalars(item_stmt).all())

    return EmployeePage(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )

def get_employee(db: Session, employee_id: int) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee {employee_id} not found.",
        )
    return employee

def update_employee(db: Session, employee_id: int, payload: EmployeeUpdate) -> Employee:
    employee = get_employee(db, employee_id)
    for field, value in payload.model_dump().items():
        setattr(employee, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An employee with this email already exists.",
        ) from exc
    db.refresh(employee)
    return employee

def delete_employee(db: Session, employee_id: int) -> None:
    employee = get_employee(db, employee_id)
    db.delete(employee)
    db.commit()