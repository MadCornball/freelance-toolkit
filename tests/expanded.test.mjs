import test from 'node:test';
import assert from 'node:assert/strict';
import {validateQuote,proposalHtml,sample} from '../projects/quote_builder/ui/model.js';
import {validateTargets,overview,simulate,checksCsv} from '../projects/site_watch/ui/model.js';
import {analyze,sortRecords,exportRows} from '../projects/sales-dashboard/analytics.js';
import {parseSales} from '../projects/sales-dashboard/data.js';

test('quote sample and fractional quantity use exact HALF_UP cents',()=>{
    assert.equal(validateQuote(sample).total,'525.00');
    const data={...sample,items:[{description:'Work',quantity:'1.5',unit_price:'1.005'}]};
    assert.equal(validateQuote(data).total,'1.52');
});
test('large valid quote totals are not rounded by floating point',()=>{
    const items=Array.from({length:100},()=>({description:'Maximum',quantity:'100000',unit_price:'10000000'}));
    assert.equal(validateQuote({...sample,items}).total,'100000000000000.00');
});
test('quote rejects empty lines, invalid themes, dates, zero and overprecision',()=>{
    for(const data of [{...sample,items:[]},{...sample,theme:'red; background:url(x)'},{...sample,valid_until:'2026-02-30'},{...sample,items:[{description:'Work',quantity:'1.0001',unit_price:2}]},{...sample,items:[{description:'Work',quantity:1,unit_price:'0.001'}]}])assert.throws(()=>validateQuote(data));
});
test('proposal export escapes all user text and has no script',()=>{
    const html=proposalHtml({...sample,client:'<img src=x onerror=alert(1)>',notes:'</p><script>alert(1)</script>'});
    assert.ok(!html.includes('<script>'));assert.ok(html.includes('&lt;img'));assert.ok(html.includes('&lt;script&gt;'));
});
test('quote export is a standalone printable document',()=>{
    const html=proposalHtml({...sample,reference:'REF-1',theme:'navy',valid_until:'2027-01-01'});
    assert.match(html,/REF-1/);assert.match(html,/@media print/);assert.match(html,/2027-01-01/);assert.match(html,/#214d70/);
});
test('site target validation rejects credentials, query, ports and duplicates',()=>{
    for(const text of ['file:///etc/passwd','https://user:pass@example.com','https://example.com/?token=x','https://example.com:8000','https://example.com\nhttps://example.com',''])assert.throws(()=>validateTargets(text));
    assert.equal(validateTargets('https://example.com/\nhttps://example.org/').length,2);
});
test('site simulated reports are explicitly labelled',()=>{
    const run=simulate(['https://example.com','https://example.org']);assert.equal(run.mode,'simulated');assert.equal(run.summary.total,2);assert.equal(run.summary.healthy,1);
});
test('site median and observed success rates aggregate per target',()=>{
    const run={checks:[{url:'a',ok:true,duration_ms:100},{url:'b',ok:false,duration_ms:300}]};
    const state=overview([run,{checks:[{url:'a',ok:false,duration_ms:500}]}]);
    assert.equal(state.median,200);assert.equal(state.targets.find(t=>t.url==='a').success_rate,50);
});
test('site CSV escapes formula-looking details',()=>assert.match(checksCsv([{url:'https://example.com',error:'=1+1'}]),/'=1\+1/));
const rows=parseSales('order_id,date,category,product,quantity,unit_price\n1,2026-12-01,A,Cup,2,10\n2,2026-12-03,A,Box,1,30\n3,2026-12-04,B,Soap,1,50\n4,2026-12-05,A,Cup,3,10');
test('analytics compares equal periods and fills zero-revenue days',()=>{
    const state=analyze(rows,{from:'2026-12-04',to:'2026-12-06'});
    assert.equal(state.revenue,8000);assert.equal(state.previous.revenue,5000);assert.equal(state.growth_percent,60);assert.equal(state.daily.length,3);assert.equal(state.daily[2].revenue,0);assert.equal(state.average_order,4000);
});
test('analytics category and search apply to both periods',()=>{
    const state=analyze(rows,{from:'2026-12-04',to:'2026-12-06',category:'A',query:'Cup'});
    assert.equal(state.revenue,3000);assert.equal(state.previous.revenue,2000);assert.equal(state.products[0].units,3);
});
test('analytics zero baseline has no invented growth percentage',()=>assert.equal(analyze(rows).growth_percent,null));
test('analytics rejects reverse and oversized reporting windows',()=>{
    assert.throws(()=>analyze(rows,{from:'2026-12-05',to:'2026-12-01'}));assert.throws(()=>analyze(rows,{from:'2020-01-01',to:'2026-12-01'}));
});
test('analytics sorts copies and exports formula-safe CSV',()=>{
    assert.equal(sortRecords(rows,'revenue-desc')[0].product,'Soap');assert.equal(rows[0].product,'Cup');
    assert.match(exportRows([{...rows[0],product:'=1+1'}]),/'=1\+1/);
});
test('empty analytics has no fictitious period or orders',()=>{const state=analyze([]);assert.equal(state.orders,0);assert.equal(state.period.days,0);assert.equal(state.daily.length,0);});
