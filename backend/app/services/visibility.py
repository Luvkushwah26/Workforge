"""Apply the same object visibility to shared lists as to resource details."""
from sqlalchemy import or_, select
from app.models.resources import KnowledgeArticle
from app.models.team import Attendance, AttendanceCorrection, Employee, LeaveRequest
from app.services.resources import article_visibility


def restrict_entities(query, entity_type, entity_id, user, permissions, *, private_employee=False):
    own_employees = select(Employee.id).where(Employee.user_id == user.id)
    if private_employee and "employees.manage" not in permissions:
        query = query.where(or_(entity_type != "employee", entity_id.in_(own_employees)))
    for name, model, manage in (("attendance", Attendance, "attendance.manage"), ("attendance_correction", AttendanceCorrection, "attendance.manage"), ("leave_request", LeaveRequest, "leave.manage")):
        if manage not in permissions:
            ids = select(model.id).where(model.employee_id.in_(own_employees))
            query = query.where(or_(entity_type != name, entity_id.in_(ids)))
    visible_articles = select(KnowledgeArticle.id).where(article_visibility(user, permissions))
    return query.where(or_(entity_type != "knowledge_article", entity_id.in_(visible_articles)))
