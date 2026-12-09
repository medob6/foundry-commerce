'use strict';
const $ = id => document.getElementById(id);
let token = null, registering = false, page = 1, orderPage = 1, toastTimer;
let pendingProduct = null, selectedProduct = null;
function element(tag, text, cls) {const el = document.createElement(tag); if(text !== undefined) el.textContent = text; if(cls) el.className = cls; return el;}
function errorText(value) {if(typeof value === 'string') return value; if(Array.isArray(value)) return value.map(errorText).join(' '); if(value && typeof value === 'object') return Object.entries(value).map(([k,v]) => `${k}: ${errorText(v)}`).join(' '); return 'Request failed.';}
async function api(path, options = {}) {const headers = {'Accept':'application/json',...options.headers}; if(options.body) headers['Content-Type']='application/json'; if(token) headers.Authorization=`Bearer ${token}`; const response = await fetch(`/api/${path}`, {...options, headers}); let data; try {data = await response.json();} catch {data = {detail:'Unexpected server response.'};} if(!response.ok) {if(response.status===401 && token){token=null;updateAuth();} throw new Error(errorText(data));} return data;}
function toast(message){$('toast').textContent=message;$('toast').classList.add('active');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').classList.remove('active'),4500);}
function updateAuth(){$('auth-button').textContent=token?'Sign out':'Sign in';$('orders-button').hidden=!token;}
function productCard(p){const card=element('article',undefined,'product');const visual=element('div',undefined,'visual');visual.append(element('span',p.name.slice(0,2).toUpperCase()));if(p.image_url){try{const url=new URL(p.image_url);if(url.protocol==='https:'||url.protocol==='http:'){const image=element('img');image.alt=p.name;image.loading='lazy';image.referrerPolicy='no-referrer';image.addEventListener('error',()=>image.remove());image.src=url.href;visual.append(image);}}catch{}}const info=element('div',undefined,'product-info');info.append(element('span',p.category_name,'eyebrow'),element('h3',p.name),element('p',p.description),element('span',p.stock_quantity?`${p.stock_quantity} available`:'Sold out','muted'));const bottom=element('div',undefined,'product-bottom');const buy=element('button',p.stock_quantity?'Order now':'Sold out','dark');buy.disabled=!p.stock_quantity;buy.addEventListener('click',()=>{if(!token){pendingProduct=p;openAuth();return;}openPurchase(p);});bottom.append(element('span',`$${p.price}`,'price'),buy);info.append(bottom);card.append(visual,info);return card;}
let generation=0;
async function loadProducts(){const current=++generation;const params=new URLSearchParams(new FormData($('filters')));params.set('page',String(page));$('catalog-message').textContent='Loading collection…';try{const data=await api(`products/?${params}`);if(current!==generation)return;$('products').replaceChildren(...data.results.map(productCard));$('count').textContent=`${data.count} products`;$('prev').disabled=!data.previous;$('next').disabled=!data.next;$('catalog-message').textContent=data.count?'':'No matching products.';}catch(e){if(current===generation){$('catalog-message').textContent=e.message;$('prev').disabled=true;$('next').disabled=true;}}}
async function loadCategories(){try{let next=1;const select=$('filters').elements.category;while(next){const data=await api(`categories/?page=${next}`);for(const c of data.results){const option=element('option',c.name);option.value=c.id;select.append(option);}next=data.next?next+1:0;}}catch(e){toast(e.message);}}
function openAuth(){registering=false;renderAuth();$('auth-dialog').showModal();}
function renderAuth(){$('auth-title').textContent=registering?'Create your account':'Welcome back';$('email-label').hidden=!registering;$('auth-form').elements.password.autocomplete=registering?'new-password':'current-password';$('auth-submit').textContent=registering?'Create account':'Sign in';$('auth-toggle').textContent=registering?'Already registered? Sign in':'Create an account instead';$('auth-message').textContent='';}
$('auth-toggle').addEventListener('click',()=>{registering=!registering;renderAuth();});
$('auth-button').addEventListener('click',()=>{if(token){token=null;updateAuth();toast('Signed out.');}else openAuth();});
$('auth-form').addEventListener('submit',async e=>{e.preventDefault();const values=Object.fromEntries(new FormData(e.target));$('auth-submit').disabled=true;try{if(registering) await api('users/',{method:'POST',body:JSON.stringify(values)});const result=await api('token/',{method:'POST',body:JSON.stringify({username:values.username,password:values.password})});token=result.access;updateAuth();const selected=pendingProduct;pendingProduct=null;$('auth-dialog').close();e.target.reset();toast('Signed in.');if(selected)openPurchase(selected);}catch(err){$('auth-message').textContent=err.message;}finally{$('auth-submit').disabled=false;}});
let ordering=false;
function openPurchase(product){
    if(ordering)return;
    selectedProduct=product;
    $('purchase-title').textContent=product.name;
    $('purchase-description').textContent=`${product.stock_quantity} available · ${product.price} each`;
    const quantity=$('purchase-form').elements.quantity;
    quantity.max=String(product.stock_quantity);
    quantity.value='1';
    $('purchase-message').textContent='';
    updatePurchaseTotal();
    $('purchase-dialog').showModal();
}
function updatePurchaseTotal(){
    if(!selectedProduct)return;
    const quantity=$('purchase-form').elements.quantity.valueAsNumber;
    const valid=Number.isInteger(quantity)&&quantity>=1&&quantity<=selectedProduct.stock_quantity;
    $('purchase-total').textContent=valid?`Estimated total: ${new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(Number(selectedProduct.price)*quantity)}`:'Enter a valid quantity.';
    $('purchase-submit').disabled=ordering||!valid;
}
$('purchase-form').elements.quantity.addEventListener('input',updatePurchaseTotal);
$('purchase-form').addEventListener('submit',async e=>{
    e.preventDefault();
    if(ordering||!selectedProduct||!e.target.reportValidity())return;
    const quantity=e.target.elements.quantity.valueAsNumber;
    if(!Number.isInteger(quantity)||quantity<1||quantity>selectedProduct.stock_quantity)return;
    const product=selectedProduct.id;
    ordering=true;updatePurchaseTotal();$('purchase-message').textContent='Placing your order…';
    try{
        await api('orders/',{method:'POST',body:JSON.stringify({product,quantity})});
        $('purchase-dialog').close();toast('Demo order placed.');await loadProducts();
    }catch(err){
        $('purchase-message').textContent=token?err.message:'Your session expired. Close this dialog and sign in again.';
    }finally{ordering=false;updatePurchaseTotal();}
});
$('purchase-dialog').addEventListener('cancel',e=>{if(ordering)e.preventDefault();});
async function loadOrders(reset){if(reset){orderPage=1;$('order-list').replaceChildren();}$('order-message').textContent='Loading…';$('more-orders').disabled=true;try{const data=await api(`orders/?page=${orderPage}`);for(const order of data.results){const row=element('div',undefined,'order-row');row.append(element('strong',order.product_name),element('p',`Order #${order.id} · Quantity ${order.quantity} · ${new Date(order.ordered_at).toLocaleDateString()}`,'muted'));$('order-list').append(row);}$('order-message').textContent=data.count?'':'No orders yet.';$('more-orders').hidden=!data.next;orderPage++;}catch(e){$('order-message').textContent=e.message;}finally{$('more-orders').disabled=false;}}
$('orders-button').addEventListener('click',()=>{$('orders-dialog').showModal();loadOrders(true);});$('more-orders').addEventListener('click',()=>loadOrders(false));document.querySelectorAll('[data-close]').forEach(btn=>btn.addEventListener('click',()=>{const dialog=btn.closest('dialog');if(dialog.id==='purchase-dialog'&&ordering)return;dialog.close();}));$('auth-dialog').addEventListener('close',()=>{$('auth-form').reset();pendingProduct=null;});$('filters').addEventListener('submit',e=>{e.preventDefault();page=1;loadProducts();});$('prev').addEventListener('click',()=>{page=Math.max(1,page-1);loadProducts();});$('next').addEventListener('click',()=>{page++;loadProducts();});loadCategories();loadProducts();
