import {summarize} from './data.js';
const DAY=86400000;
function isoDay(value){if(!/^\d{4}-\d{2}-\d{2}$/.test(value)||!Number.isFinite(Date.parse(value))||new Date(value).toISOString().slice(0,10)!==value)throw Error('Choose valid ISO dates.');return Date.parse(value);}
export function analyze(rows,filters={}){
    const dates=rows.map(row=>row.date).sort(),from=filters.from||dates[0]||'',to=filters.to||dates.at(-1)||'';
    let days=0,previousFrom='',previousTo='';
    if(from&&to){const start=isoDay(from),end=isoDay(to);days=(end-start)/DAY+1;if(days<1||days>366)throw Error('Choose an ordered reporting period of 1–366 days.');previousFrom=new Date(start-days*DAY).toISOString().slice(0,10);previousTo=new Date(start-DAY).toISOString().slice(0,10);}
    const query=(filters.query||'').trim().toLowerCase(),pool=query?rows.filter(row=>(row.product+' '+row.order_id).toLowerCase().includes(query)):rows;
    const current=summarize(pool,{category:filters.category||'',from,to});
    const previous=previousFrom?summarize(pool,{category:filters.category||'',from:previousFrom,to:previousTo}):summarize([]);
    const products=new Map(),daily=new Map();
    for(const row of current.filtered){
        const key=JSON.stringify([row.product,row.category]),item=products.get(key)||{product:row.product,category:row.category,revenue:0,units:0};item.revenue+=row.revenue;item.units+=row.quantity;products.set(key,item);
        daily.set(row.date,(daily.get(row.date)||0)+row.revenue);
    }
    const trend=[];if(days)for(let i=0;i<days;i++){const date=new Date(isoDay(from)+i*DAY).toISOString().slice(0,10);trend.push({date,revenue:daily.get(date)||0});}
    const average=current.orders?Number((BigInt(current.revenue)+BigInt(Math.floor(current.orders/2)))/BigInt(current.orders)):0;
    const growth=previous.revenue?Math.round((current.revenue-previous.revenue)/previous.revenue*10000)/100:null;
    return {...current,average_order:average,period:{from,to,days},previous:{from:previousFrom,to:previousTo,revenue:previous.revenue,orders:previous.orders},growth_percent:growth,daily:trend,products:[...products.values()].sort((a,b)=>b.revenue-a.revenue||a.product.localeCompare(b.product))};
}
export function sortRecords(rows,key='date-desc'){
    const result=[...rows];
    const order={'date-desc':(a,b)=>b.date.localeCompare(a.date),'date-asc':(a,b)=>a.date.localeCompare(b.date),'revenue-desc':(a,b)=>b.revenue-a.revenue,'product':(a,b)=>a.product.localeCompare(b.product)};
    if(!order[key])throw Error('Unknown table sort order.');
    return result.sort(order[key]);
}
export function exportRows(rows){
    const columns=['order_id','date','category','product','quantity','unit_price'];
    const cell=value=>{let text=String(value??'');if(/^\s*[=+\-@]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"';};
    return '\uFEFF'+[columns,...rows.map(row=>columns.map(key=>row[key]))].map(row=>row.map(cell).join(',')).join('\r\n');
}
