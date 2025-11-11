from sqlalchemy import select, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from .models import Contact
from .schemas import ContactCreate, ContactUpdate

async def create_contact(db: AsyncSession, data: ContactCreate) -> Contact:
    obj = Contact(name=data.name, phone=data.phone, email=data.email)
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj

async def get_contact(db: AsyncSession, contact_id: int) -> Contact | None:
    res = await db.execute(select(Contact).where(Contact.id == contact_id))
    return res.scalar_one_or_none()

async def list_contacts(db: AsyncSession, keyword: str = "") -> list[Contact]:
    stmt = select(Contact).order_by(Contact.id.desc())
    if keyword:
        kw = f"%{keyword}%"
        stmt = stmt.where(or_(Contact.name.like(kw), Contact.phone.like(kw)))
    res = await db.execute(stmt)
    return list(res.scalars().all())

async def update_contact(db: AsyncSession, contact_id: int, data: ContactUpdate) -> Contact | None:
    obj = await get_contact(db, contact_id)
    if not obj:
        return None
    obj.name = data.name
    obj.phone = data.phone
    obj.email = data.email
    await db.commit()
    await db.refresh(obj)
    return obj

async def delete_contact(db: AsyncSession, contact_id: int) -> bool:
    obj = await get_contact(db, contact_id)
    if not obj:
        return False
    await db.delete(obj)
    await db.commit()
    return True

async def stats_summary(db: AsyncSession) -> dict:
    # 基于日期的粗略统计（按本地时区转字符串比较）
    # SQLite 没有时区，简化处理：以当天日期字符串对比
    res_total = await db.execute(select(func.count()).select_from(Contact))
    total = res_total.scalar() or 0
    return {"total": total, "today": "-", "updated": "-"}