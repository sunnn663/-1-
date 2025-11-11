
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
