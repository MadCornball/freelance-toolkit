import {DemoStore,services} from './demo.js';
const $=id=>document.getElementById(id),server=document.body.dataset.mode==='server',store=new DemoStore();
let month=new Date(),selectedDate='',selectedTime='',receipt=null,adminKey='',managerOpen=false,bookings=[];
month=new Date(Date.UTC(month.getUTCFullYear(),month.getUTCMonth(),1));
if(server){$('mode').textContent='Local Python + SQLite';$('scope').textContent='Appointments are stored in your local SQLite database. No messages or payments are sent. The manager requires the private administrator key printed by your server.';$('admin-note').textContent='Administrator access is required to list client details, cancel or move appointments. The key stays in memory and is cleared when the workspace is locked.';$('admin-key-label').hidden=false;$('admin-open').textContent='Unlock workspace';}
function fail(e){$('error').textContent=e.message;$('error').hidden=false;}
function success(text){$('success').textContent=text;$('success').hidden=false;$('error').hidden=true;}
async function api(path,body,admin=false){const headers={};if(body)headers['Content-Type']='application/json';if(admin)headers.Authorization='Bearer '+adminKey;const response=await fetch(path,{method:body?'POST':'GET',headers,body:body?JSON.stringify(body):undefined});const result=await response.json();if(!response.ok)throw Error(result.error||'Request failed');return result;}
function dateString(date){return date.toISOString().slice(0,10);}
function display(value){return new Date(value).toLocaleString('en-GB',{timeZone:'UTC',dateStyle:'medium',timeStyle:'short'})+' UTC';}
function renderReceipt(){if(!receipt)return;$('receipt-title').textContent=receipt.status==='cancelled'?'Appointment cancelled':'Appointment confirmed';$('receipt-info').textContent=`${receipt.customer} · ${display(receipt.starts_at)} · reference ${receipt.id}`;$('receipt').hidden=false;$('cancel-own').disabled=receipt.status==='cancelled';}
function calendar(){
    $('month').textContent=month.toLocaleDateString('en-GB',{timeZone:'UTC',month:'long',year:'numeric'});$('calendar').replaceChildren();
    for(const day of ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']){const label=document.createElement('span');label.className='weekday';label.textContent=day;$('calendar').append(label);}
    const offset=(month.getUTCDay()+6)%7;for(let i=0;i<offset;i++){const empty=document.createElement('span');empty.className='empty';$('calendar').append(empty);}
    const today=new Date(),min=dateString(today),max=dateString(new Date(+today+90*86400000));
    const days=new Date(Date.UTC(month.getUTCFullYear(),month.getUTCMonth()+1,0)).getUTCDate();
    for(let day=1;day<=days;day++){
        const date=new Date(Date.UTC(month.getUTCFullYear(),month.getUTCMonth(),day)),key=dateString(date),button=document.createElement('button');button.type='button';button.textContent=day;button.dataset.date=key;button.setAttribute('aria-label',key);button.setAttribute('aria-pressed',String(key===selectedDate));button.disabled=key<min||key>max||[0,6].includes(date.getUTCDay());button.addEventListener('click',()=>{selectedDate=key;selectedTime='';calendar();loadSlots();});$('calendar').append(button);
    }
    $('previous').disabled=dateString(month).slice(0,7)<=min.slice(0,7);$('next').disabled=dateString(month).slice(0,7)>=max.slice(0,7);
}
async function loadSlots(){
    selectedTime='';$('book').disabled=true;$('selection').textContent='Select an available time.';$('slots').replaceChildren();if(!selectedDate)return;
    const requestedDate=selectedDate,service=$('service').value;$('date-label').textContent='Loading availability…';
    try{
        const slots=server?(await api(`/api/availability?date=${selectedDate}&service=${service}`)).slots:store.available(service,selectedDate);
        if(requestedDate!==selectedDate||service!==$('service').value)return;
        $('date-label').textContent=selectedDate+' · '+(slots.length?'available times':'No free slots. Choose another date.');
        slots.forEach(time=>{const button=document.createElement('button');button.type='button';button.textContent=new Date(time).toISOString().slice(11,16);button.dataset.time=time;button.setAttribute('aria-pressed','false');button.addEventListener('click',()=>{selectedTime=time;for(const other of $('slots').children)other.setAttribute('aria-pressed',String(other===button));$('selection').textContent=display(time)+` · ${services[service]} minutes`;$('book').disabled=false;});$('slots').append(button);});
    }catch(e){fail(e);}
}
for(const [id,step] of [['previous',-1],['next',1]])$(id).addEventListener('click',()=>{month=new Date(Date.UTC(month.getUTCFullYear(),month.getUTCMonth()+step,1));calendar();});
$('service').addEventListener('change',loadSlots);
$('booking-form').addEventListener('submit',async event=>{event.preventDefault();$('book').disabled=true;try{const data={service:$('service').value,customer:$('customer').value,starts_at:selectedTime};receipt=server?await api('/api/bookings',data):store.book(data);renderReceipt();success('Appointment confirmed.');await loadSlots();if(managerOpen)await refresh();}catch(e){fail(e);await loadSlots();}});
$('download').addEventListener('click',()=>{if(!receipt)return;const url=URL.createObjectURL(new Blob([JSON.stringify(receipt,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download='booking-receipt.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
$('cancel-own').addEventListener('click',async()=>{try{if(server)await api(`/api/bookings/${receipt.id}/cancel`,{management_token:receipt.management_token});else store.cancel(receipt.id);receipt.status='cancelled';renderReceipt();success('Appointment cancelled. The time is available again.');await loadSlots();if(managerOpen)await refresh();}catch(e){fail(e);}});
async function refresh(){bookings=server?(await api('/api/admin/bookings',null,true)).bookings:store.list();const own=receipt&&bookings.find(row=>row.id===receipt.id);if(own){Object.assign(receipt,own);renderReceipt();}renderAdmin();}
function renderAdmin(){
    const status=$('status-filter').value,rows=bookings.filter(row=>status==='all'||row.status===status);$('admin-count').textContent=`${rows.length} appointments · most recent 200 on the server`;$('admin-list').replaceChildren();
    for(const row of rows){
        const item=document.createElement('article');item.className='admin-item';const title=document.createElement('strong');title.textContent=row.customer;const info=document.createElement('p');info.textContent=`${row.service} · ${display(row.starts_at)} · ${row.status}`;item.append(title,info);
        if(row.status==='active'){
            const actions=document.createElement('div');actions.className='actions';const input=document.createElement('input');input.type='datetime-local';input.step='1800';input.value=new Date(row.starts_at).toISOString().slice(0,16);input.setAttribute('aria-label',`New UTC time for ${row.customer}`);
            const move=document.createElement('button');move.textContent='Move (UTC)';move.type='button';move.className='secondary';move.addEventListener('click',async()=>{move.disabled=true;try{if(!input.value)throw Error('Choose a date and time.');const starts_at=input.value+':00Z';if(server)await api(`/api/admin/bookings/${row.id}/reschedule`,{starts_at},true);else store.reschedule(row.id,starts_at);success('Appointment moved.');await refresh();await loadSlots();}catch(e){fail(e);}finally{move.disabled=false;}});
            const cancel=document.createElement('button');cancel.textContent='Cancel';cancel.type='button';cancel.className='danger';cancel.addEventListener('click',async()=>{cancel.disabled=true;try{if(server)await api(`/api/admin/bookings/${row.id}/cancel`,{},true);else store.cancel(row.id);success('Appointment cancelled.');await refresh();await loadSlots();}catch(e){fail(e);}finally{cancel.disabled=false;}});
            actions.append(input,move,cancel);item.append(actions);
        }$('admin-list').append(item);
    }
}
$('admin-form').addEventListener('submit',async event=>{event.preventDefault();adminKey=$('admin-key').value;$('admin-key').value='';try{await refresh();managerOpen=true;$('admin-workspace').hidden=false;$('admin-close').hidden=false;success('Manager workspace opened.');}catch(e){adminKey='';fail(e);}});
$('admin-close').addEventListener('click',()=>{adminKey='';managerOpen=false;bookings=[];$('admin-list').replaceChildren();$('admin-workspace').hidden=true;$('admin-close').hidden=true;});
$('refresh').addEventListener('click',()=>refresh().catch(fail));$('status-filter').addEventListener('change',renderAdmin);
window.addEventListener('storage',()=>{if(!server){loadSlots();if(managerOpen)refresh().catch(fail);}});
calendar();
