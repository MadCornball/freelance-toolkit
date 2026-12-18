// Integer arithmetic keeps preview and exports consistent, including fractional quantities.
export function decimal(value, places, maximum) {
    const text=String(value).trim();
    if(!/^\d+(\.\d{1,3})?$/.test(text)) throw Error('Use a positive number with up to three decimal places.');
    const [whole,fraction='']=text.split('.');
    const scaled=BigInt(whole)*1000n+BigInt(fraction.padEnd(3,'0'));
    if(scaled<=0n||scaled>BigInt(maximum)*1000n) throw Error('Number exceeds the supported range.');
    const divisor=10n**BigInt(3-places);
    return (scaled+divisor/2n)/divisor;
}
export const money=cents=>`${cents/100n}.${String(cents%100n).padStart(2,'0')}`;
export function validateQuote(input) {
    if(!input||typeof input!=='object'||Array.isArray(input))throw Error('Expected a proposal object.');
    const text=(key,fallback,max)=>{
        const value=input[key]??fallback;
        if(typeof value!=='string'||value.length>max)throw Error(`${key}: maximum ${max} text characters.`);
        return value.trim();
    };
    const data={title:text('title','Commercial proposal',120),sender:text('sender','Demo Studio',120),client:text('client','Example Client',120),reference:text('reference','',60),valid_until:text('valid_until','',10),notes:text('notes','',2000),theme:input.theme||'forest',currency:input.currency||'UAH'};
    if(!data.title||!data.sender||!data.client)throw Error('Title, sender and client are required.');
    if(!['UAH','USD','EUR'].includes(data.currency))throw Error('Choose UAH, USD or EUR.');
    if(!['forest','navy','plum'].includes(data.theme))throw Error('Unknown proposal theme.');
    if(data.valid_until&&(!/^\d{4}-\d{2}-\d{2}$/.test(data.valid_until)||!Number.isFinite(Date.parse(data.valid_until))||new Date(data.valid_until).toISOString().slice(0,10)!==data.valid_until))throw Error('Use a valid expiry date.');
    if(!Array.isArray(input.items)||input.items.length<1||input.items.length>100)throw Error('Provide 1–100 line items.');
    let total=0n;
    const items=input.items.map((item,index)=>{
        if(!item||typeof item.description!=='string'||!item.description.trim()||item.description.length>300)throw Error(`Item ${index+1}: enter a description (maximum 300 characters).`);
        const quantity=decimal(item.quantity,3,100000),rate=decimal(item.unit_price,2,10000000);
        if(rate===0n)throw Error(`Item ${index+1}: rate rounds to zero.`);
        const cents=(quantity*rate+500n)/1000n;total+=cents;
        return {description:item.description.trim(),quantity:String(item.quantity).trim(),unit_price:money(rate),amount:money(cents)};
    });
    return {...data,items,total:money(total)};
}
const escape=value=>String(value).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
export function proposalHtml(input) {
    const quote=validateQuote(input),accent={forest:'#205e4e',navy:'#214d70',plum:'#633b65'}[quote.theme];
    const rows=quote.items.map(item=>`<tr><td>${escape(item.description)}</td><td>${escape(item.quantity)}</td><td>${item.unit_price}</td><td>${item.amount}</td></tr>`).join('');
    return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${escape(quote.title)}</title><style>*{box-sizing:border-box}body{margin:0;background:#edf1ef;color:#203831;font:15px/1.6 system-ui,sans-serif}main{max-width:850px;margin:25px auto;background:white;padding:40px;border-top:8px solid ${accent}}h1{font-size:34px;line-height:1.15;overflow-wrap:anywhere}.brand{color:${accent};font-weight:750;letter-spacing:.08em}.meta{color:#617168}table{width:100%;border-collapse:collapse;margin:30px 0;table-layout:fixed}th,td{text-align:right;padding:12px 5px;border-bottom:1px solid #dce4dc;overflow-wrap:anywhere}th:first-child,td:first-child{text-align:left;width:48%}.total{text-align:right;font-size:25px;color:${accent}}.notes{white-space:pre-wrap;overflow-wrap:anywhere}footer{font-size:11px;color:#66756c;margin-top:35px}@media(max-width:500px){main{padding:22px 15px;margin:0}h1{font-size:27px}th,td{font-size:11px;padding:9px 3px}}@media print{body{background:white}main{margin:0;max-width:none;padding:15px}tr{break-inside:avoid}}</style></head><body><main><p class="brand">${escape(quote.sender)}</p><h1>${escape(quote.title)}</h1><p>Prepared for: <strong>${escape(quote.client)}</strong></p><p class="meta">${quote.reference?'Reference: '+escape(quote.reference):''}${quote.valid_until?' · Valid until: '+escape(quote.valid_until):''}</p><table><thead><tr><th>Deliverable</th><th>Qty</th><th>Rate</th><th>Amount</th></tr></thead><tbody>${rows}</tbody></table><p class="total">Total: <strong>${quote.total} ${quote.currency}</strong></p>${quote.notes?'<h2>Scope & terms</h2><p class="notes">'+escape(quote.notes)+'</p>':''}<footer>Commercial proposal—not a tax invoice. No tax calculation or payment collection is provided.</footer></main></body></html>`;
}
export const sample={title:'Website delivery proposal',sender:'Example Studio',client:'Example Client',reference:'DEMO-001',currency:'USD',theme:'forest',valid_until:'',notes:'Scope and acceptance criteria are agreed before work starts. This is a fictional portfolio example.',items:[{description:'Catalog implementation',quantity:'1',unit_price:'350'},{description:'Content preparation (hours)',quantity:'4',unit_price:'25'},{description:'Deployment and handover',quantity:'1',unit_price:'75'}]};
