import test from 'node:test';
import assert from 'node:assert/strict';
import {parseCsv, parseSales, summarize} from '../projects/sales-dashboard/data.js';
const header='order_id,date,category,product,quantity,unit_price\n';
test('CSV supports BOM, CRLF, quoted commas and escaped quotes',()=>{
    assert.deepEqual(parseCsv('\uFEFFa,b\r\n"x,y","a""b"\r\n'),[['a','b'],['x,y','a"b']]);
});
test('CSV supports embedded newlines',()=>assert.deepEqual(parseCsv('"a\nb",c'),[['a\nb','c']]));
test('malformed quotes are rejected',()=>{
    for(const text of ['"unclosed','a"b,c','"a"x,b']) assert.throws(()=>parseCsv(text));
});
test('money uses integer cents and orders are distinct',()=>{
    const rows=parseSales(header+'1,2026-12-01,A,Cup,3,0.10\n1,2026-12-02,B,Box,2,0.20');
    assert.equal(summarize(rows).revenue,70);assert.equal(summarize(rows).orders,1);assert.equal(summarize(rows).units,5);
});
test('category and inclusive date filters',()=>{
    const rows=parseSales(header+'1,2026-12-01,A,Cup,1,1\n2,2026-12-02,B,Box,1,2');
    assert.equal(summarize(rows,{category:'A',from:'2026-12-01',to:'2026-12-01'}).revenue,100);
    assert.equal(summarize(rows,{category:'missing'}).rows,0);
});
test('invalid dates, prices, quantity and missing labels rejected',()=>{
    for(const row of ['1,2026-02-30,A,Cup,1,2','1,2026-12-01,A,Cup,0,2','1,2026-12-01,A,Cup,1,NaN','1,2026-12-01,A,Cup,1,1.234','1,2026-12-01,,Cup,1,2']) assert.throws(()=>parseSales(header+row));
});
test('missing headers and incorrect field count rejected',()=>{
    assert.throws(()=>parseSales('a,b\n1,2'));assert.throws(()=>parseSales(header+'1,2'));
});
test('untrusted labels remain ordinary strings',()=>{
    const rows=parseSales(header+'1,2026-12-01,<img src=x>,Cup,1,2');
    assert.equal(summarize(rows).groups[0][0],'<img src=x>');
});
test('unsafe totals rejected',()=>assert.throws(()=>summarize([{revenue:Number.MAX_SAFE_INTEGER,quantity:1,order_id:'1'},{revenue:1,quantity:1,order_id:'2'}])));
