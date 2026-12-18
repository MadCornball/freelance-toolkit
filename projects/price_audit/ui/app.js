import {readCsv,normalize,compare,csvExport} from './data.js';
const $=id=>document.getElementById(id),server=document.body.dataset.mode==='server';
const files={},tables={};let report=null;
if(server){$('mode').textContent='Local Python application';$('scope').textContent='CSV and Excel (.xlsx) are processed by your local Python server. Files remain in memory; originals and shop databases are never changed.';}
function error(e){$('error').textContent=e.message;$('error').hidden=false;}
async function api(path,data){const response=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const result=await response.json();if(!response.ok)throw Error(result.error||'Request failed');return result;}
function mapping(side){return Object.fromEntries(['sku','price','name'].map(key=>[key,$(`${side}-${key}`).value]));}
function showTable(side,table){
    tables[side]=table;
    for(const key of ['sku','price','name']){
        const select=$(`${side}-${key}`);select.replaceChildren(new Option(key==='name'?'No name column':'Choose a column',''));
        table.headers.forEach(h=>select.append(new Option(h,h)));
        const aliases={sku:['sku','article','артикул','код'],price:['price','ціна','цена'],name:['name','назва','название']};
        select.value=table.headers.find(h=>aliases[key].includes(h.toLowerCase()))||'';
    }
    $(`${side}-info`).textContent=`${table.count} rows · ${table.headers.join(' / ')}`;
    $('results').hidden=true;report=null;
}
for(const side of ['current','supplier']){
    $(`${side}-file`).addEventListener('change',async event=>{
        try{
            const file=event.target.files[0];if(!file)return;if(file.size>2*1024*1024)throw Error('Maximum file size: 2 MB.');
            let table;
            if(server){
                const bytes=new Uint8Array(await file.arrayBuffer());let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
                files[side]={name:file.name,content:btoa(binary)};table=await api('/api/inspect',files[side]);
            }else{if(!file.name.toLowerCase().endsWith('.csv'))throw Error('Excel requires the local Python application. Browser preview accepts CSV.');table=readCsv(await file.text());}
            showTable(side,table);$('error').hidden=true;
        }catch(e){delete files[side];delete tables[side];$(`${side}-info`).textContent='File rejected. Please load a valid file.';report=null;$('results').hidden=true;error(e);}
    });
    for(const key of ['sku','price','name'])$(`${side}-${key}`).addEventListener('change',()=>{$('results').hidden=true;report=null;});
}
const samples={current:'sku,name,price\nCUP-250,Paper cups,52.50\nBOX-500,Kraft box,5.00\nTEA-100,Tea filters,58.00\nOLD-1,Retired item,10.00',supplier:'sku,name,price\nCUP-250,Paper cups,55.00\nBOX-500,Kraft box,6.50\nTEA-100,Tea filters,58.00\nNEW-1,New item,12.00'};
function sample(){for(const side of ['current','supplier']){files[side]={name:side+'.csv',content:btoa(samples[side])};showTable(side,readCsv(samples[side]));$(`${side}-file`).value='';}$('error').hidden=true;}
$('sample').addEventListener('click',sample);
$('compare').addEventListener('click',async()=>{
    $('compare').disabled=true;
    try{
        if(!tables.current||!tables.supplier)throw Error('Load both price lists first.');
        report=server?await api('/api/compare',{current:files.current,supplier:files.supplier,current_mapping:mapping('current'),supplier_mapping:mapping('supplier')}):compare(normalize(tables.current,mapping('current')),normalize(tables.supplier,mapping('supplier')));
        for(const key of ['changed','unchanged','unknown','missing'])$(key).textContent=report.summary[key];
        $('results').hidden=false;$('error').hidden=true;render();
    }catch(e){error(e);}finally{$('compare').disabled=false;}
});
function selected(){const query=$('search').value.toLowerCase();return report[$('view').value].filter(row=>(row.sku+' '+row.name).toLowerCase().includes(query));}
function columns(){return $('view').value==='changes'?['sku','name','old_price','new_price','delta','percent']:['sku','name','price'];}
function render(){if(!report)return;const rows=selected(),cols=columns();$('head').replaceChildren();$('rows').replaceChildren();const heading=document.createElement('tr');cols.forEach(key=>{const th=document.createElement('th');th.textContent=key.replaceAll('_',' ');heading.append(th);});$('head').append(heading);rows.slice(0,200).forEach(item=>{const row=document.createElement('tr');cols.forEach(key=>{const td=document.createElement('td');td.textContent=item[key]??'—';row.append(td);});$('rows').append(row);});$('row-count').textContent=`${rows.length} matching rows`;}
$('view').addEventListener('change',render);$('search').addEventListener('input',render);
function download(content,type,name){const url=URL.createObjectURL(new Blob([content],{type}));const link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$('csv').addEventListener('click',()=>download(csvExport(selected(),columns()),'text/csv','price-audit-'+$('view').value+'.csv'));
$('json').addEventListener('click',()=>download(JSON.stringify(report,null,2),'application/json','price-audit.json'));
sample();
