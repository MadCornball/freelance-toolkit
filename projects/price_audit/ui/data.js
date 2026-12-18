import {parseCsv} from '../../sales-dashboard/data.js';
export function readCsv(text) {
    // The static preview supports CSV; XLSX is parsed by the local Python server.
    const first=text.replace(/^\uFEFF/,'').split(/\r?\n/)[0];
    let rows;
    if(first.includes(';')&&!first.includes(',')) {
        // Decimal commas inside semicolon files are preserved by the CSV parser.
        let converted='',quoted=false;
        for(let i=0;i<text.length;i++){
            const ch=text[i];
            if(ch==='"'){if(quoted&&text[i+1]==='"'){converted+='""';i++;continue;}quoted=!quoted;}
            converted+=!quoted&&ch===';'?',':!quoted&&ch===','?'\u0001':ch;
        }
        rows=parseCsv(converted).map(row=>row.map(cell=>cell.replace(/\u0001/g,',')));
    } else rows=parseCsv(text);
    const [header,...data]=rows;
    if(!header||!data.length||data.length>10000||header.length>30||header.some(h=>!h.trim())||new Set(header).size!==header.length||data.some(r=>r.length!==header.length))throw Error('Use unique headers and 1–10,000 rows with matching column counts.');
    return {headers:header,count:data.length,rows:data};
}
export function normalize(table,mapping){
    const columns=[mapping.sku,mapping.price,...(mapping.name?[mapping.name]:[])];
    if(columns.some(c=>!table.headers.includes(c))||new Set(columns).size!==columns.length)throw Error('Choose distinct SKU, price and optional name columns.');
    const result=new Map();
    for(const [index,row] of table.rows.entries()){
        const get=column=>column?row[table.headers.indexOf(column)]:'';
        const sku=get(mapping.sku).trim(),raw=get(mapping.price).trim().replace(',','.');
        if(!sku||result.has(sku))throw Error(`Row ${index+2}: empty or duplicate SKU.`);
        if(!/^\d{1,9}(\.\d{1,2})?$/.test(raw))throw Error(`Row ${index+2}: invalid price.`);
        const [whole,fraction='']=raw.split('.');const cents=Number(whole)*100+Number(fraction.padEnd(2,'0'));
        if(cents>99999999900)throw Error(`Row ${index+2}: price exceeds limit.`);
        result.set(sku,{sku,name:get(mapping.name),cents,price:(cents/100).toFixed(2)});
    }return result;
}
export function compare(current,supplier){
    const changes=[],unchanged=[],unknown_skus=[];
    for(const [sku,item] of [...supplier].sort(([a],[b])=>a.localeCompare(b))){
        const old=current.get(sku);
        if(!old)unknown_skus.push({sku,name:item.name,price:item.price});
        else if(old.cents===item.cents)unchanged.push(sku);
        else changes.push({sku,name:old.name,old_price:old.price,new_price:item.price,delta:((item.cents-old.cents)/100).toFixed(2),percent:old.cents?((item.cents-old.cents)/old.cents*100).toFixed(2):null});
    }
    const missing_from_supplier=[...current.values()].filter(item=>!supplier.has(item.sku)).map(({cents,...item})=>item);
    return {changes,unchanged,unknown_skus,missing_from_supplier,summary:{changed:changes.length,unchanged:unchanged.length,unknown:unknown_skus.length,missing:missing_from_supplier.length}};
}
export function csvExport(rows,columns){
    const escape=value=>{let text=String(value??'');if(/^[\s]*[=+\-@]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"';};
    return '\uFEFF'+[columns,...rows.map(row=>columns.map(c=>row[c]))].map(row=>row.map(escape).join(',')).join('\r\n');
}
