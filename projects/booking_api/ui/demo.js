export const services={consultation:30,'implementation-review':60};
export function interval(service,value,now=new Date()){
    const start=new Date(value),end=new Date(+start+(services[service]||0)*60000);
    if(!services[service]||!Number.isFinite(+start)||start<=now||[0,6].includes(start.getUTCDay())||start.getUTCHours()<9||end.toISOString().slice(0,10)!==start.toISOString().slice(0,10)||end.getUTCHours()>17||(end.getUTCHours()===17&&end.getUTCMinutes()>0)||![0,30].includes(start.getUTCMinutes())||start.getUTCSeconds()||start.getUTCMilliseconds())throw Error('Choose a future weekday slot, 09:00–17:00 UTC.');
    return {starts_at:start.toISOString(),ends_at:end.toISOString()};
}
export function overlaps(rows,start,end,exclude=''){
    return rows.some(row=>row.status==='active'&&row.id!==exclude&&+new Date(row.starts_at)<+new Date(end)&&+new Date(row.ends_at)>+new Date(start));
}
export class DemoStore{
    constructor(storage=localStorage){this.storage=storage;this.key='project-lab-bookings-v2';}
    read(){try{const rows=JSON.parse(this.storage.getItem(this.key)||'[]');return Array.isArray(rows)?rows:[];}catch{return [];}}
    save(rows){this.storage.setItem(this.key,JSON.stringify(rows));}
    available(service,date){const rows=this.read(),slots=[];for(let minute=540;minute<1020;minute+=30){try{const times=interval(service,`${date}T${String(Math.floor(minute/60)).padStart(2,'0')}:${String(minute%60).padStart(2,'0')}:00Z`);if(!overlaps(rows,times.starts_at,times.ends_at))slots.push(times.starts_at);}catch{}}return slots;}
    book(data){const name=String(data.customer||'').trim();if(!name||name.length>80)throw Error('Enter a name with 1–80 characters.');const rows=this.read(),times=interval(data.service,data.starts_at);if(overlaps(rows,times.starts_at,times.ends_at))throw Error('This interval is already booked. Choose another time.');const row={id:crypto.randomUUID(),management_token:crypto.randomUUID(),service:data.service,customer:name,...times,status:'active'};rows.push(row);this.save(rows);return row;}
    list(){return this.read().sort((a,b)=>b.starts_at.localeCompare(a.starts_at));}
    cancel(id){const rows=this.read(),row=rows.find(r=>r.id===id);if(!row)throw Error('Appointment not found.');row.status='cancelled';this.save(rows);return row;}
    reschedule(id,value){const rows=this.read(),row=rows.find(r=>r.id===id&&r.status==='active');if(!row)throw Error('Active appointment not found.');const times=interval(row.service,value);if(overlaps(rows,times.starts_at,times.ends_at,id))throw Error('This interval is already booked.');Object.assign(row,times);this.save(rows);return row;}
}
