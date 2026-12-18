export function parseCsv(text) {
    const rows=[];let row=[],cell='',quoted=false,closed=false;
    text=text.replace(/^\uFEFF/,'');
    for(let i=0;i<text.length;i++) {
        const ch=text[i];
        if(closed && ![',','\n','\r'].includes(ch)) throw Error('Unexpected character after quoted field');
        if(ch==='"') {
            if(quoted && text[i+1]==='"') {cell+='"';i++;}
            else if(quoted) {quoted=false;closed=true;}
            else if(cell==='') quoted=true;
            else throw Error('Unexpected quote in CSV');
        } else if(ch===',' && !quoted) {row.push(cell);cell='';closed=false;}
        else if((ch==='\n'||ch==='\r') && !quoted) {
            if(ch==='\r'&&text[i+1]==='\n') i++;
            row.push(cell);if(row.some(value=>value!=='')) rows.push(row);row=[];cell='';closed=false;
        } else cell+=ch;
    }
    if(quoted) throw Error('Unclosed quoted field');
    row.push(cell);if(row.some(value=>value!=='')) rows.push(row);
    return rows;
}

export function parseSales(text) {
    const [header,...rows]=parseCsv(text);
    const fields=['order_id','date','category','product','quantity','unit_price'];
    if(!header || fields.some(key=>!header.includes(key)) || new Set(header).size!==header.length) throw Error('Required CSV columns: '+fields.join(', '));
    if(rows.length>10000) throw Error('Maximum: 10,000 rows');
    return rows.map((row,index)=>{
        if(row.length!==header.length) throw Error(`Row ${index+2}: incorrect column count`);
        const item=Object.fromEntries(header.map((key,i)=>[key,row[i]]));
        if(!/^\d{4}-\d{2}-\d{2}$/.test(item.date) || !Number.isFinite(Date.parse(item.date)) || new Date(item.date).toISOString().slice(0,10)!==item.date) throw Error(`Row ${index+2}: invalid date`);
        if(!/^\d+$/.test(item.quantity) || +item.quantity<1 || +item.quantity>1000000) throw Error(`Row ${index+2}: invalid quantity`);
        if(!/^\d{1,7}(\.\d{1,2})?$/.test(item.unit_price)) throw Error(`Row ${index+2}: invalid price`);
        if(!item.order_id.trim() || !item.category.trim() || !item.product.trim()) throw Error(`Row ${index+2}: empty identifier or label`);
        const [whole,fraction='']=item.unit_price.split('.');
        const cents=Number(whole)*100+Number(fraction.padEnd(2,'0'));
        return {...item,quantity:Number(item.quantity),cents,revenue:cents*Number(item.quantity)};
    });
}

export function summarize(rows,{category='',from='',to=''}={}) {
    const filtered=rows.filter(r=>(!category||r.category===category)&&(!from||r.date>=from)&&(!to||r.date<=to));
    const groups=new Map();
    let revenue=0,units=0;
    for(const row of filtered) {
        revenue+=row.revenue;units+=row.quantity;
        if(!Number.isSafeInteger(revenue)) throw Error('Total exceeds safe integer range');
        groups.set(row.category,(groups.get(row.category)||0)+row.revenue);
    }
    return {revenue,units,orders:new Set(filtered.map(r=>r.order_id)).size,rows:filtered.length,
        groups:[...groups].sort((a,b)=>b[1]-a[1]),filtered};
}
