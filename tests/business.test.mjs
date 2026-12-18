import test from 'node:test';
import assert from 'node:assert/strict';
import {readCsv,normalize,compare,csvExport} from '../projects/price_audit/ui/data.js';
import {DemoStore,interval,overlaps} from '../projects/booking_api/ui/demo.js';
test('price mapping, exact SKU, delta, zero baseline and missing',()=>{
    const mapping={sku:'Article',price:'Cost',name:'Title'};
    const current=normalize(readCsv('Article,Cost,Title\nA,0,Cup\nB,10,Box'),mapping);
    const supplier=normalize(readCsv('Article,Cost,Title\nA,5,Cup\nC,10,New'),mapping);
    const report=compare(current,supplier);assert.equal(report.changes[0].percent,null);assert.equal(report.changes[0].delta,'5.00');assert.equal(report.summary.missing,1);assert.equal(report.summary.unknown,1);
});
test('semicolon decimal-comma files supported',()=>{
    const prices=normalize(readCsv('sku;price\nA;12,50'),{sku:'sku',price:'price'});assert.equal(prices.get('A').price,'12.50');
});
test('price duplicate identifiers and invalid money rejected',()=>{
    for(const text of ['sku,price\nA,1\nA,2','sku,price\nA,NaN','sku,price\nA,-1','sku,price\nA,1.001'])assert.throws(()=>normalize(readCsv(text),{sku:'sku',price:'price'}));
});
test('CSV report formula text escaped',()=>assert.match(csvExport([{name:'=1+1'}],['name']),/'=1\+1/));
test('schedule rejects weekends, past and outside working hours',()=>{
    const now=new Date('2030-01-07T08:00:00Z');
    for(const time of ['2030-01-06T10:00:00Z','2030-01-07T08:00:00Z','2030-01-07T10:15:00Z'])assert.throws(()=>interval('consultation',time,now));
    assert.equal(interval('consultation','2030-01-07T10:00:00Z',now).ends_at,'2030-01-07T10:30:00.000Z');
});
test('overlap allows adjacent and cancelled appointments',()=>{
    const row={id:'1',status:'active',starts_at:'2030-01-07T10:00:00Z',ends_at:'2030-01-07T10:30:00Z'};
    assert.equal(overlaps([row],'2030-01-07T10:30:00Z','2030-01-07T11:00:00Z'),false);
    assert.equal(overlaps([row],'2030-01-07T10:00:00Z','2030-01-07T10:30:00Z'),true);
    assert.equal(overlaps([{...row,status:'cancelled'}],row.starts_at,row.ends_at),false);
});
test('browser demo persists, conflicts, moves and cancels',()=>{
    let saved=null;const storage={getItem:()=>saved,setItem:(key,value)=>{saved=value;}};const store=new DemoStore(storage);
    const date=new Date();date.setUTCDate(date.getUTCDate()+2);while([0,6].includes(date.getUTCDay()))date.setUTCDate(date.getUTCDate()+1);const day=date.toISOString().slice(0,10);
    const payload={service:'consultation',customer:'Example',starts_at:day+'T10:00:00Z'};
    const row=store.book(payload);assert.throws(()=>store.book(payload));assert.equal(new DemoStore(storage).list().length,1);
    store.reschedule(row.id,day+'T11:00:00Z');store.cancel(row.id);assert.equal(store.list()[0].status,'cancelled');assert.doesNotThrow(()=>store.book(payload));
});
