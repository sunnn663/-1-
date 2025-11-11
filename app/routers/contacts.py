from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_session
from .. import crud
from ..schemas import ContactCreate, ContactUpdate, ContactOut

router = APIRouter(prefix="/contacts", tags=["联系人"])

@router.get("", response_model=list[ContactOut], summary="联系人列表")
async def list_contacts(keyword: str = Query(default="", description="关键字（姓名或手机号）"), db: AsyncSession = Depends(get_session)):
    data = await crud.list_contacts(db, keyword=keyword)
    return data

@router.post("", response_model=ContactOut, status_code=status.HTTP_201_CREATED, summary="新建联系人")
async def create_contact(body: ContactCreate, db: AsyncSession = Depends(get_session)):
    obj = await crud.create_contact(db, body)
    return obj

@router.get("/{contact_id}", response_model=ContactOut, summary="获取联系人详情")
async def get_contact(contact_id: int, db: AsyncSession = Depends(get_session)):
    obj = await crud.get_contact(db, contact_id)
    if not obj:
        raise HTTPException(status_code=404, detail="联系人不存在")
    return obj

@router.put("/{contact_id}", response_model=ContactOut, summary="更新联系人")
async def update_contact(contact_id: int, body: ContactUpdate, db: AsyncSession = Depends(get_session)):
    obj = await crud.update_contact(db, contact_id, body)
    if not obj:
        raise HTTPException(status_code=404, detail="联系人不存在")
    return obj

@router.delete("/{contact_id}", summary="删除联系人")
async def delete_contact(contact_id: int, db: AsyncSession = Depends(get_session)):
    ok = await crud.delete_contact(db, contact_id)
    if not ok:
        raise HTTPException(status_code=404, detail="联系人不存在")
    return {"success": True}

# 可选统计接口，前端会优先调用；没有则前端会降级计算
@router.get("/../stats", include_in_schema=False)
async def stats_hidden():
    # 仅防止 /contacts/../stats 被错误访问
    return {"detail": "use /stats"}