import {parseSales,summarize} from './data.js';
const $=id=>document.getElementById(id);
const money=cents=>new Intl.NumberFormat('en-UA',{style:'currency',currency:'UAH'}).format(cents/100);
let data=[];
const sample=`order_id,date,category,product,quantity,unit_price
S-100,2026-12-01,Packaging,Paper cups,10,52.50
S-100,2026-12-01,Packaging,Kraft boxes,8,14.00
S-101,2026-12-02,Cleaning,Surface cleaner,4,97.00
S-102,2026-12-03,Accessories,Wooden stirrers,6,33.00
S-103,2026-12-04,Cleaning,Microfiber cloth,5,20.00
S-104,2026-12-05,Packaging,Paper plates,3,75.00
S-105,2026-12-06,Accessories,Tea filters,4,58.00`;
function showError(error){$('error').hidden=false;$('error').textContent=error.message;}
function load(text,name){
    const parsed=parseSales(text); // Keep the previous dataset if validation fails.
    data=parsed;$('error').hidden=true;$('source').textContent=name;
    $('category').replaceChildren(new Option('All categories',''));
    [...new Set(data.map(r=>r.category))].sort().forEach(c=>$('category').append(new Option(c,c)));
    $('from').value='';$('to').value='';render();
}
function summary(){return summarize(data,{category:$('category').value,from:$('from').value,to:$('to').value});}
function render(){
    const state=summary();
    $('revenue').textContent=money(state.revenue);
    for(const key of ['orders','units','rows']) $(key).textContent=state[key];
    $('chart').replaceChildren();
    const maximum=Math.max(1,...state.groups.map(g=>g[1]));
    for(const [name,revenue] of state.groups){
        const row=document.createElement('div');row.className='bar-row';
        const label=document.createElement('span');label.textContent=name;
        const track=document.createElement('div');track.className='bar-track';
        const bar=document.createElement('div');bar.className='bar';bar.style.width=`${revenue/maximum*100}%`;
        track.append(bar);
        const value=document.createElement('span');value.className='bar-value';value.textContent=money(revenue);
        row.append(label,track,value);$('chart').append(row);
    }
    if(!state.groups.length) $('chart').textContent='No records match these filters.';
    $('records').replaceChildren();
    state.filtered.slice(0,100).forEach(item=>{
        const row=document.createElement('tr');
        [item.date,item.product,item.category,item.quantity,money(item.revenue)].forEach(value=>{const cell=document.createElement('td');cell.textContent=value;row.append(cell);});
        $('records').append(row);
    });
}
$('sample').addEventListener('click',()=>{$('file').value='';load(sample,'Fictional sample data');});
$('file').addEventListener('change',async event=>{
    const file=event.target.files[0];if(!file)return;
    try{if(file.size>2*1024*1024)throw Error('File limit: 2 MB');load(await file.text(),file.name);}catch(error){showError(error);}
});
for(const id of ['category','from','to']) $(id).addEventListener('change',()=>{try{render();}catch(error){showError(error);}});
$('reset').addEventListener('click',()=>{for(const id of ['category','from','to'])$(id).value='';render();});
$('export').addEventListener('click',()=>{
    const {filtered,...totals}=summary();
    const url=URL.createObjectURL(new Blob([JSON.stringify({...totals,currency:'UAH',money_unit:'cents'},null,2)],{type:'application/json'}));
    const link=document.createElement('a');link.href=url;link.download='sales-summary.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
load(sample,'Fictional sample data');
