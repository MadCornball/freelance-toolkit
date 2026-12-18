import {parseSales} from './data.js';
import {analyze,sortRecords,exportRows} from './analytics.js';
const $=id=>document.getElementById(id);
const money=cents=>new Intl.NumberFormat('en-UA',{style:'currency',currency:'UAH'}).format(cents/100);
let data=[],state=null,page=1;
const sample=`order_id,date,category,product,quantity,unit_price
S-100,2026-12-01,Packaging,Paper cups,10,52.50
S-100,2026-12-01,Packaging,Kraft boxes,8,14.00
S-101,2026-12-02,Cleaning,Surface cleaner,4,97.00
S-102,2026-12-03,Accessories,Wooden stirrers,6,33.00
S-103,2026-12-04,Cleaning,Microfiber cloth,5,20.00
S-104,2026-12-05,Packaging,Paper plates,3,75.00
S-105,2026-12-06,Accessories,Tea filters,4,58.00`;
function showError(error){$('error').hidden=false;$('error').textContent=error.message;for(const key of ['export','csv','print'])$(key).disabled=true;}
function load(text,name){
    const parsed=parseSales(text);analyze(parsed); // Validate the full report before replacing the previous dataset.
    data=parsed;$('source').textContent=name;$('category').replaceChildren(new Option('All categories',''));
    [...new Set(data.map(row=>row.category))].sort().forEach(category=>$('category').append(new Option(category,category)));
    for(const key of ['from','to','query'])$(key).value='';page=1;render();
}
function filters(){return {category:$('category').value,from:$('from').value,to:$('to').value,query:$('query').value};}
function appendRow(id,values){const row=document.createElement('tr');values.forEach(value=>{const cell=document.createElement('td');cell.textContent=value;row.append(cell);});$(id).append(row);}
function render(){
    try{
        const next=analyze(data,filters());state=next;$('error').hidden=true;for(const key of ['export','csv','print'])$(key).disabled=false;
        $('revenue').textContent=money(state.revenue);for(const key of ['orders','units','rows'])$(key).textContent=state[key];
        $('average').textContent=money(state.average_order);$('previous').textContent=money(state.previous.revenue);
        $('growth').textContent=state.growth_percent===null?'No baseline':`${state.growth_percent>0?'+':''}${state.growth_percent}%`;
        $('period').textContent=state.period.from?`${state.period.from} → ${state.period.to} (${state.period.days} days), compared with ${state.previous.from} → ${state.previous.to}`:'No reporting period: dataset is empty.';
        renderCategories();renderTrend();renderProducts();renderTable();return true;
    }catch(error){showError(error);return false;}
}
function renderCategories(){
    $('chart').replaceChildren();const maximum=Math.max(1,...state.groups.map(group=>group[1]));
    for(const [name,revenue] of state.groups){const row=document.createElement('div');row.className='bar-row';const label=document.createElement('span');label.textContent=name;const track=document.createElement('div');track.className='bar-track';const bar=document.createElement('div');bar.className='bar';bar.style.width=`${revenue/maximum*100}%`;track.append(bar);const value=document.createElement('span');value.className='bar-value';value.textContent=money(revenue);row.append(label,track,value);$('chart').append(row);}
    if(!state.groups.length)$('chart').textContent='No records match these filters.';
}
function renderTrend(){
    $('trend').replaceChildren();if(!state.daily.length){$('trend').textContent='No daily observations.';return;}
    const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 920 230');svg.setAttribute('role','img');svg.setAttribute('aria-label',`Daily revenue from ${state.period.from} to ${state.period.to}; total ${money(state.revenue)}.`);
    const maximum=Math.max(1,...state.daily.map(day=>day.revenue)),width=840/state.daily.length;
    state.daily.forEach((day,index)=>{const bar=document.createElementNS(ns,'rect');bar.setAttribute('x',String(50+index*width));bar.setAttribute('y',String(185-day.revenue/maximum*155));bar.setAttribute('width',String(Math.max(.5,width*.8)));bar.setAttribute('height',String(day.revenue/maximum*155));bar.setAttribute('fill','#177b72');const title=document.createElementNS(ns,'title');title.textContent=day.date+': '+money(day.revenue);bar.append(title);svg.append(bar);});
    for(const [x,y,text] of [[50,20,money(maximum)],[50,215,state.period.from],[760,215,state.period.to]]){const label=document.createElementNS(ns,'text');label.setAttribute('x',x);label.setAttribute('y',y);label.setAttribute('fill','#667782');label.setAttribute('font-size','12');label.textContent=text;svg.append(label);}
    $('trend').append(svg);
}
function renderProducts(){
    $('products').replaceChildren();state.products.slice(0,10).forEach(item=>appendRow('products',[item.product,item.category,item.units,money(item.revenue)]));
    const leading=state.groups[0];$('insight').textContent=leading&&state.revenue?`${leading[0]} accounts for ${Math.round(leading[1]/state.revenue*100)}% of selected revenue. ${state.orders} distinct orders are represented.`:'No revenue in the current selection.';
}
function renderTable(){
    if(!state)return;const rows=sortRecords(state.filtered,$('sort').value),size=Number($('page-size').value),pages=Math.max(1,Math.ceil(rows.length/size));page=Math.min(Math.max(1,page),pages);
    $('records').replaceChildren();rows.slice((page-1)*size,page*size).forEach(item=>appendRow('records',[item.date,item.product,item.category,item.quantity,money(item.revenue)]));
    $('page-label').textContent=`Page ${page} / ${pages} · ${rows.length} records`;$('page-prev').disabled=page<=1;$('page-next').disabled=page>=pages;
}
for(const id of ['category','from','to'])$(id).addEventListener('change',()=>{page=1;render();});$('query').addEventListener('input',()=>{page=1;render();});
for(const id of ['sort','page-size'])$(id).addEventListener('change',()=>{page=1;renderTable();});$('page-prev').addEventListener('click',()=>{page--;renderTable();});$('page-next').addEventListener('click',()=>{page++;renderTable();});
$('sample').addEventListener('click',()=>{$('file').value='';load(sample,'Fictional sample data');});
$('file').addEventListener('change',async event=>{const file=event.target.files[0];if(!file)return;try{if(file.size>2*1024*1024)throw Error('File limit: 2 MB');load(await file.text(),file.name);}catch(error){showError(error);}});
$('reset').addEventListener('click',()=>{for(const id of ['category','from','to','query'])$(id).value='';page=1;render();});
function download(content,type,name){const url=URL.createObjectURL(new Blob([content],{type}));const link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$('export').addEventListener('click',()=>{if(!render())return;const {filtered,...report}=state;download(JSON.stringify({...report,currency:'UAH',money_unit:'cents',filters:filters()},null,2),'application/json','sales-summary.json');});
$('csv').addEventListener('click',()=>{if(render())download(exportRows(sortRecords(state.filtered,$('sort').value)),'text/csv','sales-records.csv');});
$('print').addEventListener('click',()=>{if(render())window.print();});
load(sample,'Fictional sample data');
