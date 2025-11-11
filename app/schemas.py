from pydantic import BaseModel, Field, EmailStr

class ContactBase(BaseModel):
    name: str = Field(..., min_length=1, description="姓名")
    phone: str = Field(..., pattern=r"^\d{6,15}$", description="手机号（6-15位数字）")
    email: EmailStr | None = Field(default=None, description="邮箱（可选）")

class ContactCreate(ContactBase):
    model_config = {"title": "联系人创建请求"}

class ContactUpdate(ContactBase):
    model_config = {"title": "联系人更新请求"}

class ContactOut(ContactBase):
    id: int
    created_at: str | None = None
    updated_at: str | None = None
    model_config = {
        "title": "联系人返回结果",
        "from_attributes": True,
    }