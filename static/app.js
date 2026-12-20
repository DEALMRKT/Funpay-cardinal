const $=s=>document.querySelector(s);let currentTab="overview";let editingDraftId=null;
async function api(path,options={}){const r=await fetch(path,{credentials:"same-origin",headers:{"Content-Type":"application/json",...(options.headers||{})},...options});let data={};try{data=await r.json()}catch{}if(!r.ok)throw new Error(data.detail||"Ошибка запроса");return data}
function showApp(initialStatus){$("#login").classList.add("hidden");$("#app").classList.remove("hidden");load(initialStatus)}
function showLogin(){$("#app").classList.add("hidden");$("#login").classList.remove("hidden")}
$("#login-form").addEventListener("submit",async e=>{e.preventDefault();$("#login-hint").textContent="Проверяем доступ…";try{await api("/api/login",{method:"POST",body:JSON.stringify({password:$("#password").value})});$("#password").value="";showApp()}catch(err){$("#login-hint").textContent=err.message}});
$("#logout").onclick=async()=>{try{await api("/api/logout",{method:"POST"});}finally{showLogin()}};
$("#refresh").onclick=load;$("#reload-plugins").onclick=loadPlugins;
document.querySelectorAll(".nav").forEach(b=>b.onclick=()=>openTab(b.dataset.tab));
document.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>openTab(b.dataset.go));
function openTab(tab){currentTab=tab;if(tab==="products")loadDrafts();if(tab==="chats")loadFunpay("chats");if(tab==="orders")loadFunpay("orders");if(tab==="account")loadFunpay("account");document.querySelectorAll(".nav").forEach(x=>x.classList.toggle("active",x.dataset.tab===tab));document.querySelectorAll(".page").forEach(x=>x.classList.toggle("hidden",x.id!==tab));$("#page-title").textContent={overview:"Главная панель",account:"Аккаунт FunPay",products:"Товары",chats:"Чаты FunPay",orders:"Заказы",plugins:"Каталог плагинов",integration:"Интеграции",security:"Безопасность"}[tab]||"GARIK SHOP"}
function formatUptime(sec){if(sec<60)return sec+" сек";if(sec<3600)return Math.floor(sec/60)+" мин";return Math.floor(sec/3600)+" ч "+Math.floor(sec%3600/60)+" мин"}
async function load(initialStatus){try{const s=initialStatus||await api("/api/status");$("#stat-plugins").textContent=s.plugins.enabled+" / "+s.plugins.total;$("#plugin-count").textContent=s.plugins.total;$("#stat-funpay").textContent=s.funpay.connection==="connected"?(s.funpay.username||"ПОДКЛЮЧЕНО"):s.funpay.key_configured?"КЛЮЧ ЗАДАН":"НЕ ЗАДАН";$("#stat-funpay-sub").textContent=s.funpay.message;$("#stat-telegram").textContent=s.telegram.verified?"ПОДКЛЮЧЁН":s.telegram.configured?"ТОКЕН ЗАДАН":"НЕ ЗАДАН";$("#stat-uptime").textContent=formatUptime(s.uptime);$("#uptime").textContent="Работает · "+formatUptime(s.uptime);$("#funpay-detail").textContent=s.funpay.message;$("#funpay-pill").textContent=s.funpay.connection==="connected"?"ПОДКЛЮЧЕНО":s.funpay.key_configured?"ТРЕБУЕТ ПРОВЕРКИ":"НЕТ КЛЮЧА";$("#funpay-pill").className="pill "+(s.funpay.connection==="connected"?"good":"warn");$("#funpay-state").textContent=s.funpay.connection==="connected"?"ПОДКЛЮЧЕНО":s.funpay.connection==="unauthorized"?"ОШИБКА АВТОРИЗАЦИИ":s.funpay.key_configured?"КЛЮЧ ЗАДАН":"НЕ НАСТРОЕНО";$("#funpay-state").className="pill "+(s.funpay.connection==="connected"?"good":"warn");$("#funpay-result").textContent=s.funpay.username?("Аккаунт: "+s.funpay.username+" · Баланс: "+(s.funpay.balance||"не указан")+" · Активные продажи: "+(s.funpay.active_sales||"0")):s.funpay.message;$("#telegram-pill").textContent=s.telegram.configured?"НАСТРОЕН":"НЕ НАСТРОЕН";$("#telegram-pill").className="pill "+(s.telegram.configured?"good":"warn");$("#tg-state").textContent=s.telegram.verified?"ПОДКЛЮЧЁН":s.telegram.configured?"ТОКЕН НЕ ПРОВЕРЕН":"НЕ НАСТРОЕН";$("#tg-state").className="pill "+(s.telegram.verified?"good":"warn");$("#telegram-result").textContent=s.telegram.username?"Бот: @"+s.telegram.username:s.telegram.message;await loadPlugins()}catch(e){if(e.message.includes("вход"))showLogin();else $("#login-hint").textContent=e.message}}
async function loadPlugins(){try{const d=await api("/api/plugins");$("#plugin-grid").innerHTML="";d.plugins.forEach(p=>{const el=document.createElement("article");el.className="plugin-card";const icon=document.createElement("div");icon.className="picon";icon.textContent="▦";const title=document.createElement("h4");title.textContent=p.title;const desc=document.createElement("p");desc.textContent=p.description;const foot=document.createElement("div");foot.className="plugin-foot";const ver=document.createElement("small");ver.textContent="Версия "+p.version;const btn=document.createElement("button");btn.className="toggle "+(p.enabled?"on":"");btn.textContent=p.enabled?"✓ Включён":"Выключен";btn.onclick=async()=>{btn.disabled=true;try{await api("/api/plugins/"+encodeURIComponent(p.name)+"/"+(p.enabled?"disable":"enable"),{method:"POST"});await loadPlugins();await load()}catch(e){btn.textContent=e.message}finally{btn.disabled=false}};foot.append(ver,btn);el.append(icon,title,desc,foot);$("#plugin-grid").append(el)});if(!d.plugins.length){const empty=document.createElement("div");empty.className="notice";empty.textContent="Пока нет установленных плагинов. Добавь manifest plugin.json в каталог plugins/.";$("#plugin-grid").append(empty)}}catch(e){$("#plugin-grid").textContent=e.message}}
api("/api/status").then(s=>showApp(s)).catch(()=>showLogin());
$("#funpay-check").onclick=async()=>{const b=$("#funpay-check");const out=$("#funpay-result");b.disabled=true;b.textContent="Проверяем…";out.textContent="Отправлен запрос к FunPay, подожди немного.";try{const d=await api("/api/funpay/check",{method:"POST"});out.textContent=d.username?("Аккаунт: "+d.username+" · Баланс: "+(d.balance||"не указан")+" · Активные продажи: "+(d.active_sales||"0")):d.message;await load()}catch(e){out.textContent=e.message}finally{b.disabled=false;b.textContent="Проверить подключение"}};

$("#telegram-check").onclick=async()=>{const b=$("#telegram-check");const out=$("#telegram-result");b.disabled=true;b.textContent="Проверяем…";out.textContent="Проверяем токен через Telegram.";try{const d=await api("/api/telegram/check",{method:"POST"});out.textContent=d.username?"Бот подтверждён: @"+d.username:d.message;await load()}catch(e){out.textContent=e.message}finally{b.disabled=false;b.textContent="Проверить Telegram"}};

const installPanel=$("#install-panel");
$("#show-install").onclick=()=>{installPanel.classList.toggle("hidden");$("#install-result").textContent="Выбери JSON-манифест плагина."};
$("#cancel-install").onclick=()=>{installPanel.classList.add("hidden");$("#plugin-file").value=""};
$("#install-plugin").onclick=async()=>{
 const file=$("#plugin-file").files[0], out=$("#install-result"), btn=$("#install-plugin");
 if(!file){out.textContent="Сначала выбери файл plugin.json.";return}
 if(file.size>65536){out.textContent="Файл слишком большой (максимум 64 КБ).";return}
 btn.disabled=true;out.textContent="Проверяем манифест…";
 try{
  const manifest=JSON.parse(await file.text());
  const d=await api("/api/plugins/install",{method:"POST",body:JSON.stringify({manifest})});
  out.textContent=d.message||"Плагин добавлен.";$("#plugin-file").value="";await loadPlugins();await load();
 }catch(e){out.textContent=e.message||"Не удалось установить манифест."}
 finally{btn.disabled=false}
};

function renderAccount(f){$("#fp-name").textContent=f.username||"Профиль не подтверждён";$("#fp-username").textContent=f.username||"—";$("#fp-status").textContent=f.connection==="connected"?"ПОДКЛЮЧЕНО":f.connection==="unauthorized"?"ОШИБКА ВХОДА":"НЕТ ДАННЫХ";$("#fp-status").className="pill "+(f.connection==="connected"?"good":"warn");$("#fp-balance").textContent=f.balance||"—";$("#fp-sales").textContent=f.active_sales??"—";$("#fp-id").textContent=f.user_id||"—";$("#fp-id-copy").textContent=f.user_id||"—";$("#fp-buys").textContent=f.active_purchases??"—";$("#fp-checked").textContent=f.checked_at?new Date(f.checked_at).toLocaleString("ru-RU"):"—"}
$("#account-refresh").onclick=async()=>{const b=$("#account-refresh");b.disabled=true;try{const f=await api("/api/funpay/check",{method:"POST"});renderAccount(f)}catch(e){$("#fp-status").textContent=e.message}finally{b.disabled=false}};
const productFields=()=>({subject:$("#prod-subject").value.trim(),category:$("#prod-category").value.trim(),details:$("#prod-details").value.trim(),price:$("#prod-price").value.trim(),delivery:$("#prod-delivery").value});
function buildProductText(p){if(!p.subject||!p.category||!p.details)throw new Error("Заполни товар, категорию и особенности.");const title=(p.subject+" — "+p.category).slice(0,100);const delivery=p.delivery==="auto"?"Способ выдачи необходимо отдельно настроить и проверить на FunPay.":"Выдача выполняется вручную после согласования заказа.";const desc=p.subject+".\n\nКатегория: "+p.category+".\n\nЧто входит и особенности:\n"+p.details+"\n\n"+delivery+"\n\nПеред покупкой внимательно ознакомьтесь с описанием. Если есть вопросы по комплекту или условиям, уточните их до заказа.";return {title,description:desc}}
$("#generate-product").onclick=()=>{try{const t=buildProductText(productFields());$("#preview-title").textContent=t.title;$("#preview-description").textContent=t.description;$("#preview-price").textContent=$("#prod-price").value.trim()||"Цена не указана";$("#preview-delivery").textContent=$("#prod-delivery").value==="auto"?"Автовыдача — не настроена":"Ручная выдача";$("#product-result").textContent="Черновик текста готов. Проверь описание перед использованием."}catch(e){$("#product-result").textContent=e.message}};
$("#save-product").onclick=async()=>{const b=$("#save-product");try{const p=productFields(),t=buildProductText(p);b.disabled=true;const path=editingDraftId?"/api/product-drafts/"+encodeURIComponent(editingDraftId):"/api/product-drafts";const r=await api(path,{method:editingDraftId?"PUT":"POST",body:JSON.stringify({...p,...t})});$("#product-result").textContent=r.message;editingDraftId=null;$("#save-product").textContent="Сохранить черновик";await loadDrafts()}catch(e){$("#product-result").textContent=e.message}finally{b.disabled=false}};
async function loadDrafts(){try{const d=await api("/api/product-drafts");const root=$("#draft-list");root.innerHTML="";if(!d.drafts.length){root.textContent="Сохранённых черновиков пока нет.";return}d.drafts.slice().reverse().forEach(p=>{const el=document.createElement("article");el.className="draft-card";const title=document.createElement("b");title.textContent=p.title;const desc=document.createElement("p");desc.textContent=p.description;const meta=document.createElement("small");meta.textContent=(p.price||"Цена не указана")+" · "+(p.delivery==="auto"?"Автовыдача не настроена":"Ручная выдача");const actions=document.createElement("div");actions.className="draft-actions";const edit=document.createElement("button");edit.className="ghost-btn";edit.type="button";edit.textContent="Изменить";edit.dataset.editDraft=p.id;const del=document.createElement("button");del.className="ghost-btn danger-btn";del.type="button";del.textContent="Удалить";del.dataset.deleteDraft=p.id;actions.append(edit,del);el.append(title,desc,meta,actions);root.append(el)})}catch(e){$("#draft-list").textContent=e.message}}
$("#reload-drafts").onclick=loadDrafts;

let liveCategories=[];
$("#load-live-categories").onclick=async()=>{
 const b=$("#load-live-categories");b.disabled=true;b.textContent="Загружаем…";
 try{const d=await api("/api/funpay/categories");liveCategories=d.categories||[];const sel=$("#live-category");sel.innerHTML='<option value="">Выбери категорию</option>';liveCategories.forEach(c=>{const o=document.createElement("option");o.value=c.id;o.textContent=c.name;sel.append(o)});$("#live-subcategory").disabled=true;$("#live-lot-list").textContent="Выбери категорию и подкатегорию."}
 catch(e){$("#live-lot-list").textContent=e.message}
 finally{b.disabled=false;b.textContent="↻ Загрузить товары"}
};
$("#live-category").onchange=()=>{const c=liveCategories.find(x=>String(x.id)===$("#live-category").value),sel=$("#live-subcategory");sel.innerHTML='<option value="">Выбери подкатегорию</option>';(c?.subcategories||[]).forEach(s=>{const o=document.createElement("option");o.value=s.id;o.textContent=s.name;sel.append(o)});sel.disabled=!c;$("#live-lot-list").textContent="Выбери подкатегорию."};
$("#live-subcategory").onchange=async()=>{const id=$("#live-subcategory").value;if(!id)return;const root=$("#live-lot-list");root.textContent="Загружаем действующие товары…";try{const d=await api("/api/funpay/lots/"+encodeURIComponent(id));root.innerHTML="";if(!d.lots.length){root.textContent="В этой подкатегории активных товаров не найдено.";return}d.lots.forEach(l=>{const el=document.createElement("button");el.type="button";el.className="order-row";el.dataset.lotId=l.id;const title=document.createElement("b");title.textContent=l.description||("Товар #"+l.id);const meta=document.createElement("small");meta.textContent="#"+l.id+" · "+l.price+" "+l.currency;el.append(title,document.createElement("br"),meta);el.onclick=()=>openLiveLot(l.id);root.append(el)})}catch(e){root.textContent=e.message}};
async function openLiveLot(id){const root=$("#live-lot-editor");root.innerHTML="<p>Загружаем поля товара…</p>";try{const d=await api("/api/funpay/lots/"+encodeURIComponent(id)+"/fields");root.innerHTML="";const title=document.createElement("h3");title.textContent="Товар #"+id;root.append(title);const form=document.createElement("form");form.className="live-lot-form";const inputs={},originalTypes={};Object.entries(d.fields||{}).forEach(([key,value])=>{originalTypes[key]=typeof value;const label=document.createElement("label");label.textContent=key;let input;if(typeof value==="string"&&value.length>100){input=document.createElement("textarea");input.rows=4}else{input=document.createElement("input");input.type="text"}input.value=typeof value==="string"?value:JSON.stringify(value??"");inputs[key]=input;form.append(label,input)});const actions=document.createElement("div");actions.className="install-actions";const save=document.createElement("button");save.type="submit";save.className="gold-btn";save.textContent="Сохранить на FunPay";const off=document.createElement("button");off.type="button";off.className="ghost-btn danger-btn";off.textContent="Деактивировать товар";actions.append(save,off);form.append(actions);root.append(form);form.onsubmit=async e=>{e.preventDefault();save.disabled=true;try{const fields={};Object.entries(inputs).forEach(([k,v])=>{const type=originalTypes[k];if(type==="string")fields[k]=v.value;else{try{fields[k]=JSON.parse(v.value)}catch{throw new Error("Поле «"+k+"» должно содержать корректное значение JSON.")}}});await api("/api/funpay/lots/"+encodeURIComponent(id),{method:"PUT",body:JSON.stringify({fields})});const note=document.createElement("small");note.className="form-result";note.textContent="✓ FunPay подтвердил сохранение изменений.";root.append(note)}catch(err){alert(err.message)}finally{save.disabled=false}};off.onclick=async()=>{if(!confirm("Деактивировать этот товар на FunPay?"))return;off.disabled=true;try{await api("/api/funpay/lots/"+encodeURIComponent(id),{method:"DELETE"});root.textContent="Товар деактивирован.";$("#live-subcategory").dispatchEvent(new Event("change"))}catch(err){alert(err.message)}finally{off.disabled=false}}}catch(e){root.textContent=e.message}}
async function copyProductField(selector,label){const value=$(selector).textContent.trim();if(!value||value.includes("появится здесь")||value.includes("Заполни поля")){ $("#product-result").textContent="Сначала создай название и описание.";return;}try{await navigator.clipboard.writeText(value);$("#product-result").textContent=label+" скопировано.";}catch(e){$("#product-result").textContent="Браузер не разрешил копирование. Выдели текст вручную."}}
$("#copy-product-title").onclick=()=>copyProductField("#preview-title","Название");
$("#copy-product-description").onclick=()=>copyProductField("#preview-description","Описание");
$("#draft-list").addEventListener("click",async e=>{const edit=e.target.closest("[data-edit-draft]");const del=e.target.closest("[data-delete-draft]");if(edit){try{const d=await api("/api/product-drafts");const p=d.drafts.find(x=>x.id===edit.dataset.editDraft);if(!p)return;$("#prod-subject").value=p.subject;$("#prod-category").value=p.category;$("#prod-details").value=p.details;$("#prod-price").value=p.price;$("#prod-delivery").value=p.delivery;$("#preview-title").textContent=p.title;$("#preview-description").textContent=p.description;$("#preview-price").textContent=p.price||"Цена не указана";$("#preview-delivery").textContent=p.delivery==="auto"?"Автовыдача — не настроена":"Ручная выдача";editingDraftId=p.id;$("#save-product").textContent="Сохранить изменения";$("#product-result").textContent="Редактируешь сохранённый черновик.";openTab("products");window.scrollTo({top:0,behavior:"smooth"})}catch(err){$("#product-result").textContent=err.message}}if(del){if(!confirm("Удалить этот черновик?"))return;try{await api("/api/product-drafts/"+encodeURIComponent(del.dataset.deleteDraft),{method:"DELETE"});if(editingDraftId===del.dataset.deleteDraft){editingDraftId=null;$("#save-product").textContent="Сохранить черновик"}await loadDrafts()}catch(err){$("#draft-list").textContent=err.message}}});

async function loadFunpay(section){
 const target=section==="chats"?"#chat-list":section==="orders"?"#order-list":null;
 if(target) $(target).textContent="Загружаем данные FunPay…";
 try{
  const d=await api("/api/funpay/data");
  renderAccount({connection:"connected",username:d.profile.username,user_id:d.profile.id,balance:(d.balance.total_rub||0).toFixed(2)+" ₽",active_sales:d.profile.active_sales??d.counters.seller,active_purchases:d.profile.active_purchases??d.counters.buyer,checked_at:d.checked_at});
  if(section==="chats") renderFunpayChats(d.chats);
  if(section==="orders") renderFunpayOrders(d.orders);
 }catch(e){if(target) $(target).textContent=e.message;else $("#fp-status").textContent=e.message}
}
let selectedChatId=null;
let cachedChats=[];
function renderFunpayChats(items){
 cachedChats=items||[];
 const root=$("#chat-list");root.innerHTML="";
 if(!cachedChats.length){root.innerHTML='<div class="empty-state">Диалогов не найдено.</div>';return}
 cachedChats.forEach(c=>{
  const btn=document.createElement("button");btn.type="button";btn.className="chat-row"+(String(c.id)===String(selectedChatId)?" active":"");btn.dataset.chatId=c.id;
  const avatar=document.createElement("span");avatar.className="chat-row-avatar";avatar.textContent=(c.name||"F").slice(0,1).toUpperCase();
  const body=document.createElement("span");body.className="chat-row-body";
  const name=document.createElement("b");name.textContent=c.name||("Чат "+c.id);
  const preview=document.createElement("small");preview.textContent=c.last_message_text||"Нет сообщений";
  const meta=document.createElement("small");meta.className="chat-row-meta";meta.textContent=c.last_message_date||"";
  body.append(name,preview,meta);btn.append(avatar,body);
  if(c.unread_count){const unread=document.createElement("i");unread.className="unread-badge";unread.textContent=String(c.unread_count);btn.append(unread)}
  btn.onclick=()=>openFunpayChat(c.id);root.append(btn);
 });
}
async function openFunpayChat(chatId){
 selectedChatId=String(chatId);renderFunpayChats(cachedChats);
 const chat=cachedChats.find(c=>String(c.id)===selectedChatId);
 $("#chat-title").textContent=chat?.name||("Чат "+chatId);
 $("#chat-subtitle").textContent="Загружаем историю…";
 $("#chat-messages").innerHTML='<div class="empty-state">Загружаем сообщения…</div>';
 $("#chat-message").disabled=true;$("#chat-send").disabled=true;$("#chat-refresh").disabled=false;
 try{
  const d=await api("/api/funpay/chats/"+encodeURIComponent(chatId));
  if(selectedChatId!==String(chatId))return;
  $("#chat-subtitle").textContent="FunPay · ID "+chatId;
  renderChatMessages(d.messages||[]);
  $("#chat-message").disabled=false;$("#chat-send").disabled=false;
 }catch(e){$("#chat-subtitle").textContent="Не удалось загрузить диалог";$("#chat-messages").textContent=e.message}
}
function renderChatMessages(items){
 const root=$("#chat-messages");root.innerHTML="";
 if(!items.length){root.innerHTML='<div class="empty-state">В этом диалоге пока нет сообщений.</div>';return}
 items.forEach(m=>{
  const bubble=document.createElement("article");bubble.className="message-bubble "+(m.is_incoming?"incoming":"outgoing");
  const content=document.createElement("p");content.textContent=m.text|| (m.image_link?"Изображение":"Сообщение без текста");
  bubble.append(content);
  if(m.timestamp){const time=document.createElement("small");time.textContent=new Date(m.timestamp).toLocaleString("ru-RU");bubble.append(time)}
  root.append(bubble);
 });
 root.scrollTop=root.scrollHeight;
}
$("#chat-compose").addEventListener("submit",async e=>{
 e.preventDefault();const input=$("#chat-message"),textValue=input.value.trim(),btn=$("#chat-send");
 if(!selectedChatId||!textValue)return;
 btn.disabled=true;$("#chat-feedback").textContent="Отправляем сообщение…";
 try{
  const sent=await api("/api/funpay/chats/"+encodeURIComponent(selectedChatId)+"/messages",{method:"POST",body:JSON.stringify({text:textValue})});
  if(!sent.ok||!sent.message_id)throw new Error("FunPay не подтвердил отправку. Сообщение оставлено в поле.");
  input.value="";$("#chat-feedback").textContent="✓ Сообщение отправлено.";await openFunpayChat(selectedChatId);
 }catch(err){$("#chat-feedback").textContent=err.message}
 finally{btn.disabled=false}
});
$("#chat-refresh").onclick=()=>selectedChatId?openFunpayChat(selectedChatId):null;
function renderFunpayOrders(items){
 const root=$("#order-list");root.innerHTML="";
 if(!items.length){root.innerHTML='<div class="empty-state">Активных продаж не найдено.</div>';return}
 items.forEach(o=>{
  const btn=document.createElement("button");btn.type="button";btn.className="order-row";btn.dataset.orderId=o.id;
  const top=document.createElement("div");top.className="order-row-top";
  const id=document.createElement("b");id.textContent="#"+o.id;
  const status=document.createElement("span");status.className="pill "+(o.status==="paid"?"good":"warn");status.textContent=o.status==="paid"?"ОПЛАЧЕН":o.status==="closed"?"ЗАКРЫТ":String(o.status||"СТАТУС");
  top.append(id,status);
  const title=document.createElement("p");title.textContent=o.description||"Заказ";
  const meta=document.createElement("small");meta.textContent=(o.buyer_username||"Покупатель")+" · "+o.price+" "+o.currency;
  btn.append(top,title,meta);btn.onclick=()=>openFunpayOrder(o.id);root.append(btn);
 });
}
async function openFunpayOrder(orderId){
 $("#order-detail").innerHTML='<div class="empty-state">Загружаем карточку заказа…</div>';
 document.querySelectorAll(".order-row").forEach(x=>x.classList.toggle("active",x.dataset.orderId===String(orderId)));
 try{
  const o=await api("/api/funpay/orders/"+encodeURIComponent(orderId));
  const root=$("#order-detail");root.innerHTML="";
  const eyebrow=document.createElement("div");eyebrow.className="eyebrow";eyebrow.textContent="ORDER DETAILS";
  const title=document.createElement("h3");title.textContent="#"+o.id;
  const desc=document.createElement("p");desc.className="order-description";desc.textContent=o.description||"Описание не указано";
  const status=document.createElement("span");status.className="pill "+(o.status==="paid"?"good":"warn");status.textContent=o.status==="paid"?"ОПЛАЧЕН":o.status==="closed"?"ЗАКРЫТ":String(o.status||"СТАТУС");
  root.append(eyebrow,title,desc,status);
  const fields=[["Покупатель",o.buyer_username],["Сумма",String(o.price??"—")+" "+(o.currency||"")],["ID покупателя",o.buyer_id],["ID чата",o.chat_id]];
  fields.forEach(([label,value])=>{const row=document.createElement("div");row.className="order-detail-row";const l=document.createElement("span");l.textContent=label;const v=document.createElement("b");v.textContent=value??"—";row.append(l,v);root.append(row)});
  if(Array.isArray(o.parameters)&&o.parameters.length){const h=document.createElement("h4");h.textContent="Параметры заказа";root.append(h);o.parameters.forEach(p=>{const row=document.createElement("div");row.className="order-detail-row";const l=document.createElement("span");l.textContent=p.name||p.key||"Параметр";const v=document.createElement("b");v.textContent=p.value??"—";row.append(l,v);root.append(row)})}
  const note=document.createElement("small");note.className="form-result";note.textContent="Карточка доступна только для просмотра.";root.append(note);
 }catch(e){$("#order-detail").textContent=e.message}
}
$("#load-chats").onclick=()=>loadFunpay("chats");
$("#load-orders").onclick=()=>loadFunpay("orders");
