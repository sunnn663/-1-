from datetime import datetime
from typing import List, Optional
import os, base64

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

# =========================
# 数据库（SQLite 异步）
# =========================
DATABASE_URL = "sqlite+aiosqlite:///./contacts.db"
engine: AsyncEngine = create_async_engine(DATABASE_URL, future=True, echo=False)
async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

async def init_db():
    create_sql = """
    CREATE TABLE IF NOT EXISTS contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT NOT NULL,
        email TEXT
    );
    """
    async with engine.begin() as conn:
        await conn.execute(text(create_sql))
        # 补列
        res = await conn.execute(text("PRAGMA table_info(contacts);"))
        cols = {row[1] for row in res.fetchall()}
        if "created_at" not in cols:
            try:
                await conn.execute(text("ALTER TABLE contacts ADD COLUMN created_at TEXT"))
            except Exception:
                pass
        if "updated_at" not in cols:
            try:
                await conn.execute(text("ALTER TABLE contacts ADD COLUMN updated_at TEXT"))
            except Exception:
                pass

# =========================
# 模型
# =========================
class ContactIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., pattern=r"^\d{6,15}$")
    email: Optional[EmailStr] = None

class ContactOut(ContactIn):
    id: int
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class Stats(BaseModel):
    total: int

# =========================
# 应用与静态资源
# =========================
APP_NAME = "孙晨恩的软工作业1"

app = FastAPI(title="Contacts API", version="1.1.6")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)

def write_text(path: str, content: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)

def write_bytes(path: str, data: bytes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)

def ensure_frontend_files():
    index_path = os.path.join(STATIC_DIR, "index.html")
    js_path = os.path.join(STATIC_DIR, "app.js")
    logo_svg = os.path.join(STATIC_DIR, "logo.svg")
    favicon_ico = os.path.join(STATIC_DIR, "favicon.ico")

    css = """
    :root{
      --bg:#0a0f1a; --ink1:#0b1324; --ink2:#0e1a2f; --ink3:#0a1e2a;
      --t1:#1a3a6a; --t2:#2b2f6f; --t3:#1d4d4f; --t4:#2c1f5a;
      --panel:#0f1629; --panel-2:#121b33;
      --muted:#9aa6b2; --text:#e6edf3;
      --acc:#22c55e; --acc2:#3b82f6; --danger:#ef4444;
      --bord:#22304a; --shadow:rgba(0,0,0,.38); --hover:rgba(255,255,255,.06);
    }
    @media (prefers-color-scheme: light){
      :root{
        --bg:#eef3f9; --ink1:#e9f0fb; --ink2:#e7eefb; --ink3:#edf3fd;
        --t1:#cfe1ff; --t2:#e3d8ff; --t3:#cfeff0; --t4:#ddd3ff;
        --panel:#ffffff; --panel-2:#f7f9fe;
        --text:#0f172a; --muted:#66758b;
        --bord:#e3e9f3; --shadow:rgba(0,0,0,.08); --hover:rgba(2,6,23,.06);
      }
    }
    *{box-sizing:border-box}
    html,body{height:100%}
    body{
      margin:0;
      background:
        radial-gradient(1100px 700px at 10% -10%, color-mix(in srgb, var(--t1), transparent 30%) 0%, transparent 60%),
        radial-gradient(1000px 600px at 110% -10%, color-mix(in srgb, var(--t2), transparent 20%) 0%, transparent 58%),
        radial-gradient(900px 600px at -10% 110%, color-mix(in srgb, var(--t3), transparent 25%) 0%, transparent 58%),
        radial-gradient(900px 600px at 120% 120%, color-mix(in srgb, var(--t4), transparent 25%) 0%, transparent 58%),
        linear-gradient(180deg, var(--bg) 0%, var(--ink1) 45%, var(--ink2) 70%, var(--ink3) 100%);
      background-blend-mode: screen, screen, screen, screen, normal;
      font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial;
      color:var(--text);
      min-height:100vh;
    }
    a{color:inherit; text-decoration:none}
    .nav{
      position:sticky; top:0; z-index:20;
      display:flex; align-items:center; gap:14px;
      padding:12px 18px;
      backdrop-filter:saturate(180%) blur(10px);
      background:linear-gradient(180deg, rgba(255,255,255,.06), rgba(255,255,255,0));
      border-bottom:1px solid color-mix(in srgb, var(--bord), transparent 40%);
    }
    .brand{display:flex; align-items:center; gap:10px; font-weight:800; letter-spacing:.2px}
    .brand img{width:22px; height:22px; filter: drop-shadow(0 1px 2px var(--shadow))}
    .brand .title{font-size:16px}
    .nav .sp{flex:1}
    .nav a.btn{
      padding:8px 12px; border-radius:10px; font-weight:600; border:1px solid var(--bord);
      background:var(--panel); color:var(--text);
    }
    .nav a.btn:hover{background:var(--hover)}
    .wrap{display:flex; gap:18px; width:100%; padding:16px; align-items:stretch; max-width:1200px; margin:0 auto}
    .card{
      background:linear-gradient(180deg, rgba(255,255,255,.05), rgba(255,255,255,.02));
      border:1px solid color-mix(in srgb, var(--bord), transparent 20%);
      border-radius:16px; padding:16px;
      box-shadow: 0 10px 30px var(--shadow), inset 0 1px 0 rgba(255,255,255,.03);
    }
    .left{flex:0 0 340px}
    .right{flex:1 1 auto; min-width:0}
    h1{font-size:20px; margin:0 0 12px; letter-spacing:.3px}
    label{display:block; font-size:12px; color:var(--muted); margin:10px 0 6px}
    .input{ position:relative; }
    .input input{
      width:100%; padding:10px 12px 10px 36px; border-radius:12px; border:1px solid var(--bord);
      background:var(--panel-2); color:var(--text); outline:none; transition:.2s;
      box-shadow: inset 0 1px 0 rgba(255,255,255,.06);
    }
    .input svg{ position:absolute; left:10px; top:50%; transform:translateY(-50%); opacity:.6 }
    input:focus{border-color:#3759e5; box-shadow:0 0 0 3px rgba(59,130,246,.18)}
    .row{display:flex; gap:10px}
    .btn{
      padding:10px 14px; border:none; border-radius:12px; cursor:pointer; color:#fff; font-weight:700;
      background:linear-gradient(180deg, var(--acc2), #2563eb); transition:.15s transform ease, .2s box-shadow;
      box-shadow: 0 10px 24px rgba(37,99,235,.28);
    }
    .btn.secondary{background:linear-gradient(180deg,#10b981,#059669); box-shadow:0 10px 24px rgba(16,185,129,.24)}
    .btn.dim{background:linear-gradient(180deg,#64748b,#475569)}
    .btn.danger{background:linear-gradient(180deg,#ef4444,#dc2626); box-shadow:0 10px 24px rgba(239,68,68,.28)}
    .btn:hover{transform:translateY(-1px)}
    .btn:active{transform:translateY(0)}
    .toolbar{display:flex; gap:10px; align-items:center; margin-bottom:12px}
    /* 列表最多显示 6 条，超出内部滚动 */
    .list{
      display:flex;
      flex-direction:column;
      gap:12px;
      max-height:540px;
      overflow:auto;
      padding-right:6px;
    }
    .item{
      display:grid; grid-template-columns: 1fr 180px 1fr auto; gap:12px; align-items:center;
      padding:14px; border:1px dashed color-mix(in srgb, var(--bord), transparent 30%);
      border-radius:14px; background:rgba(255,255,255,.02);
      transition:.15s background, .15s border-color;
    }
    .item:hover{background:var(--hover); border-color:color-mix(in srgb, var(--bord), transparent 10%)}
    .meta{font-size:12px; color:var(--muted)}
    .actions{display:flex; gap:8px}
    .tag{
      font-size:12px; color:#a5b4fc; border:1px solid #312e81; padding:4px 8px; border-radius:999px;
      background:linear-gradient(180deg,#0b1020,#0f1629); box-shadow: inset 0 1px 0 rgba(255,255,255,.06);
    }
    .stat{color:#a7f3d0}
    .toast{
      position:fixed; right:16px; bottom:16px; background:#0f1629; color:#e5e7eb;
      border:1px solid color-mix(in srgb, var(--bord), transparent 15%); border-radius:12px; padding:10px 12px; opacity:0; transform:translateY(10px);
      transition:.25s; box-shadow:0 10px 25px var(--shadow); z-index:9999
    }
    .toast.show{opacity:1; transform:translateY(0)}
    .hr{height:1px; background:color-mix(in srgb, var(--bord), transparent 30%); margin:12px 0}
    @media (max-width:900px){
      .wrap{flex-direction:column; padding:12px}
      .left{flex:1 1 auto}
      .item{grid-template-columns: 1fr 1fr;}
    }
    @media (max-width:600px){
      .list{ max-height:420px; }
    }
    """

    index_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{APP_NAME}</title>
  <link rel="icon" href="/static/favicon.ico" />
  <style>{css}</style>
</head>
<body>
  <div class="nav">
    <div class="brand">
      <img src="/static/logo.svg" alt="logo"/>
      <div class="title">{APP_NAME}</div>
    </div>
    <div class="sp"></div>
    <a class="btn" href="/contacts-ui">首页</a>
    <a class="btn" href="/docs" target="_blank" rel="noopener">接口文档</a>
  </div>

  <div class="wrap">
    <div class="card left">
      <h1>新增联系人</h1>

      <label>姓名</label>
      <div class="input">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M12 12c2.761 0 5-2.239 5-5S14.761 2 12 2 7 4.239 7 7s2.239 5 5 5zm0 2c-3.866 0-7 2.239-7 5v1h14v-1c0-2.761-3.134-5-7-5z"/></svg>
        <input id="name" placeholder="张三" />
      </div>

      <label>手机（6-15位数字）</label>
      <div class="input">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm5 19a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3z"/></svg>
        <input id="phone" placeholder="13800138000" />
      </div>

      <label>邮箱</label>
      <div class="input">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M2 6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v.217l-10 5.555L2 6.217V6zm0 2.383V18a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8.383l-9.445 5.245a2 2 0 0 1-1.11.318c-.39 0-.78-.104-1.11-.318L2 8.383z"/></svg>
        <input id="email" placeholder="name@example.com" />
      </div>

      <div class="hr"></div>
      <div class="row">
        <button class="btn secondary" id="saveBtn" type="button" title="保存">保存</button>
        <button class="btn dim" id="clearBtn" type="button" title="清空">清空</button>
      </div>
    </div>

    <div class="card right">
      <div class="toolbar">
        <div class="input" style="flex:1">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M21 20l-5.6-5.6a7.5 7.5 0 1 0-1.4 1.4L20 21l1-1zM5 10a5 5 0 1 1 10 0A5 5 0 0 1 5 10z"/></svg>
          <input id="keyword" placeholder="搜索姓名或手机号..." />
        </div>
        <button class="btn" id="searchBtn" type="button" title="搜索">搜索</button>
        <button class="btn dim" id="resetBtn" type="button" title="重置">重置</button>
        <span class="tag">总数 <span class="stat" id="total">0</span></span>
      </div>

      <div id="list" class="list"></div>
      <div id="empty" class="empty" style="display:none; color:var(--muted)">暂无数据</div>
    </div>
  </div>

  <div id="toast" class="toast"></div>
  <script src="/static/app.js"></script>
</body>
</html>
"""
    app_js = r"""
(function(){
  const BASE = location.origin;
  const $ = (id)=>document.getElementById(id);
  const toast = (msg)=>{ const t=$('toast'); if(!t) return; t.textContent=msg; t.classList.add('show'); setTimeout(()=>t.classList.remove('show'),2000); };

  async function api(path, options={}){
    const res = await fetch(BASE.replace(/\/$/,'') + path, { headers: {'Content-Type': 'application/json; charset=UTF-8'}, ...options });
    if(!res.ok){
      let detail = '';
      try{ const j = await res.json(); detail = j.detail || JSON.stringify(j); }catch{}
      throw new Error(`HTTP ${res.status} ${res.statusText} ${detail}`);
    }
    const txt = await res.text();
    return txt ? JSON.parse(txt) : null;
  }

  async function refresh(){
    try{
      const kw = $('keyword')?.value.trim() || '';
      const rows = await api('/contacts?keyword=' + encodeURIComponent(kw));
      const list = $('list'), empty = $('empty');
      if(!list) return;
      list.innerHTML = rows.map((r, i)=>{
        const idx = i + 1;
        const times = [];
        if(r.created_at) times.push('创建 ' + r.created_at);
        if(r.updated_at) times.push('更新 ' + r.updated_at);
        return `
          <div class="item" data-id="${r.id}">
            <div>
              <div style="font-weight:800; letter-spacing:.2px">${r.name} <span class="meta">#${idx}</span></div>
              <div class="meta">${times.join(' · ')}</div>
            </div>
            <div><span class="meta">手机</span><br>${r.phone}</div>
            <div><span class="meta">邮箱</span><br>${r.email ?? '-'}</div>
            <div class="actions">
              <button class="btn" data-edit="${r.id}" type="button">编辑</button>
              <button class="btn danger" data-del="${r.id}" type="button">删除</button>
            </div>
          </div>
        `;
      }).join('');
      if(empty) empty.style.display = rows.length ? 'none' : 'block';

      const s = await api('/stats');
      const totalEl = $('total'); if(totalEl) totalEl.textContent = s.total;
    }catch(err){ toast(err.message || '加载失败'); }
  }

  async function onSave(){
    const name=$('name')?.value.trim();
    const phone=$('phone')?.value.trim();
    const email=$('email')?.value.trim() || null;
    if(!name || !phone){ toast('请填写姓名和手机'); return; }
    try{
      await api('/contacts', {method:'POST', body: JSON.stringify({name, phone, email})});
      toast('已保存'); onClear(); refresh();
    }catch(err){ toast(err.message || '保存失败'); }
  }
  function onClear(){ const n=$('name'),p=$('phone'),e=$('email'); if(n) n.value=''; if(p) p.value=''; if(e) e.value=''; }

  function onSearch(){
    const kw = $('keyword')?.value.trim() || '';
    if(kw === '') { onReset(); return; }
    refresh();
  }
  function onReset(){ const kwEl=$('keyword'); if(kwEl) kwEl.value=''; refresh(); }

  function bind(){
    $('saveBtn')?.addEventListener('click', onSave);
    $('clearBtn')?.addEventListener('click', onClear);
    $('searchBtn')?.addEventListener('click', onSearch);
    $('resetBtn')?.addEventListener('click', onReset);

    const kw=$('keyword');
    if(kw){
      kw.addEventListener('keydown', e=>{
        if(e.key==='Enter') onSearch();
        else if(e.key==='Escape') onReset();
      });
    }

    const list=$('list');
    if(list){
      list.addEventListener('click', async (e)=>{
        const delBtn = e.target.closest?.('[data-del]');
        const editBtn = e.target.closest?.('[data-edit]');
        try{
          if(delBtn){
            const id = delBtn.getAttribute('data-del');
            if(!confirm('确定删除该联系人？')) return;
            await api('/contacts/'+id, {method:'DELETE'});
            toast('已删除'); refresh();
          }else if(editBtn){
            const id = editBtn.getAttribute('data-edit');
            const name = prompt('新姓名:'); if(name===null) return;
            const phone = prompt('新手机号(6-15位数字):'); if(phone===null) return;
            const email = prompt('新邮箱(可留空):') || null;
            await api('/contacts/'+id, {method:'PUT', body: JSON.stringify({name, phone, email})});
            toast('已更新'); refresh();
          }
        }catch(err){ toast(err.message || '操作失败'); }
      });
    }
  }

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', ()=>{ bind(); refresh(); });
  }else{
    bind(); refresh();
  }
})();
"""
    logo = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><linearGradient id="g1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#60a5fa"/><stop offset="1" stop-color="#22c55e"/></linearGradient></defs><rect rx="14" ry="14" width="64" height="64" fill="url(#g1)"/><path d="M32 18a10 10 0 1 1 0 20 10 10 0 0 1 0-20zm0 24c9 0 16 6 16 10v2H16v-2c0-4 7-10 16-10z" fill="#fff" opacity=".9"/></svg>"""

    favicon_b64 = (
        "AAABAAEAEBAAAAAAIABoBAAAFgAAACgAAAAQAAAAIAAAAAEAGAAAAAAAAAMAAAAAAAAAAAAA"
        "AAAAAAD///8A////AP///wD///8A////AP///wD///8A////AP///wD///8A////AP///wD/"
        "//8A////AP///wD///8A////AP///wAAAAAAAP8AAP8A/wD/AP8A/wD/AP8A/wD/AP8A/wD/"
        "AP8A/wD/AP8A/wD/AP8A/wD/AP8A/wD/AP8A/wD/AAAAAP///wD///8A////AP///wD///8A"
        "////AP///wD///8A////AP///wD///8A////AP///wD///8A////AP///wAAAAAAAP8AAAAA"
        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP8A"
        "AAAA////AP///wD///8A////AP///wD///8A////AP///wD///8A////AP///wD///8A////"
        "AP///wD///8AAAAAAAAA/wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        "AAAAAAAAAAAAAAAAAAAAAAD/AP///wD///8A////AP///wD///8A////AP///wD///8A////"
        "AP///wD///8A////AP///wD///8A////AP///wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA////AP///wD///8A"
        "////AP///wD///8A////AP///wD///8A////AP///wD///8A////AP///wD///8A////AAAA"
        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        "AAAAAAAAAAD///8A"
    )

    write_text(index_path, index_html)
    write_text(js_path, app_js)
    write_text(logo_svg, logo)
    if not os.path.exists(favicon_ico):
        write_bytes(favicon_ico, base64.b64decode(favicon_b64))

# 生成前端文件
ensure_frontend_files()

# 自定义 StaticFiles，给文本类型补 charset
class UTF8StaticFiles(StaticFiles):
    async def get_response(self, path, scope):
        resp: Response = await super().get_response(path, scope)
        ct = resp.headers.get("content-type", "")
        if ct.startswith("text/") or ct.startswith("application/javascript"):
            if "charset=" not in ct:
                resp.headers["content-type"] = ct + "; charset=utf-8"
        return resp

# 静态与首页
app.mount("/static", UTF8StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/contacts-ui", status_code=301)

@app.get("/contacts-ui", include_in_schema=False)
async def ui_home():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

@app.on_event("startup")
async def on_startup():
    await init_db()

# =========================
# API
# =========================
@app.get("/contacts", response_model=List[ContactOut])
async def list_contacts(keyword: str = Query("", alias="keyword")):
    kw = f"%{keyword.strip()}%" if keyword else "%"
    sql = text("""
        SELECT id, name, phone, email, created_at, updated_at
        FROM contacts
        WHERE name LIKE :kw OR phone LIKE :kw
        ORDER BY COALESCE(updated_at, created_at) DESC, id DESC
    """)
    async with async_session() as s:
        res = await s.execute(sql, {"kw": kw})
        return [dict(r) for r in res.mappings().all()]

@app.post("/contacts", response_model=ContactOut)
async def create_contact(data: ContactIn):
    now = datetime.now().isoformat(timespec="seconds")
    sql = text("""
        INSERT INTO contacts (name, phone, email, created_at, updated_at)
        VALUES (:name, :phone, :email, :created_at, :updated_at)
        RETURNING id, name, phone, email, created_at, updated_at
    """)
    async with async_session() as s:
        res = await s.execute(sql, {
            "name": data.name.strip(),
            "phone": data.phone.strip(),
            "email": data.email,
            "created_at": now,
            "updated_at": now
        })
        await s.commit()
        return dict(res.mappings().first())

@app.put("/contacts/{cid}", response_model=ContactOut)
async def update_contact(cid: int, data: ContactIn):
    now = datetime.now().isoformat(timespec="seconds")
    sql = text("""
        UPDATE contacts
        SET name=:name, phone=:phone, email=:email, updated_at=:updated_at
        WHERE id=:id
        RETURNING id, name, phone, email, created_at, updated_at
    """)
    async with async_session() as s:
        res = await s.execute(sql, {
            "id": cid,
            "name": data.name.strip(),
            "phone": data.phone.strip(),
            "email": data.email,
            "updated_at": now
        })
        row = res.mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail="联系人不存在")
        await s.commit()
        return dict(row)

@app.delete("/contacts/{cid}")
async def delete_contact(cid: int):
    sql = text("DELETE FROM contacts WHERE id=:id")
    async with async_session() as s:
        await s.execute(sql, {"id": cid})
        await s.commit()
    return {"ok": True}

@app.get("/stats", response_model=Stats)
async def stats():
    sql = text("SELECT COUNT(1) AS total FROM contacts")
    async with async_session() as s:
        res = await s.execute(sql)
        return {"total": int(res.scalar_one())}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)