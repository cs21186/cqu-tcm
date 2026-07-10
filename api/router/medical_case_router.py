"""
教学病例 API 路由

接口：
  GET    /api/v1/medical-cases             病例列表（管理员看全部，用户看自己）
  GET    /api/v1/medical-cases/{id}        病例详情
  POST   /api/v1/medical-cases             创建病例
  PUT    /api/v1/medical-cases/{id}        更新病例
  DELETE /api/v1/medical-cases/{id}        删除病例
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from db.session import get_db
from config.security import get_optional_user, _parse_user
from db.models.medical_case_model import MedicalCase
from api.response import success, created, paginated, not_found, deleted

router = APIRouter(prefix="/api/v1/medical-cases", tags=["教学病例"])


@router.get("/users", summary="用户病例汇总")
async def user_case_summary(db: Session = Depends(get_db)):
    """返回按用户分组的病例统计"""
    rows = db.execute(text("""
        SELECT mc.created_by, COALESCE(u.username, '游客') AS username,
               COUNT(mc.id) AS case_count,
               MAX(mc.created_at) AS last_active
        FROM medical_cases mc
        LEFT JOIN users u ON mc.created_by = u.id
        WHERE mc.is_deleted = 0
        GROUP BY mc.created_by, u.username
        ORDER BY last_active DESC
    """)).fetchall()
    result = [{"user_id": r[0], "username": r[1], "case_count": r[2],
               "last_active": str(r[3]) if r[3] else None} for r in rows]
    return success(result)


@router.get("", summary="病例列表")
async def list_cases(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = Query(None),
    user_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_optional_user),
):
    """管理员查看全部病例，普通用户只看自己的"""
    q = db.query(MedicalCase).filter(MedicalCase.is_deleted == False)

    # 非管理员只能看自己的
    if current_user and current_user.get("role") != "admin":
        q = q.filter(MedicalCase.created_by == current_user["user_id"])
    elif user_id:
        q = q.filter(MedicalCase.created_by == user_id)

    if keyword:
        q = q.filter(
            MedicalCase.title.contains(keyword) |
            MedicalCase.chief_complaint.contains(keyword) |
            MedicalCase.syndrome_diagnosis.contains(keyword)
        )

    total = q.count()
    items = q.order_by(MedicalCase.id.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    result = []
    for case in items:
        d = {
            "id": case.id,
            "title": case.title,
            "chief_complaint": case.chief_complaint,
            "syndrome_diagnosis": case.syndrome_diagnosis,
            "disease_diagnosis": case.disease_diagnosis,
            "treatment_principle": case.treatment_principle,
            "prescription_id": case.prescription_id,
            "prescription_custom": case.prescription_custom,
            "herbs_detail": case.herbs_detail,
            "case_discussion": case.case_discussion,
            "tags": case.tags,
            "difficulty": case.difficulty or "medium",
            "is_published": case.is_published,
            "view_count": case.view_count or 0,
            "created_by": case.created_by,
            "created_at": str(case.created_at) if case.created_at else None,
        }
        # 补充用户名
        if case.created_by:
            user_row = db.execute(
                text(
                    f"SELECT username FROM users WHERE id = {case.created_by}"
                )
            ).fetchone()
            d["username"] = user_row[0] if user_row else ""
        else:
            d["username"] = "游客"
        result.append(d)

    return paginated(result, total, page, page_size)


@router.get("/{case_id}", summary="病例详情")
async def get_case(case_id: int, db: Session = Depends(get_db)):
    case = db.query(MedicalCase).filter(
        MedicalCase.id == case_id,
        MedicalCase.is_deleted == False,
    ).first()
    if not case:
        return not_found("病例不存在")

    # 增加浏览次数
    case.view_count = (case.view_count or 0) + 1
    db.commit()

    username = ""
    if case.created_by:
        row = db.execute(
            text(
                f"SELECT username FROM users WHERE id = {case.created_by}"
            )
        ).fetchone()
        username = row[0] if row else ""

    return success({
        "id": case.id,
        "title": case.title,
        "chief_complaint": case.chief_complaint,
        "present_illness": case.present_illness,
        "past_history": case.past_history,
        "physical_exam": case.physical_exam,
        "tongue_pulse": case.tongue_pulse,
        "auxiliary_exam": case.auxiliary_exam,
        "syndrome_diagnosis": case.syndrome_diagnosis,
        "disease_diagnosis": case.disease_diagnosis,
        "treatment_principle": case.treatment_principle,
        "prescription_id": case.prescription_id,
        "prescription_custom": case.prescription_custom,
        "herbs_detail": case.herbs_detail,
        "follow_up": case.follow_up,
        "case_discussion": case.case_discussion,
        "tags": case.tags,
        "difficulty": case.difficulty,
        "is_published": case.is_published,
        "view_count": case.view_count,
        "created_by": case.created_by,
        "username": username,
        "created_at": str(case.created_at) if case.created_at else None,
    })


@router.post("", summary="创建病例")
async def create_case(
    req: Request,
    db: Session = Depends(get_db),
):
    """创建教学病例（自动记录创建人）"""
    body = await req.json()
    auth_header = req.headers.get("authorization")
    user = _parse_user(auth_header)

    case = MedicalCase(
        title=body.get("title", "未命名病例"),
        chief_complaint=body.get("chief_complaint"),
        present_illness=body.get("present_illness"),
        past_history=body.get("past_history"),
        physical_exam=body.get("physical_exam"),
        tongue_pulse=body.get("tongue_pulse"),
        auxiliary_exam=body.get("auxiliary_exam"),
        syndrome_diagnosis=body.get("syndrome_diagnosis"),
        disease_diagnosis=body.get("disease_diagnosis"),
        treatment_principle=body.get("treatment_principle"),
        prescription_id=body.get("prescription_id"),
        prescription_custom=body.get("prescription_custom"),
        herbs_detail=body.get("herbs_detail"),
        follow_up=body.get("follow_up"),
        case_discussion=body.get("case_discussion"),
        tags=body.get("tags"),
        difficulty=body.get("difficulty", "medium"),
        created_by=user["user_id"] if user else None,
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    return created({"id": case.id, "title": case.title}, msg="病例创建成功")


@router.put("/{case_id}", summary="更新病例")
async def update_case(case_id: int, req: Request, db: Session = Depends(get_db)):
    case = db.query(MedicalCase).filter(
        MedicalCase.id == case_id,
        MedicalCase.is_deleted == False,
    ).first()
    if not case:
        return not_found("病例不存在")

    body = await req.json()
    updatable = [
        "title", "chief_complaint", "present_illness", "past_history",
        "physical_exam", "tongue_pulse", "auxiliary_exam",
        "syndrome_diagnosis", "disease_diagnosis", "treatment_principle",
        "prescription_id", "prescription_custom", "herbs_detail",
        "follow_up", "case_discussion", "tags", "difficulty", "is_published",
    ]
    for field in updatable:
        if field in body:
            setattr(case, field, body[field])

    db.commit()
    return success({"id": case.id}, msg="病例已更新")


@router.delete("/{case_id}", summary="删除病例")
async def delete_case(case_id: int, db: Session = Depends(get_db)):
    case = db.query(MedicalCase).filter(
        MedicalCase.id == case_id,
        MedicalCase.is_deleted == False,
    ).first()
    if not case:
        return not_found("病例不存在")

    case.is_deleted = True
    db.commit()
    return deleted("病例已删除")
